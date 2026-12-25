import os
import threading
import time
import unittest
from unittest.mock import patch

import httpx

import subagents


class FakeResponse:
    def __init__(self, text="Specialist findings and recommendations."):
        self.text = text

    def raise_for_status(self):
        return None

    def json(self):
        return {"message": {"content": self.text}}


class SubagentOrchestrationTests(unittest.TestCase):
    def test_parallel_roles_return_structured_results_in_requested_order(self):
        captured = []
        def fake_post(url, json, timeout):
            captured.append(json)
            return FakeResponse("Review completed.")
        with patch.dict(os.environ, {"CODER_MODEL": "test-coder", "OLLAMA_URL": "http://ollama.test"}), \
             patch.object(subagents.httpx, "post", side_effect=fake_post):
            result = subagents.run_subagents(
                "Plan a responsive product page with a reusable product card.",
                "planner,ui_designer,tester",
            )
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["roles_requested"], ["planner", "ui_designer", "tester"])
        self.assertEqual([item["role"] for item in result["results"]], ["planner", "ui_designer", "tester"])
        self.assertEqual(result["completed"], 3)
        self.assertLessEqual(result["parallel_limit"], subagents.MAX_PARALLEL)
        self.assertTrue(all(item["result"] == "Review completed." for item in result["results"]))
        self.assertEqual(len(captured), 3)
        self.assertTrue(all("tools" not in payload for payload in captured))
        self.assertTrue(all("cannot write" in payload["messages"][0]["content"].lower() for payload in captured))

    def test_model_overrides_are_role_specific_and_fall_back_to_coder_model(self):
        captured = []
        def fake_post(url, json, timeout):
            captured.append(json["model"])
            return FakeResponse()
        with patch.dict(os.environ, {
            "CODER_MODEL": "shared-coder",
            "GOKS_AGENT_TESTER_MODEL": "qa-model",
        }), patch.object(subagents.httpx, "post", side_effect=fake_post):
            result = subagents.run_subagents("Review the acceptance tests.", "tester,planner")
        by_role = {item["role"]: item["model"] for item in result["results"]}
        self.assertEqual(by_role["tester"], "qa-model")
        self.assertEqual(by_role["planner"], "shared-coder")
        self.assertCountEqual(captured, ["qa-model", "shared-coder"])


    def test_run_can_select_a_configured_online_model_for_all_roles(self):
        import online_models
        seen=[]
        def fake_agent(role,task,model,tool_funcs=None,tool_specs=None):
            seen.append((role,model))
            return {"role":role,"title":subagents.ROLES[role]["title"],"model":model,
                    "status":"completed","result":"Review completed."}
        with patch.object(online_models,"resolve_model",return_value=({}, "free-model")), \
             patch.object(subagents,"_run_one",side_effect=fake_agent):
            result=subagents.run_subagents(
                "Review the app architecture and identify test gaps.",
                "planner,tester","online::groq::openai/gpt-oss-120b",
            )
        self.assertEqual(result["status"],"completed")
        self.assertEqual({model for _,model in seen},{"online::groq::openai/gpt-oss-120b"})
        self.assertEqual(result["model_selection"],"online::groq::openai/gpt-oss-120b")

    def test_parallelism_is_bounded_for_low_memory_workstations(self):
        lock = threading.Lock()
        active = 0
        peak = 0
        def fake_post(url, json, timeout):
            nonlocal active, peak
            with lock:
                active += 1
                peak = max(peak, active)
            time.sleep(0.04)
            with lock:
                active -= 1
            return FakeResponse()
        all_roles = "planner,ui_designer,frontend_engineer,backend_engineer,tester,security_reviewer"
        with patch.object(subagents.httpx, "post", side_effect=fake_post):
            result = subagents.run_subagents("Review the architecture and tests.", all_roles)
        self.assertEqual(result["completed"], 6)
        self.assertLessEqual(peak, subagents.MAX_PARALLEL)
        self.assertGreaterEqual(peak, 2)

    def test_one_agent_failure_returns_partial_results_without_losing_other_agents(self):
        def fake_post(url, json, timeout):
            if "QA and test engineer" in json["messages"][0]["content"]:
                raise httpx.ConnectError("agent model unavailable")
            return FakeResponse("Review completed.")
        with patch.object(subagents.httpx, "post", side_effect=fake_post):
            result = subagents.run_subagents("Review a small UI change.", "planner,tester")
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["completed"], 1)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(result["results"][1]["role"], "tester")
        self.assertEqual(result["results"][1]["status"], "error")


    def test_specialist_can_use_only_supplied_read_only_tools(self):
        class ToolResponse:
            def __init__(self, payload): self.payload=payload
            def raise_for_status(self): pass
            def json(self): return self.payload
        calls=[]
        responses=[
            ToolResponse({"message":{"content":"","tool_calls":[
                {"id":"read-1","function":{"name":"read_file","arguments":{"path":"README.md"}}}
            ]}}),
            ToolResponse({"message":{"content":"## Findings\\nREADME inspected.\\n## Recommended actions\\nKeep docs current.","tool_calls":[]}}),
        ]
        def fake_post(url,json,timeout):
            # Snapshot request history: _run_one intentionally appends subsequent
            # assistant/tool messages to the same list between model turns.
            import copy
            calls.append(copy.deepcopy(json))
            return responses.pop(0)
        with patch.object(subagents.httpx,"post",side_effect=fake_post):
            result=subagents._run_one(
                "planner","Inspect the project structure and summarize its architecture.",
                "local-test-model",{"read_file":lambda path:"Project overview"},
                [{"type":"function","function":{"name":"read_file","description":"Read file",
                  "parameters":{"type":"object","properties":{"path":{"type":"string"}},"required":["path"]}}}],
            )
        self.assertEqual(result["status"],"completed")
        self.assertIn("README inspected",result["result"])
        self.assertEqual(calls[0]["tools"][0]["function"]["name"],"read_file")
        self.assertEqual(calls[1]["messages"][-1]["role"],"tool")
        self.assertEqual(calls[1]["messages"][-1]["tool_call_id"],"read-1")

    def test_tasks_with_credentials_are_rejected_before_any_model_call(self):
        with patch.object(subagents.httpx, "post") as post:
            with self.assertRaisesRegex(ValueError, "credential-like"):
                subagents.run_subagents('Use api_key="ghp_123456789012345678901234" in the code.', "planner")
            post.assert_not_called()

    def test_empty_unknown_or_excessive_role_requests_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least 8 characters"):
            subagents.run_subagents("short", "planner")
        with self.assertRaisesRegex(ValueError, "Unknown specialist"):
            subagents.run_subagents("Review this system safely.", "planner,magic_agent")
        with self.assertRaisesRegex(ValueError, "no more than"):
            subagents.run_subagents(
                "Review this system safely.",
                "planner,ui_designer,frontend_engineer,backend_engineer,tester,security_reviewer,planner",
            )

    def test_role_catalogue_discloses_advisory_boundary_and_defaults(self):
        data = subagents.describe_roles()
        self.assertEqual(data["default_roles"], list(subagents.DEFAULT_ROLES))
        self.assertEqual(data["parallel_limit"], 3)
        self.assertIn("cannot write files", data["execution_boundary"])
        self.assertEqual({role["id"] for role in data["roles"]}, set(subagents.ROLES))


    def test_live_model_probe_checks_installed_model_and_runs_real_prompt(self):
        class TagsResponse:
            def raise_for_status(self): pass
            def json(self): return {"models": [{"name": "live-test-model:latest"}]}
        with patch.dict(os.environ, {"CODER_MODEL": "live-test-model:latest"}), \
             patch.object(subagents.httpx, "get", return_value=TagsResponse()) as get, \
             patch.object(subagents.httpx, "post", return_value=FakeResponse("READY")) as post:
            report = subagents.test_subagent_models(["planner", "ui_designer"])
        self.assertEqual(report["status"], "ready")
        self.assertEqual(report["models_checked"], 1)
        self.assertEqual(report["ready"], 2)
        self.assertTrue(all(item["status"] == "ready" for item in report["results"]))
        self.assertTrue(all(item["shared_model_probe"] for item in report["results"]))
        get.assert_called_once()
        post.assert_called_once()
        self.assertEqual(post.call_args.kwargs["json"]["model"], "live-test-model:latest")
        self.assertEqual(post.call_args.kwargs["json"]["options"]["num_predict"], 12)

    def test_live_model_probe_reports_missing_model_without_generation_call(self):
        class TagsResponse:
            def raise_for_status(self): pass
            def json(self): return {"models": [{"name": "another-model"}]}
        with patch.dict(os.environ, {"CODER_MODEL": "missing-model"}), \
             patch.object(subagents.httpx, "get", return_value=TagsResponse()), \
             patch.object(subagents.httpx, "post") as post:
            report = subagents.test_subagent_models("tester")
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["results"][0]["status"], "missing")
        post.assert_not_called()

    def test_live_model_probe_reports_unreachable_ollama_service(self):
        with patch.object(subagents.httpx, "get", side_effect=httpx.ConnectError("offline")), \
             patch.object(subagents.httpx, "post") as post:
            report = subagents.test_subagent_models("planner,tester")
        self.assertEqual(report["status"], "unavailable")
        self.assertEqual(report["failed"], 2)
        self.assertTrue(all(item["status"] == "unreachable" for item in report["results"]))
        post.assert_not_called()


    def test_online_subagent_replays_provider_tool_metadata_on_follow_up_turn(self):
        import copy
        import online_models
        original = {
            "role": "assistant", "content": None,
            "tool_calls": [{
                "id": "gemini-agent-call", "type": "function",
                "function": {"name": "read_file", "arguments": '{"path":"README.md"}'},
                "extra_content": {"google": {"thought_signature": "agent-signature"}},
            }],
        }
        captured = []
        def fake_sync(model, messages, tools):
            captured.append(copy.deepcopy(messages))
            if len(captured) == 1:
                return online_models._chat_response_message({"choices": [{"message": original}]})
            return {"content": "Findings: inspected README.\\nRecommended actions: none.\\nRisks and validation: checked.",
                    "tool_calls": []}
        with patch.object(online_models, "sync_chat", side_effect=fake_sync):
            result = subagents._run_one(
                "planner", "Inspect the project README and report its purpose.",
                "online::gemini::gemini-3-flash-preview",
                {"read_file": lambda path: "Project overview"},
                [{"type": "function", "function": {"name": "read_file", "description": "Read",
                  "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}}}],
            )
        self.assertEqual(result["status"], "completed")
        self.assertEqual(captured[1][-2]["provider_message"], original)
        self.assertEqual(captured[1][-1]["tool_call_id"], "gemini-agent-call")

    def test_specialist_summary_is_readable_and_not_a_raw_json_blob(self):
        output = subagents.format_result_for_chat({
            "status": "partial", "completed": 1, "failed": 1,
            "results": [
                {"title": "UI/UX designer", "status": "completed",
                 "elapsed_seconds": 1.2, "result": "### Findings\\nUse a clear page hierarchy."},
                {"title": "QA and test engineer", "status": "error",
                 "error": "Browser connection unavailable."},
            ],
            "execution_boundary": "Specialists use read-only tools.",
        })
        self.assertIn("Specialist review · Partial", output)
        self.assertIn("Use a clear page hierarchy.", output)
        self.assertIn("Browser connection unavailable.", output)
        self.assertIn("Safety boundary:", output)
        self.assertFalse(output.lstrip().startswith("{"))


if __name__ == "__main__":
    unittest.main()
