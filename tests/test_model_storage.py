import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import model_manager


class ModelStorageSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = self.root / "models"
        self.parts = self.store / ".partial"
        self.parts.mkdir(parents=True)
        self.state = self.root / "model_downloads.json"
        self.state.write_text("[]", encoding="utf-8")
        self.jobs = {}
        self.patches = [
            patch.object(model_manager, "STORE", self.store),
            patch.object(model_manager, "PARTS", self.parts),
            patch.object(model_manager, "STATE", self.state),
            patch.object(model_manager, "_jobs", self.jobs),
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def test_cleanup_only_removes_orphaned_partial_downloads(self):
        retained = self.parts / "paused.part"
        orphan = self.parts / "orphan.part"
        retained.write_bytes(b"keep-resumable")
        orphan.write_bytes(b"delete-orphan")
        self.jobs["paused-job"] = {"id": "paused-job", "part": str(retained), "status": "paused"}
        preview = model_manager.temporary_cleanup_preview()
        self.assertEqual(preview["files"], 1)
        self.assertEqual(preview["bytes"], len(b"delete-orphan"))
        result = model_manager.cleanup_temporary_downloads()
        self.assertFalse(orphan.exists())
        self.assertTrue(retained.exists())
        self.assertEqual(result["freed_bytes"], len(b"delete-orphan"))

    def test_downloaded_model_removal_is_confined_to_model_store(self):
        model = self.store / "demo.Q4_K_M.GGUF"
        model.write_bytes(b"model-data")
        self.assertEqual(model_manager.downloaded_gguf_files()[0]["name"], model.name)
        result = model_manager.remove_downloaded_gguf(model.name)
        self.assertEqual(result["removed"], model.name)
        self.assertFalse(model.exists())

    def test_downloaded_model_removal_rejects_paths_and_missing_files(self):
        with self.assertRaises(ValueError):
            model_manager.remove_downloaded_gguf("../outside.gguf")
        with self.assertRaises(FileNotFoundError):
            model_manager.remove_downloaded_gguf("missing.gguf")

    def test_downloaded_model_removal_rejects_symlink(self):
        outside = self.root / "outside.gguf"
        outside.write_bytes(b"keep-outside")
        link = self.store / "linked.gguf"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are not available on this runner.")
        with self.assertRaises(ValueError):
            model_manager.remove_downloaded_gguf(link.name)
        self.assertTrue(outside.exists())
        self.assertTrue(link.is_symlink())

    def test_removing_downloaded_source_does_not_delete_ollama_model_record(self):
        model = self.store / "installed-source.gguf"
        model.write_bytes(b"model-data")
        self.jobs["done"] = {
            "id": "done", "destination": str(model), "status": "complete",
            "downloaded": model.stat().st_size,
        }
        model_manager.remove_downloaded_gguf(model.name)
        self.assertEqual(self.jobs["done"]["status"], "source_removed")
        self.assertEqual(self.jobs["done"]["downloaded"], 0)


if __name__ == "__main__":
    unittest.main()
