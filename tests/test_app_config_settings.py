"""Tests for app.config.settings - unified settings management."""
import unittest
import tempfile
from pathlib import Path
from app.config.settings import Settings


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mktemp(suffix=".json"))

    def tearDown(self):
        self.tmp.unlink(missing_ok=True)

    def test_defaults(self):
        s = Settings(self.tmp)
        self.assertEqual(s.get("scope"), "workspace")
        self.assertEqual(s.get("auto_tune"), True)
        self.assertEqual(s.get("memory_saver"), False)

    def test_persistence(self):
        s = Settings(self.tmp)
        s.set("scope", "home")
        s.set("auto_tune", False)
        s.save()
        s2 = Settings(self.tmp)
        self.assertEqual(s2.get("scope"), "home")
        self.assertEqual(s2.get("auto_tune"), False)

    def test_invalid_scope_rejected(self):
        s = Settings(self.tmp)
        with self.assertRaises(ValueError):
            s.set("scope", "invalid")

    def test_unknown_key_rejected(self):
        s = Settings(self.tmp)
        with self.assertRaises(KeyError):
            s.set("nonexistent_key", "value")

    def test_media_endpoint_env_precedence(self):
        import os
        s = Settings(self.tmp)
        s.set("media_image_endpoint", "http://saved.example")
        os.environ["IMAGE_API_URL"] = "https://env.example"
        try:
            self.assertEqual(s.media_endpoint("image"), "https://env.example")
        finally:
            del os.environ["IMAGE_API_URL"]

    def test_as_dict(self):
        s = Settings(self.tmp)
        d = s.as_dict()
        self.assertIn("scope", d)
        self.assertIn("auto_tune", d)


if __name__ == "__main__":
    unittest.main()
