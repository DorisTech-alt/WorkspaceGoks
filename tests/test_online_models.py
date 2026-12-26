import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import online_models


class OnlineProviderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.file_patch = patch.object(online_models, "FILE", Path(self.temp.name) / "providers.json")
        self.file_patch.start()

    def tearDown(self):
        self.file_patch.stop()
        self.temp.cleanup()

    def test_save_and_list_never_exposes_api_key(self):
        saved = online_models.save_provider(
            "deepseek", "DeepSeek", "https://api.deepseek.com", "test-secret-key",
            "deepseek-flash\ndeepseek-v4-pro",
        )
        self.assertTrue(saved["has_api_key"])
        self.assertEqual(saved["api_mode"], "chat_completions")
        self.assertNotIn("api_key", saved)
        self.assertNotIn("test-secret-key", str(online_models.list_providers()))

    def test_windows_provider_keys_are_encrypted_at_rest(self):
        def transform(value, protect):
            return (b"sealed:" + value) if protect else value.removeprefix(b"sealed:")

        with patch.object(online_models, "_is_windows", return_value=True), patch.object(
            online_models, "_dpapi_transform", side_effect=transform
        ):
            online_models.save_provider(
                "secure", "Secure Provider", "https://api.example.com/v1",
                "private-provider-secret", "secure-model",
            )
            stored = online_models.FILE.read_text("utf-8")
            self.assertIn("dpapi:v1:", stored)
            self.assertNotIn("private-provider-secret", stored)
            self.assertEqual(
                online_models.resolve_model("online::secure::secure-model")[0]["api_key"],
                "private-provider-secret",
            )

    def test_windows_first_read_migrates_legacy_plaintext_provider_keys(self):
        import json

        online_models.FILE.write_text(json.dumps({
            "legacy": {
                "name": "Legacy", "base_url": "https://api.example.com/v1",
                "api_key": "legacy-plaintext-secret", "models": ["legacy-model"],
            }
        }), encoding="utf-8")

        def transform(value, protect):
            return (b"sealed:" + value) if protect else value.removeprefix(b"sealed:")

        with patch.object(online_models, "_is_windows", return_value=True), patch.object(
            online_models, "_dpapi_transform", side_effect=transform
        ):
            loaded = online_models._read()
            stored = online_models.FILE.read_text("utf-8")
            self.assertEqual(loaded["legacy"]["api_key"], "legacy-plaintext-secret")
            self.assertIn("dpapi:v1:", stored)
            self.assertNotIn("legacy-plaintext-secret", stored)

    def test_xingchi_uses_responses_protocol(self):
        saved = online_models.save_provider(
            "xingchi", "Xingchi", "https://api.xingchiapi.com/v1",
            "test-secret-key", "gpt-6.1-sol", api_mode="responses",
        )
        self.assertEqual(saved["base_url"], "https://api.xingchiapi.com/v1")
        self.assertEqual(saved["api_mode"], "responses")
        self.assertEqual(online_models.resolve_model("online::xingchi::gpt-6.1-sol")[0]["api_mode"], "responses")

    def test_provider_http_errors_classify_quota_and_redact_credentials(self):
        message = online_models._provider_http_error_message(
            429,
            '{"error":"daily quota exceeded","api_key":"private-provider-key","authorization":"Bearer tok_123456789012345"}',
            "private-provider-key",
        )
        self.assertIn("quota", message.lower())
        self.assertIn("429", message)
        self.assertNotIn("private-provider-key", message)
        self.assertNotIn("tok_123456789012345", message)

    def test_provider_http_errors_explain_unsupported_request_fields(self):
        message = online_models._provider_http_error_message(
            400, '{"message":"extra_content is unsupported"}', "key"
        )
        self.assertIn("API protocol", message)
        self.assertIn("tool calls", message)

    def test_provider_json_errors_are_rendered_as_plain_text(self):
        detail = (
            '{"error":{"message":"tool_calls.0.extra_content is unsupported",'
            '"type":"invalid_request_error"},"request_id":"req-123"}'
        )
        message = online_models._provider_http_error_message(400, detail, "test-secret")
        self.assertIn("extra_content is unsupported", message)
        self.assertIn("HTTP 400", message)
        self.assertNotIn('{"error"', message)
        self.assertNotIn('"request_id"', message)
        self.assertNotIn("test-secret", message)

    def test_model_reference_resolves_only_configured_models(self):
        online_models.save_provider("zai-glm", "Z.ai GLM", "https://api.z.ai/api/paas/v4",
                                    "test-secret-key", "glm-5.4")
        provider, model = online_models.resolve_model("online::zai-glm::glm-5.4")
        self.assertEqual(provider["name"], "Z.ai GLM")
        self.assertEqual(model, "glm-5.4")
        with self.assertRaises(ValueError):
            online_models.resolve_model("online::zai-glm::not-configured")

    def test_rejects_insecure_remote_urls_and_full_endpoint_urls(self):
        with self.assertRaises(ValueError):
            online_models.save_provider("bad-api", "Bad API", "http://example.com/v1",
                                        "test-secret-key", "model")
        with self.assertRaises(ValueError):
            online_models.save_provider("bad-api", "Bad API", "https://example.com/v1/responses",
                                        "test-secret-key", "model")

    def test_allows_loopback_openai_compatible_endpoint(self):
        saved = online_models.save_provider("local-api", "Local API", "http://127.0.0.1:1234/v1",
                                             "local-test-key", "local-model")
        self.assertEqual(saved["base_url"], "http://127.0.0.1:1234/v1")

    def test_rejects_unknown_protocol(self):
        with self.assertRaisesRegex(ValueError, "Chat Completions or Responses"):
            online_models.save_provider("bad-api", "Bad API", "https://example.com/v1",
                                        "test-secret-key", "model", api_mode="private-protocol")

    def test_delete_removes_provider(self):
        online_models.save_provider("deepseek", "DeepSeek", "https://api.deepseek.com",
                                    "test-secret-key", "deepseek-flash")
        self.assertEqual(online_models.delete_provider("deepseek"), {"ok": True})
        self.assertEqual(online_models.list_providers(), [])


    def test_fetch_provider_models_uses_saved_key_and_returns_model_ids(self):
        online_models.save_provider("groq", "Groq", "https://api.groq.com/openai/v1",
                                    "test-secret-key", "openai/gpt-oss-120b")
        class Response:
            def raise_for_status(self): pass
            def json(self): return {"data":[{"id":"openai/gpt-oss-120b"},{"id":"qwen/qwen3.8-27b"}]}
        client=MagicMock()
        client.__enter__.return_value.get.return_value=Response()
        with patch.object(online_models.httpx,"Client",return_value=client):
            models=online_models.fetch_provider_models("groq")
        self.assertEqual(models,["openai/gpt-oss-120b","qwen/qwen3.8-27b"])
        client.__enter__.return_value.get.assert_called_once()
        self.assertNotIn("test-secret-key",str(models))

    def test_chat_completions_retry_without_optional_parallel_tool_flag_but_keep_tools(self):
        online_models.save_provider(
            "gateway", "Compatible Gateway", "https://gateway.example/v1",
            "test-secret-key", "gateway-model",
        )
        calls = []

        class Response:
            def __init__(self, status_code, text, payload):
                self.status_code, self.text, self.payload = status_code, text, payload
            def json(self):
                return self.payload

        class AsyncClient:
            def __init__(self, **kwargs): pass
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
            async def post(self, url, headers, json):
                calls.append(json)
                if len(calls) == 1:
                    return Response(400, '{"message":"property parallel_tool_calls is unsupported"}', {})
                return Response(200, "", {"choices":[{"message":{"role":"assistant","content":"ready"}}]})

        tools = [{
            "type":"function",
            "function":{"name":"read_file","description":"Read a workspace file.",
                        "parameters":{"type":"object","properties":{"path":{"type":"string"}}}},
        }]
        async def collect():
            return [chunk async for chunk in online_models.stream_chat(
                "online::gateway::gateway-model",
                [{"role":"system","content":"Use tools safely."},{"role":"user","content":"Read README."}],
                tools,
            )]

        with patch.object(online_models.httpx, "AsyncClient", AsyncClient):
            result = asyncio.run(collect())
        self.assertEqual(len(calls), 2)
        self.assertIn("tools", calls[0])
        self.assertTrue(calls[0]["parallel_tool_calls"])
        self.assertIn("tools", calls[1])
        self.assertNotIn("parallel_tool_calls", calls[1])
        self.assertEqual(result[0]["message"]["content"], "ready")

    def test_parallel_tool_retry_does_not_mask_other_provider_errors(self):
        self.assertTrue(online_models._parallel_tool_parameter_rejected(
            RuntimeError("HTTP 400: parallel_tool_calls is unsupported")
        ))
        self.assertFalse(online_models._parallel_tool_parameter_rejected(
            RuntimeError("HTTP 401: invalid API key")
        ))
        self.assertFalse(online_models._parallel_tool_parameter_rejected(
            RuntimeError("HTTP 400: tool schema invalid")
        ))

    def test_chat_completion_tool_calls_are_normalised(self):
        result = online_models._chat_response_message({
            "choices": [{
                "message": {
                    "content": "",
                    "tool_calls": [{
                        "id": "call_123",
                        "type": "function",
                        "function": {"name": "run_subagents", "arguments": '{"task":"Review this design safely."}'},
                    }],
                },
            }],
        })
        self.assertEqual(result["tool_calls"][0]["id"], "call_123")
        self.assertEqual(result["tool_calls"][0]["function"]["name"], "run_subagents")
        self.assertEqual(result["tool_calls"][0]["function"]["arguments"]["task"], "Review this design safely.")

    def test_responses_function_call_is_normalised_for_workbench_tool_loop(self):
        result = online_models._responses_response_message({
            "output": [{
                "type": "function_call",
                "call_id": "call_response_1",
                "name": "run_subagents",
                "arguments": '{"task":"Review API risks with the specialist team."}',
            }],
        })
        self.assertEqual(result["tool_calls"][0]["id"], "call_response_1")
        self.assertEqual(result["tool_calls"][0]["function"]["name"], "run_subagents")

    def test_responses_history_preserves_function_call_and_tool_output_pair(self):
        messages = [
            {"role": "system", "content": "Follow the approval policy."},
            {"role": "user", "content": "Review the application."},
            {"role": "assistant", "content": "", "tool_calls": [{
                "id": "call_456", "type": "function",
                "function": {"name": "run_subagents", "arguments": {"task": "Review the application."}},
            }]},
            {"role": "tool", "tool_name": "run_subagents", "tool_call_id": "call_456", "content": "Specialist findings."},
        ]
        instructions, items = online_models._responses_input(messages)
        self.assertEqual(instructions, "Follow the approval policy.")
        self.assertEqual(items[-2]["type"], "function_call")
        self.assertEqual(items[-2]["call_id"], "call_456")
        self.assertEqual(items[-1]["type"], "function_call_output")
        self.assertEqual(items[-1]["call_id"], "call_456")

    def test_chat_history_links_tool_result_to_function_call(self):
        messages = [
            {"role": "user", "content": "Run the specialist team."},
            {"role": "assistant", "content": "", "tool_calls": [{
                "id": "call_chat_1", "type": "function",
                "function": {"name": "run_subagents", "arguments": {"task": "Review this."}},
            }]},
            {"role": "tool", "tool_name": "run_subagents", "tool_call_id": "call_chat_1", "content": "Findings."},
        ]
        result = online_models._normalise_chat_messages(messages)
        self.assertEqual(result[-1]["role"], "tool")
        self.assertEqual(result[-1]["tool_call_id"], "call_chat_1")

    def test_responses_tool_schema_uses_native_function_format(self):
        tools = online_models._responses_tools([{
            "type": "function",
            "function": {
                "name": "run_subagents",
                "description": "Delegate a review.",
                "parameters": {"type": "object", "properties": {"task": {"type": "string"}}},
            },
        }])
        self.assertEqual(tools[0]["name"], "run_subagents")
        self.assertNotIn("function", tools[0])
        self.assertFalse(tools[0]["strict"])


    def test_gemini_tool_call_metadata_and_thought_signature_survive_round_trip(self):
        original = {
            "role": "assistant", "content": None,
            "tool_calls": [{
                "id": "call_gemini_1", "type": "function",
                "function": {"name": "read_file", "arguments": '{"path":"README.md"}'},
                "extra_content": {"google": {"thought_signature": "opaque-gemini-signature"}},
            }],
            "provider_extension": {"future_field": "keep-me"},
        }
        parsed = online_models._chat_response_message({"choices": [{"message": original}]})
        history = [
            {"role": "system", "content": "System policy."},
            {"role": "user", "content": "Inspect the README."},
            {"role": "assistant", "content": "", "tool_calls": parsed["tool_calls"],
             "provider_message": parsed["provider_message"]},
            {"role": "tool", "tool_name": "read_file", "tool_call_id": "call_gemini_1", "content": "README contents"},
        ]
        request_messages = online_models._normalise_chat_messages(history, preserve_extra_content=True)
        self.assertEqual(request_messages[2], original)
        self.assertEqual(request_messages[3]["tool_call_id"], "call_gemini_1")

    def test_non_gemini_chat_provider_strips_unsupported_extra_content(self):
        original = {
            "role": "assistant", "content": None,
            "tool_calls": [{
                "id": "call_proxy_1", "type": "function",
                "function": {"name": "read_file", "arguments": '{"path":"README.md"}'},
                "extra_content": {"google": {"thought_signature": "opaque-signature"}},
            }],
            "provider_extension": {"future_field": "keep-me"},
        }
        parsed = online_models._chat_response_message({"choices": [{"message": original}]})
        history = [
            {"role": "user", "content": "Inspect the README."},
            {"role": "assistant", "content": "", "tool_calls": parsed["tool_calls"],
             "provider_message": parsed["provider_message"]},
            {"role": "tool", "tool_name": "read_file", "tool_call_id": "call_proxy_1",
             "content": "README contents"},
        ]
        request_messages = online_models._normalise_chat_messages(history)
        self.assertNotIn("extra_content", request_messages[1]["tool_calls"][0])
        self.assertEqual(request_messages[1]["provider_extension"], {"future_field": "keep-me"})
        self.assertEqual(request_messages[2]["tool_call_id"], "call_proxy_1")

    def test_chat_messages_merge_system_instructions_at_the_beginning(self):
        messages = [
            {"role": "user", "content": "First user turn."},
            {"role": "system", "content": "Late policy instruction."},
            {"role": "assistant", "content": "Acknowledged."},
            {"role": "system", "content": "Another system instruction."},
            {"role": "user", "content": "Second user turn."},
        ]
        result = online_models._normalise_chat_messages(messages)
        self.assertEqual(result[0]["role"], "system")
        self.assertEqual(result[0]["content"], "Late policy instruction.\n\nAnother system instruction.")
        self.assertEqual(sum(item["role"] == "system" for item in result), 1)
        self.assertEqual([item["role"] for item in result[1:]], ["user", "assistant", "user"])

    def test_responses_history_replays_all_provider_output_items(self):
        original_items = [
            {"type": "reasoning", "id": "reason_1", "encrypted_content": "opaque-reasoning-state"},
            {"type": "function_call", "id": "fc_1", "call_id": "call_1", "name": "read_file",
             "arguments": '{"path":"README.md"}'},
        ]
        parsed = online_models._responses_response_message({"output": original_items})
        history = [
            {"role": "system", "content": "Policy."},
            {"role": "user", "content": "Read README."},
            {"role": "assistant", "content": parsed["content"], "tool_calls": parsed["tool_calls"],
             "provider_items": parsed["provider_items"]},
            {"role": "tool", "tool_name": "read_file", "tool_call_id": "call_1", "content": "README text"},
        ]
        instructions, items = online_models._responses_input(history)
        self.assertEqual(instructions, "Policy.")
        self.assertEqual(items[1:3], original_items)
        self.assertEqual(items[-1]["type"], "function_call_output")
        self.assertEqual(items[-1]["call_id"], "call_1")

if __name__ == "__main__":
    unittest.main()
