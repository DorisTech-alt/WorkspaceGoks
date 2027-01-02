"""Tests for app.knowledge.store - SQLite knowledge base with FTS5."""
import unittest
import tempfile
from pathlib import Path
import app.knowledge.store as store


class KnowledgeStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp_db = Path(tempfile.mktemp(suffix=".db"))
        store.DB_PATH = self.tmp_db
        store.init_db()

    def tearDown(self):
        self.tmp_db.unlink(missing_ok=True)

    def test_remember_and_entries(self):
        slug = store.remember("lesson", "Validate all user input", source="test")
        self.assertIsInstance(slug, str)
        self.assertTrue(slug.startswith("lessons-"))

        entries = store.entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["text"], "Validate all user input")
        self.assertEqual(entries[0]["kind"], "lessons")
        self.assertEqual(entries[0]["slug"], slug)

    def test_entries_filtered_by_kind(self):
        store.remember("fact", "Python has a GIL", source="test")
        store.remember("lesson", "Use type hints", source="test")

        facts = store.entries(kind="fact")
        self.assertEqual(len(facts), 1)
        self.assertEqual(facts[0]["kind"], "facts")

        lessons = store.entries(kind="lesson")
        self.assertEqual(len(lessons), 1)
        self.assertEqual(lessons[0]["kind"], "lessons")

    def test_search(self):
        store.remember("lesson", "Always validate user input before processing", source="test")
        store.remember("fact", "Python is a programming language", source="test")

        results = store.search("validate user input")
        self.assertEqual(len(results), 1)
        self.assertIn("validate", results[0]["text"].lower())

    def test_search_no_results(self):
        store.remember("lesson", "Use type hints", source="test")
        results = store.search("nonexistent term xyz")
        self.assertEqual(len(results), 0)

    def test_forget(self):
        store.remember("fact", "The earth is round", source="test")
        self.assertEqual(len(store.entries()), 1)

        deleted = store.forget("fact", "The earth is round")
        self.assertTrue(deleted)
        self.assertEqual(len(store.entries()), 0)

        # Forget non-existent
        deleted2 = store.forget("fact", "Does not exist")
        self.assertFalse(deleted2)

    def test_duplicate_remember_updates(self):
        slug1 = store.remember("lesson", "Use type hints", source="test")
        slug2 = store.remember("lesson", "Use type hints", source="updated")
        self.assertEqual(slug1, slug2)
        self.assertEqual(len(store.entries()), 1)
        self.assertEqual(store.entries()[0]["source"], "updated")


if __name__ == "__main__":
    unittest.main()
