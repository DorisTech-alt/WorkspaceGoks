import unittest
from unittest.mock import patch

import server


class DirectAnswerAndValidationTests(unittest.TestCase):
    def context_messages(self, history, auto_tune=True, pending=None):
        with patch.object(server, "SYSTEM", "You are Goks."), \
             patch.object(server, "SETTINGS", {"auto_tune": auto_tune}), \
             patch.object(server.brain, "build_system", side_effect=lambda base, names: base), \
             patch.object(server.MCP, "names", return_value=[]), \
             patch.object(server.governance, "applicable_rules", return_value=[]), \
             patch.object(server.validation_engine, "latest_open_validation", return_value=pending), \
             patch.object(server.brain, "notes_for", return_value=""):
            return server.context(history, limit=8)

    def test_context_adds_style_guidance_only_when_auto_tune_is_on(self):
        history = [
            {"role": "system", "content": "system"},
            {"role": "user", "content": "Write a friendly email to my team about the launch."},
        ]
        tuned = self.context_messages(history, auto_tune=True)
        tuned_text = "\n".join(m["content"] for m in tuned if m["role"] == "system")
        self.assertIn("AUTO-TUNE STYLE GUIDANCE (writing)", tuned_text)
        self.assertIn("natural rhythm", tuned_text.lower())

        untuned = self.context_messages(history, auto_tune=False)
        untuned_text = "\n".join(m["content"] for m in untuned if m["role"] == "system")
        self.assertNotIn("AUTO-TUNE STYLE GUIDANCE", untuned_text)

    def test_background_validation_gate_tells_model_to_answer_user_directly_first(self):
        pending = {"latest_report": {"status": "failed", "summary": "2 checks failed."}}
        messages = self.context_messages(
            [{"role": "system", "content": "system"}, {"role": "user", "content": "Name a good bakery."}],
            auto_tune=False,
            pending=pending,
        )
        system_text = "\n".join(m["content"] for m in messages if m["role"] == "system")
        self.assertIn("BACKGROUND PROJECT VALIDATION STATUS", system_text)
        self.assertIn("Answer the user's actual request directly and completely first", system_text)
        self.assertIn("never invent passing tests", system_text)

    def test_unrelated_reply_is_not_rewritten_by_an_old_failed_validation(self):
        original = "I fixed the parser and all tests passed now."
        with patch.object(server.validation_engine, "latest_validation",
                          return_value={"status": "failed"}) as lookup:
            result = server.validation_guarded_reply(original, set())
        lookup.assert_not_called()
        self.assertEqual(result, original)

    def test_success_claims_are_still_blocked_for_projects_changed_in_this_run(self):
        record = {
            "status": "failed",
            "latest_report": {
                "summary": "Checks failed.",
                "checks": [{"name": "unit tests", "summary": "1 failure", "status": "failed"}],
                "approved_test_runs": [],
                "tests": [],
            },
        }
        with patch.object(server.validation_engine, "latest_validation", return_value=record):
            result = server.validation_guarded_reply(
                "I fixed the parser and all tests passed now.", {"/tmp/example-project"}
            )
        self.assertIn("has not marked this change complete", result)
        self.assertIn("unit tests: 1 failure", result)
        self.assertIn("No success is being claimed", result)

    def test_system_prompt_is_human_direct_and_describes_new_tools(self):
        prompt = server.SYSTEM
        self.assertIn("Speak like a sharp, friendly human", prompt)
        self.assertIn("Always answer the user's actual question directly", prompt)
        self.assertIn("generate_image", prompt)
        self.assertIn("create_pdf", prompt)
        self.assertIn("social_search", prompt)
        self.assertIn("Wikimedia Commons", prompt)
        self.assertIn("As an AI", prompt)
        self.assertIn("I hope this helps", prompt)


if __name__ == "__main__":
    unittest.main()
