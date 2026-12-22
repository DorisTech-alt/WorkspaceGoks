import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import online_models


class OnlineProviderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.file_patch = patch.object(online_models, "FILE", Path(self.temp.name) / "providers.json")
        self.file_patch.start()

    def tearDown(self):
        self.file_patch.stop()
        self.temp.cleanup()

    def test_save_and_list_never_exposes_api_key(self):
        saved = online_models.save_provider(
            "deepseek", "DeepSeek", "https://api.deepseek.com", "test-secret-key",
            "deepseek-flash\ndeepseek-v4-pro",
        )
        self.assertTrue(saved["has_api_key"])
        self.assertNotIn("api_key", saved)
        self.assertNotIn("test-secret-key", str(online_models.list_providers()))

    def test_model_reference_resolves_only_configured_models(self):
        online_models.save_provider("zai-glm", "Z.ai GLM", "https://api.z.ai/api/paas/v4",
                                    "test-secret-key", "glm-5.4")
        provider, model = online_models.resolve_model("online::zai-glm::glm-5.4")
        self.assertEqual(provider["name"], "Z.ai GLM")
        self.assertEqual(model, "glm-5.4")
        with self.assertRaises(ValueError):
            online_models.resolve_model("online::zai-glm::not-configured")

    def test_rejects_insecure_remote_urls(self):
        with self.assertRaises(ValueError):
            online_models.save_provider("bad-api", "Bad API", "http://example.com/v1",
                                        "test-secret-key", "model")

    def test_allows_loopback_openai_compatible_endpoint(self):
        saved = online_models.save_provider("local-api", "Local API", "http://127.0.0.1:1234/v1",
                                             "local-test-key", "local-model")
        self.assertEqual(saved["base_url"], "http://127.0.0.1:1234/v1")

    def test_delete_removes_provider(self):
        online_models.save_provider("deepseek", "DeepSeek", "https://api.deepseek.com",
                                    "test-secret-key", "deepseek-flash")
        self.assertEqual(online_models.delete_provider("deepseek"), {"ok": True})
        self.assertEqual(online_models.list_providers(), [])


if __name__ == "__main__":
    unittest.main()
