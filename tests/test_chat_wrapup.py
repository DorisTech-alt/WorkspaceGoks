import asyncio
import unittest
from unittest.mock import patch

import server


def _collect(events):
    async def run():
        out = []
        async for event in events:
            out.append(event)
        return out
    return asyncio.run(run())


class ChatWrapUpTests(unittest.TestCase):
    def test_tool_budget_exhaustion_still_ends_with_a_summary(self):
        """When the model spends every round on tool calls, run_chat must finish with a
        tools-free closing answer instead of ending silently mid-task."""
        async def fake_stream(model, messages, tools):
            if tools:
                yield {"message": {"content": "Checking the file.", "tool_calls": [
                    {"function": {"name": "read_file", "arguments": {"path": "notes.txt"}}}]}}
            else:
                yield {"message": {"content": "Final summary: I reviewed notes.txt and here is what I found."}}

        events = []
        with patch.object(server, "ollama_stream", fake_stream), \
             patch.object(server, "active_tools", return_value=[{"type": "function", "function": {"name": "read_file"}}]), \
             patch.object(server, "TOOL_FUNCS", {"read_file": lambda path: "file body"}), \
             patch.object(server, "needs_approval", return_value=False), \
             patch.object(server, "describe_action", return_value=(1, "Read a file")), \
             patch.object(server, "audit_tool_details", return_value={}), \
             patch.object(server, "context", return_value=[{"role": "user", "content": "go"}]), \
             patch.object(server, "get_session", return_value=[{"role": "user", "content": "go"}]), \
             patch.object(server, "save_session", return_value=None), \
             patch.object(server.governance, "audit", return_value=None), \
             patch.object(server, "validation_guarded_reply", side_effect=lambda c, p=None: c):
            collected = _collect(server.run_chat("sid", "go", "test-model", []))

        kinds = [e.split('"')[1] if '"' in e else e for e in collected]
        # A final text token carrying the closing summary must be present.
        self.assertTrue(any("Final summary" in e for e in collected),
                        f"expected a closing summary token, got events: {collected[-4:]}")
        self.assertTrue(collected[-1].startswith("data:") and '"done"' in collected[-1],
                        "stream must end with a done event")

    def test_normal_final_answer_is_not_duplicated_by_wrap_up(self):
        """When the model answers without tools, no extra wrap-up round runs."""
        calls = {"stream": 0}

        async def fake_stream(model, messages, tools):
            calls["stream"] += 1
            yield {"message": {"content": "Direct answer with no tools needed."}}

        with patch.object(server, "ollama_stream", fake_stream), \
             patch.object(server, "active_tools", return_value=[]), \
             patch.object(server, "context", return_value=[{"role": "user", "content": "hi"}]), \
             patch.object(server, "get_session", return_value=[{"role": "user", "content": "hi"}]), \
             patch.object(server, "save_session", return_value=None), \
             patch.object(server, "validation_guarded_reply", side_effect=lambda c, p=None: c):
            collected = _collect(server.run_chat("sid", "hi", "test-model", []))

        self.assertEqual(calls["stream"], 1, "a single-round answer must not trigger a wrap-up pass")
        self.assertTrue(any("Direct answer" in e for e in collected))


if __name__ == "__main__":
    unittest.main()