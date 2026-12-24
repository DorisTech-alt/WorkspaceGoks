import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import server


class ChatHistoryPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.history_dir = Path(self.temp.name) / "history"
        self.history_patch = patch.object(server, "HIST", self.history_dir)
        self.history_patch.start()
        self.original_sessions = dict(server.sessions)
        server.sessions.clear()

    def tearDown(self):
        server.sessions.clear()
        server.sessions.update(self.original_sessions)
        self.history_patch.stop()
        self.temp.cleanup()

    def test_first_user_turn_is_saved_before_assistant_reply(self):
        chat_id = "123e4567-e89b-12d3-a456-426614174000"
        history = [
            {"role": "system", "content": server.SYSTEM},
            {"role": "user", "content": "My first message must survive a provider outage."},
        ]
        server.sessions[chat_id] = history

        server.save_session(chat_id)

        saved = server.chat_file(chat_id)
        self.assertTrue(saved.is_file())
        payload = json.loads(saved.read_text("utf-8"))
        self.assertEqual(payload["id"], chat_id)
        self.assertEqual(payload["messages"][-1]["content"], history[-1]["content"])
        self.assertIs(server.sessions[chat_id], history)
        self.assertFalse(saved.with_suffix(".tmp").exists())

    def test_streaming_saves_keep_the_same_history_list_object(self):
        chat_id = "123e4567-e89b-12d3-a456-426614174001"
        history = [{"role": "user", "content": "First turn"}]
        server.sessions[chat_id] = history
        server.save_session(chat_id)
        history.append({"role": "assistant", "content": "First reply"})
        server.save_session(chat_id)

        saved = json.loads(server.chat_file(chat_id).read_text("utf-8"))
        self.assertIs(server.sessions[chat_id], history)
        self.assertEqual([item["role"] for item in saved["messages"]], ["user", "assistant"])

    def test_saved_history_api_paginates_without_dropping_older_chats(self):
        for index in range(5):
            chat_id = f"123e4567-e89b-12d3-a456-42661417400{index}"
            path = server.chat_file(chat_id)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({
                "id": chat_id, "title": f"History page {index}",
                "updated": 100 - index,
                "messages": [{"role": "user", "content": f"Unique history text {index}"}],
            }), encoding="utf-8")
            os.utime(path, (1000 - index, 1000 - index))

        first = server.list_chats(limit=2, offset=0)
        second = server.list_chats(limit=2, offset=2)
        third = server.list_chats(limit=2, offset=4)

        self.assertEqual(len(first["items"]), 2)
        self.assertEqual(len(second["items"]), 2)
        self.assertEqual(len(third["items"]), 1)
        self.assertTrue(first["has_more"])
        self.assertTrue(second["has_more"])
        self.assertFalse(third["has_more"])
        ids = [item["id"] for page in (first, second, third) for item in page["items"]]
        self.assertEqual(len(ids), 5)
        self.assertEqual(len(set(ids)), 5)

    def test_saved_history_search_filters_across_pages(self):
        chat_id = "123e4567-e89b-12d3-a456-426614174009"
        path = server.chat_file(chat_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "id": chat_id, "title": "Design notes", "updated": 10,
            "messages": [{"role": "user", "content": "Remember the live preview editor."}],
        }), encoding="utf-8")
        result = server.list_chats(q="live preview", limit=10, offset=0)
        self.assertEqual([item["id"] for item in result["items"]], [chat_id])
        self.assertIn("live preview", result["items"][0]["snippet"].lower())


if __name__ == "__main__":
    unittest.main()
