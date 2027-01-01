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
        for url in (
            "http://media.example/video.mp4",
            "http://localhost.attacker.example/video.mp4",
            "http://127.0.0.1.attacker.example/video.mp4",
            "//attacker.example/video.mp4",
            "https:///missing-host/video.mp4",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                server._media_result({"url": url}, "video")

    def test_accepts_exact_loopback_media_urls(self):
        for url in (
            "http://localhost:8188/output/video.mp4",
            "http://127.0.0.1:8188/output/video.mp4",
            "http://[::1]:8188/output/video.mp4",
            "https://cdn.example/video.mp4?signature=abc",
        ):
            with self.subTest(url=url):
                data, output_url = server._media_result({"url": url}, "video")
                self.assertIsNone(data)
                self.assertEqual(output_url, url)

    def test_media_candidates_do_not_promote_protocol_relative_or_lookalike_hosts(self):
        payload = {
            "result": "//attacker.example/video.mp4",
            "output": "http://localhost.attacker.example/video.mp4",
        }
        self.assertEqual(server._media_candidates(payload), [payload])

    def test_generated_files_use_unique_names_and_detect_png(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(server, "WORKSPACE", Path(tmp).resolve()):
            first = server._save_generated_media(PNG_BYTES, "image", "image/png")
            second = server._save_generated_media(PNG_BYTES, "image", "image/png")
            self.assertTrue(first.startswith("images/"))
            self.assertTrue(first.endswith(".png"))
            self.assertNotEqual(first, second)
            self.assertEqual((Path(tmp) / first).read_bytes(), PNG_BYTES)

    def test_video_generation_polls_async_job_until_media_is_ready(self):
        class FakeResponse:
            def __init__(self, payload=None, content=b"", content_type="application/json", status_code=200):
                self._payload = payload
                self.content = content
                self.headers = {"content-type": content_type}
                self.status_code = status_code
                self.text = ""

            def json(self):
                return self._payload

        post_response = FakeResponse({
            "id": "job-123",
            "status": "queued",
            "status_url": "/v1/jobs/job-123",
        })
        poll_responses = iter([
            FakeResponse({"status": "processing"}),
            FakeResponse({"status": "completed", "result": {"video_url": "https://media.example/video.mp4"}}),
        ])
        requested = []
        with patch.object(server.httpx, "post", return_value=post_response), \
             patch.object(server.httpx, "get", side_effect=lambda url, **_kwargs: requested.append(url) or next(poll_responses)), \
             patch.object(server.time, "sleep"):
            result = server._call_media_service(
                "https://video.example/v1/generate", "test-key", "A flower opening", "video"
            )

        self.assertEqual(result, "Video URL: https://media.example/video.mp4")
        self.assertEqual(requested, ["https://video.example/v1/jobs/job-123"] * 2)

    def test_media_polling_rejects_a_different_host(self):
        class FakeResponse:
            status_code = 200
            headers = {"content-type": "application/json"}
            content = b""
            text = ""

            @staticmethod
            def json():
                return {"status": "queued", "poll_url": "https://other.example/job/1"}

        with patch.object(server.httpx, "post", return_value=FakeResponse()), \
             patch.object(server.httpx, "get") as get:
            with self.assertRaisesRegex(RuntimeError, "same-host polling URL"):
                server._call_media_service(
                    "https://video.example/v1/generate", "", "A flower opening", "video"
                )
        get.assert_not_called()

    def test_media_polling_reports_failed_provider_jobs(self):
        class FakeResponse:
            status_code = 200
            headers = {"content-type": "application/json"}
            content = b""
            text = ""

            def __init__(self, payload):
                self.payload = payload

            def json(self):
                return self.payload

        post_response = FakeResponse({"status": "queued", "status_url": "/jobs/1"})
        failed_response = FakeResponse({"status": "failed", "error": {"message": "Provider rejected this request."}})
        with patch.object(server.httpx, "post", return_value=post_response), \
             patch.object(server.httpx, "get", return_value=failed_response), \
             patch.object(server.time, "sleep"):
            with self.assertRaisesRegex(RuntimeError, "Provider rejected this request"):
                server._call_media_service(
                    "https://video.example/generate", "", "A flower opening", "video"
                )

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

    def test_missing_services_use_local_image_renderer_and_explain_video_requirement(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(server, "WORKSPACE", Path(tmp).resolve()), \
             patch.object(server, "_media_service_settings", return_value=("", "", "not connected")):
            image_result = server.generate_image("A flower")
            video_result = server.generate_video("A flower opening")
            saved = list((Path(tmp) / "images").glob("*.png"))
            png_bytes = saved[0].read_bytes() if len(saved) == 1 else b""
        self.assertIn("built-in local graphic renderer", image_result)
        self.assertIn("No external AI image-generation API endpoint", image_result)
        self.assertEqual(len(saved), 1)
        self.assertTrue(png_bytes.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertIn("video-generation service", video_result)


if __name__ == "__main__":
    unittest.main()
