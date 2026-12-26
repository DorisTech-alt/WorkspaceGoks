import unittest

import chat_search


class ChatSearchTests(unittest.TestCase):
    def test_search_finds_user_and_assistant_message_text_case_insensitively(self):
        chat = {
            "title": "Website planning",
            "messages": [
                {"role": "user", "content": "Build a simple shop."},
                {"role": "assistant", "content": "We can use React and Vite."},
            ],
        }
        self.assertIn("React", chat_search.find_chat_match(chat, "react"))

    def test_search_includes_tool_output_and_arguments(self):
        chat = {
            "title": "Tool work",
            "messages": [
                {"role": "assistant", "content": "", "tool_calls": [{
                    "function": {"name": "read_file", "arguments": {"path": "src/config.py"}}
                }]},
                {"role": "tool", "content": "Found the database migration."},
            ],
        }
        self.assertIn("database migration", chat_search.find_chat_match(chat, "database"))
        self.assertIn("src/config.py", chat_search.find_chat_match(chat, "config.py"))

    def test_search_returns_none_for_empty_or_missing_terms(self):
        chat = {"title": "Nothing", "messages": []}
        self.assertIsNone(chat_search.find_chat_match(chat, ""))
        self.assertIsNone(chat_search.find_chat_match(chat, "missing"))

    def test_search_excerpt_is_bounded(self):
        chat = {"title": "Large chat", "messages": [{"content": "x" * 5000 + "needle" + "y" * 5000}]}
        excerpt = chat_search.find_chat_match(chat, "needle")
        self.assertLessEqual(len(excerpt), 220)
        self.assertIn("needle", excerpt)


if __name__ == "__main__":
    unittest.main()
