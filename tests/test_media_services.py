import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import media_services


class MediaServiceConfigTests(unittest.TestCase):
    def test_save_and_read_endpoint_without_returning_secret(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(media_services, "FILE", Path(folder) / "media.json"):
            result = media_services.set_service("image", "https://images.example/v1/generate", "secret-value")
            self.assertTrue(result["configured"])
            public = media_services.public_config()["image"]
            self.assertEqual(public["url"], "https://images.example/v1/generate")
            self.assertTrue(public["has_api_key"])
            self.assertNotIn("api_key", public)
            self.assertEqual(media_services.get_service("image")["api_key"], "secret-value")

    def test_blank_key_keeps_existing_key_when_endpoint_changes(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(media_services, "FILE", Path(folder) / "media.json"):
            media_services.set_service("video", "https://video.example/generate", "video-secret")
            media_services.set_service("video", "https://video.example/v2/generate", "")
            saved = media_services.get_service("video")
            self.assertEqual(saved["url"], "https://video.example/v2/generate")
            self.assertEqual(saved["api_key"], "video-secret")

    def test_blank_endpoint_disables_and_removes_saved_service(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(media_services, "FILE", Path(folder) / "media.json"):
            media_services.set_service("image", "https://images.example/generate", "secret")
            result = media_services.set_service("image", "", "")
            self.assertFalse(result["configured"])
            self.assertFalse(media_services.public_config()["image"]["configured"])

    def test_allows_http_only_for_loopback_local_services(self):
        self.assertEqual(media_services.validate_endpoint("http://127.0.0.1:8188/prompt"),
                         "http://127.0.0.1:8188/prompt")
        self.assertEqual(media_services.validate_endpoint("http://localhost:8188/generate"),
                         "http://localhost:8188/generate")
        with self.assertRaises(ValueError):
            media_services.validate_endpoint("http://images.example/generate")
        with self.assertRaises(ValueError):
            media_services.validate_endpoint("https://images.example/has spaces")

    def test_rejects_urls_with_embedded_credentials_or_query(self):
        for url in ("https://user:pass@images.example/generate",
                    "https://images.example/generate?token=secret",
                    "https://images.example/generate#fragment"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                media_services.validate_endpoint(url)

    def test_environment_override_does_not_report_saved_key_as_active(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(media_services, "FILE", Path(folder) / "media.json"):
            media_services.set_service("image", "https://saved.example/generate", "saved-key")
            with patch.dict("os.environ", {"LOCAL_IMAGE_API_URL": "http://127.0.0.1:8000/generate",
                                           "LOCAL_IMAGE_API_KEY": ""}):
                public = media_services.public_config()["image"]
            self.assertFalse(public["has_api_key"])
            self.assertTrue(public["managed_by_environment"])

    def test_environment_endpoints_override_saved_configuration(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(media_services, "FILE", Path(folder) / "media.json"):
            media_services.set_service("image", "https://saved.example/generate", "saved-key")
            with patch.dict("os.environ", {"LOCAL_IMAGE_API_URL": "http://127.0.0.1:8000/generate"}):
                public = media_services.public_config()["image"]
            self.assertEqual(public["url"], "http://127.0.0.1:8000/generate")
            self.assertEqual(public["mode"], "local")
            self.assertTrue(public["managed_by_environment"])


if __name__ == "__main__":
    unittest.main()
