import unittest

import model_catalog


class ModelCatalogueTests(unittest.TestCase):
    def test_catalogue_has_task_based_choices_without_user_entered_tags(self):
        report = model_catalog.recommendations({
            "ram_available": 16 * 1024**3, "ram_total": 32 * 1024**3,
            "disk_free": 100 * 1024**3,
        })
        titles = {item["title"] for item in report["models"]}
        self.assertIn("Everyday assistant", titles)
        self.assertIn("Coding helper", titles)
        self.assertIn("Reasoning starter", titles)
        self.assertIn("Image understanding", titles)
        self.assertTrue(all(item["id"] and item["url"] for item in report["models"]))

    def test_low_memory_device_gets_warnings_without_hiding_models(self):
        report = model_catalog.recommendations({
            "ram_available": 1 * 1024**3, "ram_total": 4 * 1024**3,
            "disk_free": 2 * 1024**3,
        })
        self.assertEqual(len(report["models"]), len(model_catalog.MODEL_PRESETS))
        self.assertFalse(any(item["recommended"] for item in report["models"]))
        self.assertTrue(all(item["ram_guidance"] for item in report["models"]))

    def test_installed_model_is_marked_by_exact_ollama_tag(self):
        report = model_catalog.recommendations({
            "ram_available": 8 * 1024**3, "ram_total": 16 * 1024**3,
            "disk_free": 30 * 1024**3,
        }, ["qwen2.5-coder:1.5b"])
        coder = next(item for item in report["models"] if item["title"] == "Coding helper")
        self.assertTrue(coder["installed"])

    def test_disk_shortage_is_reported_separately_from_ram_fit(self):
        report = model_catalog.recommendations({
            "ram_available": 16 * 1024**3, "ram_total": 16 * 1024**3,
            "disk_free": 500 * 1024**2,
        })
        self.assertTrue(all(item["ram_ok"] for item in report["models"]))
        self.assertTrue(all(not item["disk_ok"] for item in report["models"]))


if __name__ == "__main__":
    unittest.main()
