"""Tests for app.sessions - session management with file locking."""
import unittest
import tempfile
import shutil
from pathlib import Path
import app.sessions as sessions


class SessionsTests(unittest.TestCase):
    def setUp(self):
        self.orig_hist = sessions.HIST
        self.tmp_hist = Path(tempfile.mkdtemp())
        sessions.HIST = self.tmp_hist

    def tearDown(self):
        sessions.HIST = self.orig_hist
        shutil.rmtree(self.tmp_hist, ignore_errors=True)

    def test_save_and_get(self):
        messages = [
            {"role": "system", "content": "You are Goks."},
            {"role": "user", "content": "Hello"},
        ]
        sessions.save_session("session-1", messages)
        loaded = sessions.get_session("session-1")
        self.assertEqual(len(loaded), 2)
        self.assertEqual(loaded[0]["role"], "system")
        self.assertEqual(loaded[1]["content"], "Hello")

    def test_new_session_returns_system_only(self):
        loaded = sessions.get_session("brand-new-session")
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0]["role"], "system")

    def test_list_sessions(self):
        sessions.save_session("session-a", [{"role": "user", "content": "First chat"}])
        sessions.save_session("session-b", [{"role": "user", "content": "Second chat"}])
        listing = sessions.list_sessions()
        self.assertEqual(len(listing["items"]), 2)

    def test_list_sessions_pagination(self):
        for i in range(5):
            sessions.save_session(f"session-{i}", [{"role": "user", "content": f"Chat {i}"}])
        page1 = sessions.list_sessions(limit=2, offset=0)
        self.assertEqual(len(page1["items"]), 2)
        self.assertTrue(page1["has_more"])
        page2 = sessions.list_sessions(limit=2, offset=2)
        self.assertEqual(len(page2["items"]), 2)

    def test_list_sessions_search(self):
        sessions.save_session("s1", [{"role": "user", "content": "Python programming"}])
        sessions.save_session("s2", [{"role": "user", "content": "JavaScript basics"}])
        results = sessions.list_sessions(query="Python")
        self.assertEqual(len(results["items"]), 1)
        self.assertEqual(results["items"][0]["id"], "s1")

    def test_delete_session(self):
        sessions.save_session("temp", [{"role": "user", "content": "bye"}])
        self.assertTrue(sessions.delete_session("temp"))
        self.assertEqual(len(sessions.list_sessions()["items"]), 0)
        self.assertFalse(sessions.delete_session("temp"))


if __name__ == "__main__":
    unittest.main()
