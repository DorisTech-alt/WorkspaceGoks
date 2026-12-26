import unittest
from unittest.mock import patch

import httpx
import server


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeOllamaClient:
    def __init__(self, tags=None, running=None, tags_error=None, running_error=None):
        self.tags = tags if tags is not None else {"models": []}
        self.running = running if running is not None else {"models": []}
        self.tags_error = tags_error
        self.running_error = running_error

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def get(self, url):
        if url.endswith("/api/tags"):
            if self.tags_error:
                raise self.tags_error
            return FakeResponse(self.tags)
        if url.endswith("/api/ps"):
            if self.running_error:
                raise self.running_error
            return FakeResponse(self.running)
        raise AssertionError(f"Unexpected Ollama URL: {url}")


class ModelResourceOverviewTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.hardware = {
            "ram_total": 16 * 1024**3,
            "ram_available": 8 * 1024**3,
            "ram_used": 8 * 1024**3,
            "disk_total": 512 * 1024**3,
            "disk_used": 200 * 1024**3,
            "disk_free": 312 * 1024**3,
        }
        self.downloaded = [
            {"name": "small.gguf", "size": 100, "modified": 1},
            {"name": "large.gguf", "size": 250, "modified": 2},
        ]
        self.cleanup = {"files": 1, "bytes": 50, "items": ["orphan.part"]}

    async def call_overview(self, client):
        with (
            patch.object(server.model_manager, "hardware", return_value=self.hardware),
            patch.object(server.model_manager, "downloaded_gguf_files", return_value=self.downloaded),
            patch.object(server.model_manager, "temporary_cleanup_preview", return_value=self.cleanup),
            patch.object(server, "SETTINGS", {"memory_saver": True}),
            patch.object(server.httpx, "AsyncClient", return_value=client),
        ):
            return await server.resource_overview()

    async def test_running_ollama_with_no_installed_models_is_available(self):
        result = await self.call_overview(FakeOllamaClient())

        self.assertTrue(result["ollama_available"])
        self.assertIsNone(result["ollama_error"])
        self.assertEqual(result["installed_models"], [])
        self.assertEqual(result["loaded_models"], [])
        self.assertEqual(result["installed_model_bytes"], 0)
        self.assertEqual(result["downloaded_model_bytes"], 350)
        self.assertTrue(result["memory_saver"])

    async def test_resource_overview_reports_installed_and_downloaded_storage_totals(self):
        client = FakeOllamaClient(
            tags={"models": [
                {"name": "coder:latest", "size": 1_000},
                {"name": "vision:latest", "size": 2_500},
            ]},
            running={"models": [{"name": "coder:latest"}]},
        )
        result = await self.call_overview(client)

        self.assertTrue(result["ollama_available"])
        self.assertEqual(result["installed_model_bytes"], 3_500)
        self.assertEqual(result["downloaded_model_bytes"], 350)
        self.assertEqual(result["loaded_models"], ["coder:latest"])
        self.assertEqual(result["temporary_cleanup"]["bytes"], 50)

    async def test_unreachable_ollama_is_reported_separately_from_an_empty_store(self):
        request = httpx.Request("GET", "http://127.0.0.1:11434/api/tags")
        client = FakeOllamaClient(
            tags_error=httpx.ConnectError("connection refused", request=request)
        )
        result = await self.call_overview(client)

        self.assertFalse(result["ollama_available"])
        self.assertIn("Start Ollama", result["ollama_error"])
        self.assertEqual(result["installed_models"], [])
        self.assertEqual(result["loaded_models"], [])

    async def test_loaded_model_list_failure_does_not_mark_ollama_unavailable(self):
        request = httpx.Request("GET", "http://127.0.0.1:11434/api/ps")
        client = FakeOllamaClient(
            tags={"models": [{"name": "coder:latest", "size": 900}]},
            running_error=httpx.ConnectError("temporary failure", request=request),
        )
        result = await self.call_overview(client)

        self.assertTrue(result["ollama_available"])
        self.assertIsNone(result["ollama_error"])
        self.assertIn("loaded-model list", result["loaded_models_error"])
        self.assertEqual(result["installed_model_bytes"], 900)
        self.assertEqual(result["loaded_models"], [])


if __name__ == "__main__":
    unittest.main()
