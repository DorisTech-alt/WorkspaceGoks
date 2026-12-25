import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import server


PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"test-image-payload"


class MediaGenerationTests(unittest.TestCase):
    def test_accepts_nested_openai_style_image_base64(self):
        encoded = base64.b64encode(PNG_BYTES).decode("ascii")
        data, url = server._media_result({"data": [{"b64_json": encoded}]}, "image")
        self.assertEqual(data, PNG_BYTES)
        self.assertIsNone(url)

    def test_accepts_image_base64_data_url(self):
        encoded = base64.b64encode(PNG_BYTES).decode("ascii")
        data, url = server._media_result(
            {"image_base64": "data:image/png;base64," + encoded}, "image"
        )
        self.assertEqual(data, PNG_BYTES)
        self.assertIsNone(url)

    def test_accepts_secure_video_url(self):
        data, url = server._media_result(
            {"data": [{"video_url": "https://media.example/video.mp4"}]}, "video"
        )
        self.assertIsNone(data)
        self.assertEqual(url, "https://media.example/video.mp4")

    def test_rejects_untrusted_plain_http_media_url(self):
        with self.assertRaises(ValueError):
            server._media_result({"url": "http://media.example/video.mp4"}, "video")

    def test_generated_files_use_unique_names_and_detect_png(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(server, "WORKSPACE", Path(tmp)):
            first = server._save_generated_media(PNG_BYTES, "image", "image/png")
            second = server._save_generated_media(PNG_BYTES, "image", "image/png")
            self.assertTrue(first.startswith("images/"))
            self.assertTrue(first.endswith(".png"))
            self.assertNotEqual(first, second)
            self.assertEqual((Path(tmp) / first).read_bytes(), PNG_BYTES)

    def test_web_search_retries_temporary_provider_errors(self):
        attempts = {"count": 0}

        class FlakySearch:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def text(self, _query, max_results=5):
                attempts["count"] += 1
                if attempts["count"] < 3:
                    raise RuntimeError("temporary failure")
                return [{"title": "Search result", "href": "https://example.com", "body": "A result."}]

        with patch.object(server, "DDGS", FlakySearch), patch.object(server.time, "sleep"):
            rows, error = server._web_search_rows("test query", 5)
        self.assertEqual(attempts["count"], 3)
        self.assertEqual(error, "")
        self.assertEqual(rows[0]["title"], "Search result")

    def test_search_results_are_formatted_as_readable_text(self):
        result = server._format_search_rows([
            {"title": "A useful result", "href": "https://example.com", "body": "A short summary."}
        ])
        self.assertIn("A useful result\nhttps://example.com\nA short summary.", result)
        self.assertNotIn("\\n", result)

    def test_missing_image_and_video_services_explain_the_requirement(self):
        with patch.object(server, "LOCAL_IMAGE_API_URL", ""), patch.object(server, "IMAGE_API_URL", ""), \
             patch.object(server, "LOCAL_VIDEO_API_URL", ""), patch.object(server, "VIDEO_API_URL", ""):
            self.assertIn("image-generation API endpoint", server.generate_image("A flower"))
            self.assertIn("video-generation service", server.generate_video("A flower opening"))


if __name__ == "__main__":
    unittest.main()
