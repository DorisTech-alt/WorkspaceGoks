import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import model_tuning
import online_models


class TaskDetectionTests(unittest.TestCase):
    def test_classifies_common_request_types(self):
        cases = {
            "coding": [
                "Fix the bug in this Python function that crashes on empty input.",
                "Refactor the FastAPI endpoint and add pytest unit tests.",
                "Implement a React component for the settings page.",
                "```js\nconst total = items.reduce((a, b) => a + b, 0);\n```\nWhy does this return NaN?",
            ],
            "data": [
                "Analyse my CSV dataset and plot a histogram of the outliers.",
                "Build a pandas dataframe summary with group means and correlation.",
            ],
            "reasoning": [
                "Solve this algebra equation step by step and show your work.",
                "Prove why the square root of 2 is irrational.",
            ],
            "research": [
                "What is the latest news about the stock market today?",
                "Search the web for the current bitcoin price and cite your sources.",
            ],
            "writing": [
                "Write a friendly email to my team about the new release.",
                "Rewrite this essay intro to sound more professional and concise.",
            ],
            "planning": [
                "Create a project plan with milestones and a launch checklist.",
                "Help me prioritise the work and break this down into a roadmap.",
            ],
            "long_context": [
                "Review this contract and summarise the key risks in the attached document. " + ("clause " * 1200),
                "Summarise this annual report. " + ("detail " * 800),
            ],
            "general": [
                "Hello, how are you today?",
                "What is a good name for a small bakery?",
            ],
        }
        for expected, prompts in cases.items():
            for prompt in prompts:
                with self.subTest(expected=expected, prompt=prompt[:60]):
                    self.assertEqual(model_tuning.detect_task(prompt), expected)

    def test_empty_or_non_text_input_falls_back_to_general(self):
        self.assertEqual(model_tuning.detect_task(None), "general")
        self.assertEqual(model_tuning.detect_task(""), "general")
        self.assertEqual(model_tuning.detect_task("   "), "general")

    def test_continuation_keeps_previous_task_context(self):
        messages = [
            {"role": "system", "content": "You are Goks."},
            {"role": "user", "content": "Fix the Python function bug in server.py with pytest coverage."},
            {"role": "assistant", "content": "I found the issue."},
            {"role": "user", "content": "continue"},
        ]
        self.assertEqual(model_tuning.detect_task_from_messages(messages), "coding")

    def test_new_request_overrides_earlier_task(self):
        messages = [
            {"role": "user", "content": "Fix the Python function bug in server.py."},
            {"role": "assistant", "content": "Fixed."},
            {"role": "user", "content": "Now write a friendly email to my team about the release."},
        ]
        self.assertEqual(model_tuning.detect_task_from_messages(messages), "writing")

    def test_read_only_tool_activity_boosts_matching_task(self):
        messages = [
            {"role": "user", "content": "Check this for me please."},
            {"role": "assistant", "content": "", "tool_calls": [
                {"type": "function", "function": {"name": "search_web", "arguments": {"query": "x"}}},
            ]},
        ]
        self.assertEqual(model_tuning.detect_task_from_messages(messages), "research")

        coding_messages = [
            {"role": "user", "content": "Please look at this."},
            {"role": "assistant", "content": "", "tool_calls": [
                {"type": "function", "function": {"name": "write_file", "arguments": {"path": "a.py"}}},
            ]},
        ]
        self.assertEqual(model_tuning.detect_task_from_messages(coding_messages), "coding")

    def test_code_file_attachment_boosts_coding_but_other_attachment_boosts_long_context(self):
        code_messages = [
            {"role": "user", "content": "Please review this.\n\n[Attached file: app.py]"},
        ]
        self.assertEqual(model_tuning.detect_task_from_messages(code_messages), "coding")

        doc_messages = [
            {"role": "user", "content": "Please review this.\n\n[Attached file: contract.pdf]"},
        ]
        self.assertEqual(model_tuning.detect_task_from_messages(doc_messages), "long_context")

    def test_multimodal_content_parts_are_read_as_text(self):
        messages = [
            {"role": "user", "content": [
                {"type": "text", "text": "Fix the Python traceback in app.js"},
            ]},
        ]
        self.assertEqual(model_tuning.detect_task_from_messages(messages), "coding")

    def test_social_search_and_image_or_pdf_creation_get_matching_profiles(self):
        for prompt in (
            "Search TikTok for what people are saying about the new phone",
            "Find trending Reddit posts about electric cars",
            "Check YouTube for phone camera reviews",
        ):
            with self.subTest(prompt=prompt):
                self.assertEqual(model_tuning.detect_task(prompt), "research")
        for prompt in (
            "Create a poster for a local bakery",
            "Generate a PDF invoice for a client",
            "Make a logo for my coffee shop",
        ):
            with self.subTest(prompt=prompt):
                self.assertEqual(model_tuning.detect_task(prompt), "writing")
        self.assertEqual(
            model_tuning.detect_task("Review this contract and summarise the key risks. " + "clause " * 1200),
            "long_context",
        )


class ProfileTests(unittest.TestCase):
    def test_profiles_are_bounded_for_low_memory_and_cost(self):
        for name, profile in model_tuning.TASK_PROFILES.items():
            with self.subTest(profile=name):
                self.assertLessEqual(profile["num_ctx"], 8192)
                self.assertGreaterEqual(profile["num_ctx"], 2048)
                self.assertLessEqual(profile["num_predict"], 2048)
                self.assertLessEqual(profile["max_tokens"], 2048)
                self.assertGreaterEqual(profile["keep_messages"], 8)
                self.assertLessEqual(profile["keep_messages"], 32)
                self.assertGreaterEqual(profile["max_rounds"], 3)
                self.assertLessEqual(profile["max_rounds"], 8)
                self.assertGreaterEqual(profile["temperature"], 0.0)
                self.assertLessEqual(profile["temperature"], 1.0)

    def test_disabled_tuning_returns_legacy_defaults(self):
        profile = model_tuning.profile_for_task("coding", enabled=False, tools=True)
        self.assertIsNone(profile["task"])
        self.assertIsNone(profile["temperature"])
        self.assertIsNone(profile["num_ctx"])
        self.assertIsNone(profile["max_tokens"])
        self.assertEqual(
            model_tuning.ollama_options("Fix this Python bug", enabled=False, fallback_ctx=4096),
            {"num_ctx": 4096},
        )
        self.assertEqual(
            model_tuning.online_parameters("Fix this Python bug", enabled=False),
            {},
        )

    def test_unknown_task_falls_back_to_general_profile(self):
        profile = model_tuning.profile_for_task("does-not-exist")
        self.assertEqual(profile["task"], "general")
        self.assertEqual(profile["num_ctx"], model_tuning.TASK_PROFILES["general"]["num_ctx"])

    def test_style_guidance_is_bounded_and_discourages_ai_sounding_writing(self):
        for task in model_tuning.TASK_STYLE_GUIDANCE:
            with self.subTest(task=task):
                text = model_tuning.style_guidance(task)
                self.assertTrue(text)
                self.assertLessEqual(len(text), 420)
        self.assertEqual(
            model_tuning.style_guidance("does-not-exist"),
            model_tuning.style_guidance("general"),
        )
        writing = model_tuning.style_guidance("writing").lower()
        self.assertIn("natural", writing)
        self.assertIn("delve", writing)
        self.assertIn("tapestry", writing)
        self.assertIn("directly", model_tuning.style_guidance("general").lower())
        self.assertIn("confirmed facts", model_tuning.style_guidance("research").lower())
        self.assertIn("file names", model_tuning.style_guidance("coding").lower())

    def test_tool_requests_cap_temperature_for_reliable_tool_calls(self):
        for task, data in model_tuning.TASK_PROFILES.items():
            if data["temperature"] <= model_tuning.TOOL_TEMPERATURE_CAP:
                continue
            with self.subTest(task=task):
                tuned = model_tuning.profile_for_task(task, tools=True)
                self.assertEqual(tuned["temperature"], model_tuning.TOOL_TEMPERATURE_CAP)
                untuned = model_tuning.profile_for_task(task, tools=False)
                self.assertEqual(untuned["temperature"], data["temperature"])

    def test_local_options_are_capped_and_fallback_context_is_clamped(self):
        options = model_tuning.ollama_options("Fix the Python function bug", tools=False)
        self.assertEqual(options["num_ctx"], 8192)
        self.assertEqual(options["temperature"], 0.15)
        self.assertIn("top_p", options)
        self.assertIn("num_predict", options)

        huge = model_tuning.ollama_options(
            "Fix this Python bug", tools=False, fallback_ctx=10**6
        )
        self.assertEqual(huge["num_ctx"], model_tuning.MAX_LOCAL_CONTEXT)
        tiny = model_tuning.ollama_options(
            "hello", enabled=False, fallback_ctx=64
        )
        self.assertEqual(tiny, {"num_ctx": 512})

    def test_ask_coder_options_use_coding_profile(self):
        options = model_tuning.options_for_task("coding", fallback_ctx=4096)
        self.assertEqual(options["num_ctx"], 8192)
        self.assertEqual(options["temperature"], 0.15)
        legacy = model_tuning.options_for_task("coding", enabled=False, fallback_ctx=4096)
        self.assertEqual(legacy, {"num_ctx": 4096})

    def test_online_parameters_match_protocol_and_output_limit(self):
        chat = model_tuning.online_parameters(
            "Write an email to my team", api_mode="chat_completions"
        )
        responses = model_tuning.online_parameters(
            "Write an email to my team", api_mode="responses"
        )
        self.assertIn("max_tokens", chat)
        self.assertNotIn("max_output_tokens", chat)
        self.assertIn("max_output_tokens", responses)
        self.assertNotIn("max_tokens", responses)
        for params in (chat, responses):
            self.assertLessEqual(
                params.get("max_tokens", params.get("max_output_tokens")),
                model_tuning.MAX_ONLINE_OUTPUT,
            )
            self.assertIn("temperature", params)
            self.assertIn("top_p", params)

    def test_online_tools_switch_responses_payload_to_responses_input(self):
        params = model_tuning.online_parameters(
            "search the web for the latest news on Mars missions",
            api_mode="responses", tools=True,
        )
        self.assertEqual(params["temperature"], 0.25)
        self.assertEqual(params["max_output_tokens"], 1536)


class ProviderTuningTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.file_patch = patch.object(
            online_models, "FILE", Path(self.temp.name) / "providers.json"
        )
        self.file_patch.start()
        online_models.save_provider(
            "gateway", "Compatible Gateway", "https://gateway.example/v1",
            "test-secret-key", "gateway-model",
        )
        online_models.save_provider(
            "resp", "Responses Gateway", "https://responses.example/v1",
            "test-secret-key", "responses-model", api_mode="responses",
        )

    def tearDown(self):
        self.file_patch.stop()
        self.temp.cleanup()

    class Response:
        def __init__(self, status_code, text, payload=None):
            self.status_code = status_code
            self.text = text
            self.payload = payload or {}

        def json(self):
            return self.payload

    def test_stream_chat_adds_task_tuning_and_coding_temperature(self):
        online_models.save_provider(
            "gateway2", "Compatible Gateway", "https://gateway2.example/v1",
            "test-secret-key", "gateway-model",
        )
        calls = []

        class AsyncClient:
            def __init__(self, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, url, headers, json):
                calls.append(json)
                return ProviderTuningTests.Response(
                    200, "", {"choices": [{"message": {"role": "assistant", "content": "done"}}]}
                )

        async def collect():
            return [chunk async for chunk in online_models.stream_chat(
                "online::gateway::gateway-model",
                [{"role": "user", "content": "Fix the Python bug in this function."}],
                None,
            )]

        with patch.object(online_models.httpx, "AsyncClient", AsyncClient):
            asyncio.run(collect())

        self.assertEqual(len(calls), 1)
        payload = calls[0]
        self.assertEqual(payload["temperature"], 0.15)
        self.assertEqual(payload["top_p"], 0.85)
        self.assertEqual(payload["max_tokens"], 2048)
        self.assertNotIn("max_output_tokens", payload)

    def test_stream_chat_responses_protocol_uses_max_output_tokens(self):
        calls = []

        class AsyncClient:
            def __init__(self, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, url, headers, json):
                calls.append(json)
                return ProviderTuningTests.Response(
                    200, "", {"output": [{"type": "message", "content": [{"type": "output_text", "text": "hi"}]}]}
                )

        async def collect():
            return [chunk async for chunk in online_models.stream_chat(
                "online::resp::responses-model",
                [{"role": "user", "content": "Write a friendly email to my team."}],
                None,
            )]

        with patch.object(online_models.httpx, "AsyncClient", AsyncClient):
            asyncio.run(collect())

        self.assertEqual(len(calls), 1)
        self.assertIn("max_output_tokens", calls[0])
        self.assertNotIn("max_tokens", calls[0])
        self.assertEqual(calls[0]["temperature"], 0.75)

    def test_stream_chat_auto_tune_off_omits_runtime_fields(self):
        calls = []

        class AsyncClient:
            def __init__(self, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, url, headers, json):
                calls.append(json)
                return ProviderTuningTests.Response(
                    200, "", {"choices": [{"message": {"role": "assistant", "content": "done"}}]}
                )

        async def collect():
            return [chunk async for chunk in online_models.stream_chat(
                "online::gateway::gateway-model",
                [{"role": "user", "content": "Fix the Python bug."}],
                None,
                auto_tune=False,
            )]

        with patch.object(online_models.httpx, "AsyncClient", AsyncClient):
            asyncio.run(collect())

        for key in ("temperature", "top_p", "max_tokens", "max_output_tokens"):
            self.assertNotIn(key, calls[0])

    def test_stream_chat_retries_without_rejected_tuning_fields_but_keeps_tools(self):
        calls = []

        class AsyncClient:
            def __init__(self, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, url, headers, json):
                calls.append(json)
                if len(calls) == 1:
                    return ProviderTuningTests.Response(
                        400, '{"message":"temperature is unsupported for this model"}', {}
                    )
                return ProviderTuningTests.Response(
                    200, "", {"choices": [{"message": {"role": "assistant", "content": "ready"}}]}
                )

        tools = [{
            "type": "function",
            "function": {
                "name": "read_file",
                "description": "Read a workspace file.",
                "parameters": {"type": "object", "properties": {"path": {"type": "string"}}},
            },
        }]

        async def collect():
            return [chunk async for chunk in online_models.stream_chat(
                "online::gateway::gateway-model",
                [{"role": "user", "content": "Fix the Python bug in this function."}],
                tools,
            )]

        with patch.object(online_models.httpx, "AsyncClient", AsyncClient):
            result = asyncio.run(collect())

        self.assertEqual(len(calls), 2)
        self.assertIn("temperature", calls[0])
        self.assertIn("tools", calls[0])
        self.assertIn("tools", calls[1])
        for key in ("temperature", "top_p", "max_tokens", "max_output_tokens"):
            self.assertNotIn(key, calls[1])
        self.assertEqual(result[0]["message"]["content"], "ready")

    def test_stream_chat_strips_parallel_flag_then_tuning_when_both_rejected(self):
        calls = []

        class AsyncClient:
            def __init__(self, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, url, headers, json):
                calls.append(json)
                if len(calls) == 1:
                    return ProviderTuningTests.Response(
                        400, '{"message":"parallel_tool_calls is unsupported"}', {}
                    )
                if len(calls) == 2:
                    return ProviderTuningTests.Response(
                        400, '{"message":"max_tokens is not supported for this model"}', {}
                    )
                return ProviderTuningTests.Response(
                    200, "", {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
                )

        tools = [{"type": "function", "function": {"name": "read_file", "parameters": {"type": "object"}}}]

        async def collect():
            return [chunk async for chunk in online_models.stream_chat(
                "online::gateway::gateway-model",
                [{"role": "user", "content": "Fix the Python bug."}],
                tools,
            )]

        with patch.object(online_models.httpx, "AsyncClient", AsyncClient):
            asyncio.run(collect())

        self.assertEqual(len(calls), 3)
        self.assertIn("parallel_tool_calls", calls[0])
        self.assertNotIn("parallel_tool_calls", calls[1])
        self.assertIn("max_tokens", calls[1])
        self.assertIn("tools", calls[1])
        self.assertNotIn("temperature", calls[2])
        self.assertNotIn("max_tokens", calls[2])
        self.assertIn("tools", calls[2])

    def test_stream_chat_does_not_retry_unrelated_errors(self):
        calls = []

        class AsyncClient:
            def __init__(self, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, url, headers, json):
                calls.append(json)
                return ProviderTuningTests.Response(401, '{"message":"invalid API key"}', {})

        async def collect():
            return [chunk async for chunk in online_models.stream_chat(
                "online::gateway::gateway-model",
                [{"role": "user", "content": "Fix the Python bug."}],
                None,
            )]

        with patch.object(online_models.httpx, "AsyncClient", AsyncClient):
            with self.assertRaises(RuntimeError):
                asyncio.run(collect())
        self.assertEqual(len(calls), 1)

    def test_sync_chat_adds_tuning_and_retries_without_rejected_fields(self):
        calls = []
        responses = [
            ProviderTuningTests.Response(
                400, '{"message":"temperature is not allowed for reasoning models"}', {}
            ),
            ProviderTuningTests.Response(
                200, "", {"choices": [{"message": {"role": "assistant", "content": "sync ok"}}]}
            ),
        ]

        client = MagicMock()
        client.__enter__.return_value = client
        client.post.side_effect = lambda url, headers, json: (
            calls.append(json) or responses[len(calls) - 1]
        )

        with patch.object(online_models.httpx, "Client", return_value=client):
            message = online_models.sync_chat(
                "online::gateway::gateway-model",
                [{"role": "user", "content": "Write a friendly email to my team."}],
                None,
            )

        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["temperature"], 0.75)
        self.assertIn("top_p", calls[0])
        self.assertNotIn("temperature", calls[1])
        self.assertNotIn("top_p", calls[1])
        self.assertNotIn("max_tokens", calls[1])
        self.assertEqual(message["content"], "sync ok")

    def test_three_argument_calls_remain_compatible(self):
        calls = []

        class AsyncClient:
            def __init__(self, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, url, headers, json):
                calls.append(json)
                return ProviderTuningTests.Response(
                    200, "", {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
                )

        async def collect():
            return [chunk async for chunk in online_models.stream_chat(
                "online::gateway::gateway-model", [{"role": "user", "content": "hi"}], []
            )]

        with patch.object(online_models.httpx, "AsyncClient", AsyncClient):
            asyncio.run(collect())
        self.assertEqual(len(calls), 1)
        self.assertIn("temperature", calls[0])

    def test_tuning_rejection_helper_only_matches_optional_tuning_fields(self):
        self.assertTrue(online_models._tuning_parameter_rejected(
            RuntimeError("HTTP 400: max_tokens is not supported")
        ))
        self.assertTrue(online_models._tuning_parameter_rejected(
            RuntimeError("HTTP 400: unknown parameter temperature")
        ))
        self.assertFalse(online_models._tuning_parameter_rejected(
            RuntimeError("HTTP 400: messages must be a list")
        ))
        self.assertFalse(online_models._tuning_parameter_rejected(
            RuntimeError("HTTP 401: invalid API key for max_tokens account")
        ))


class ChatRuntimeTuningTests(unittest.TestCase):
    def test_run_chat_announces_profile_and_passes_tuned_request(self):
        import server

        seen = {}

        async def fake_stream(model, messages, tools):
            seen["tools"] = tools
            seen["messages"] = messages
            if tools:
                yield {"message": {"content": "", "tool_calls": [
                    {"function": {"name": "read_file", "arguments": {"path": "notes.txt"}}}
                ]}}
            else:
                yield {"message": {"content": "Done."}}

        def fake_context(history, limit=None):
            seen["limit"] = limit
            return [{"role": "user", "content": "Fix the Python bug."}]

        events = []

        async def run():
            async for raw in server.run_chat(
                "sid-tuning", "Fix the Python bug in the parser.", "test-model", []
            ):
                events.append(raw)

        history = [{"role": "system", "content": "system"}, {"role": "user", "content": "Fix the Python bug."}]
        with patch.object(server, "ollama_stream", fake_stream), \
             patch.object(server, "active_tools", return_value=[{"type": "function", "function": {"name": "read_file"}}]), \
             patch.object(server, "TOOL_FUNCS", {"read_file": lambda path: "body"}), \
             patch.object(server, "needs_approval", return_value=False), \
             patch.object(server, "describe_action", return_value=(1, "Read a file")), \
             patch.object(server, "audit_tool_details", return_value={}), \
             patch.object(server, "context", side_effect=fake_context), \
             patch.object(server, "get_session", return_value=history), \
             patch.object(server, "save_session", return_value=None), \
             patch.object(server, "SETTINGS", {"scope": "workspace", "auto_tune": True, "disabled_tools": []}), \
             patch.object(server.governance, "audit", return_value=None), \
             patch.object(server, "validation_guarded_reply", side_effect=lambda c, p=None: c):
            asyncio.run(run())

        self.assertIn("Auto-tuned for Code and debugging", "\n".join(events))
        self.assertEqual(seen["limit"], 28)

    def test_settings_endpoint_updates_and_saves_auto_tune(self):
        import json
        import server

        class Request:
            async def json(self):
                return {"auto_tune": False}

        with tempfile.TemporaryDirectory() as tmp:
            settings_file = Path(tmp) / "settings.json"
            state = {
                "scope": "workspace", "keep_vision": False,
                "memory_saver": False, "auto_tune": True, "disabled_tools": [],
            }
            with patch.object(server, "SETTINGS", state), \
                 patch.object(server, "SETTINGS_FILE", settings_file):
                result = asyncio.run(server.settings(Request()))

            self.assertFalse(result["auto_tune"])
            stored = json.loads(settings_file.read_text("utf-8"))
            self.assertFalse(stored["auto_tune"])
            self.assertIn("keep_vision", stored)
            self.assertIn("memory_saver", stored)
            self.assertIn("disabled_tools", stored)

    def test_save_settings_defaults_auto_tune_to_true_when_missing(self):
        import json
        import server

        with tempfile.TemporaryDirectory() as tmp:
            settings_file = Path(tmp) / "settings.json"
            state = {"scope": "workspace", "keep_vision": False, "memory_saver": True}
            with patch.object(server, "SETTINGS", state), \
                 patch.object(server, "SETTINGS_FILE", settings_file):
                server.save_settings()

            stored = json.loads(settings_file.read_text("utf-8"))
            self.assertTrue(stored["auto_tune"])
            self.assertTrue(stored["memory_saver"])

    def test_ask_coder_uses_auto_tuned_options(self):
        import server

        captured = {}

        class Response:
            def raise_for_status(self):
                return None

            def json(self):
                return {"message": {"content": "code"}}

        def fake_post(url, json, timeout):
            captured.update(json)
            return Response()

        with patch.object(server.httpx, "post", side_effect=fake_post), \
             patch.object(server, "SETTINGS", {"auto_tune": True}):
            result = server.ask_coder("write a function")

        self.assertEqual(result, "code")
        self.assertEqual(captured["options"]["num_ctx"], 8192)
        self.assertEqual(captured["options"]["temperature"], 0.15)

        captured.clear()
        with patch.object(server.httpx, "post", side_effect=fake_post), \
             patch.object(server, "SETTINGS", {"auto_tune": False}):
            server.ask_coder("write a function")
        self.assertEqual(captured["options"], {"num_ctx": server.NUM_CTX})


if __name__ == "__main__":
    unittest.main()
