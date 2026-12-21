import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import governance
import validation_engine
import change_protection
import remote_recovery


class ValidationRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.project = self.base / "sample-project"
        self.project.mkdir()
        self.checkpoints = self.base / "checkpoints"
        self.checkpoints.mkdir()
        self.runs = self.base / "runs"
        self.runs.mkdir()
        self.audit = self.base / "audit.jsonl"
        self.patches = [
            patch.object(governance, "CHECKPOINTS", self.checkpoints),
            patch.object(governance, "AUDIT", self.audit),
            patch.object(validation_engine, "RUNS", self.runs),
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def test_failed_validation_can_restore_original_file_and_remove_new_file(self):
        original = self.project / "app.py"
        original.write_text("value = 1\n", encoding="utf-8")
        session_id = validation_engine.prepare_change(self.project, original)
        original.write_text("def broken(:\n", encoding="utf-8")
        new_file = self.project / "created.txt"
        validation_engine.prepare_change(self.project, new_file)
        new_file.write_text("created during edit\n", encoding="utf-8")

        record = validation_engine.run_validation(session_id)
        self.assertEqual(record["latest_report"]["status"], "failed")
        self.assertTrue(record["rollback_available"])

        result = validation_engine.rollback(session_id, confirmed=True)
        self.assertEqual(result["status"], "rolled_back")
        self.assertEqual(original.read_text("utf-8"), "value = 1\n")
        self.assertFalse(new_file.exists())
        self.assertTrue((self.checkpoints / f"{result['safety_checkpoint']}.zip").exists())

    def test_manual_failed_validation_does_not_become_an_edit_session(self):
        (self.project / "broken.py").write_text("if True print('no')\n", encoding="utf-8")
        run_id = validation_engine.create_manual_validation(self.project)
        record = validation_engine.run_validation(run_id)
        self.assertEqual(record["status"], "failed")
        self.assertEqual(record["session_state"], "closed")
        self.assertFalse(record["rollback_available"])

    def test_approved_commands_run_without_secret_environment_variables_and_can_be_retried(self):
        run_id = validation_engine.create_manual_validation(self.project)
        record = validation_engine.run_validation(run_id)
        record["latest_report"]["tests"] = [{
            "id": "controlled-test", "label": "Controlled test", "command": [sys.executable, "-c", "import os,sys; print('secret_present='+str(bool(os.getenv('WORKBENCH_API_KEY')))); sys.exit(1)"],
            "display_command": "python -c <approved test>", "timeout_seconds": 10, "requires_approval": True
        }]
        record["latest_report"]["status"] = "awaiting_test_approval"
        record["status"] = "awaiting_test_approval"
        validation_engine._write_record(record)
        with patch.dict(os.environ, {"WORKBENCH_API_KEY": "do-not-pass-this-to-tests"}):
            failed = validation_engine.run_approved_tests(run_id, ["controlled-test"])
            self.assertEqual(failed["status"], "failed")
            output = failed["latest_report"]["approved_test_runs"][-1]["output"]
            self.assertIn("secret_present=False", output)
            self.assertNotIn("do-not-pass-this-to-tests", output)
            failed["latest_report"]["tests"][0]["command"] = [sys.executable, "-c", "print('retry passed')"]
            validation_engine._write_record(failed)
            passed = validation_engine.run_approved_tests(run_id, ["controlled-test"])
        self.assertEqual(passed["status"], "passed")
        self.assertTrue(passed["latest_report"]["can_declare_fully_tested"])

    def test_detects_project_test_commands_without_executing_them(self):
        (self.project / "package.json").write_text(json.dumps({"scripts": {"test": "node test.js"}}), encoding="utf-8")
        (self.project / "app.js").write_text("const answer = 42;\n", encoding="utf-8")
        real_which = validation_engine.shutil.which
        with patch.object(validation_engine.shutil, "which", side_effect=lambda name: real_which(name) if name == "node" else "/usr/bin/npm" if name == "npm" else None):
            run_id = validation_engine.create_manual_validation(self.project)
            record = validation_engine.run_validation(run_id)
        self.assertEqual(record["status"], "awaiting_test_approval")
        self.assertTrue(any(x["id"] == "javascript-test" for x in record["latest_report"]["tests"]))
        self.assertFalse(record["latest_report"].get("approved_test_runs"))

    def test_shell_command_changes_are_detected_and_can_be_rolled_back(self):
        original = self.project / "app.py"
        original.write_text("value = 1\n", encoding="utf-8")
        tracking = validation_engine.begin_command_change(self.project)
        original.write_text("def broken(:\n", encoding="utf-8")
        created = self.project / "generated.py"
        created.write_text("print('new')\n", encoding="utf-8")
        run_id = validation_engine.finish_command_change(tracking, "python build.py")
        self.assertIsNotNone(run_id)
        record = validation_engine.run_validation(run_id)
        self.assertEqual(record["latest_report"]["status"], "failed")
        self.assertEqual(record["latest_report"]["change_source"], "approved shell command")
        result = validation_engine.rollback(run_id, confirmed=True)
        self.assertEqual(result["status"], "rolled_back")
        self.assertEqual(original.read_text("utf-8"), "value = 1\n")
        self.assertFalse(created.exists())

    def test_read_only_shell_command_creates_no_validation_session(self):
        tracking = validation_engine.begin_command_change(self.project)
        run_id = validation_engine.finish_command_change(tracking, "git status --short")
        self.assertIsNone(run_id)

    def test_remote_mutation_record_is_not_locally_rollbackable_or_complete(self):
        run_id = validation_engine.record_external_tool_operation(self.project, "GitHub", "create_commit")
        record = validation_engine.run_validation(run_id)
        self.assertEqual(record["latest_report"]["status"], "external_change_review_required")
        self.assertFalse(record["rollback_available"])
        self.assertFalse(record["latest_report"]["can_declare_validated"])


class ChangeProtectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.project = self.base / "external-project"
        self.project.mkdir()
        self.checkpoints = self.base / "checkpoints"; self.checkpoints.mkdir()
        self.blobs = self.base / "blobs"; self.blobs.mkdir()
        self.events = self.base / "events"; self.events.mkdir()
        self.roots_file = self.base / "roots.json"
        self.audit = self.base / "audit.jsonl"
        self.patches = [
            patch.object(governance, "CHECKPOINTS", self.checkpoints),
            patch.object(governance, "AUDIT", self.audit),
            patch.object(change_protection, "ROOT", self.base / "protection"),
            patch.object(change_protection, "BLOBS", self.blobs),
            patch.object(change_protection, "EVENTS", self.events),
            patch.object(change_protection, "ROOTS", self.roots_file),
        ]
        for item in self.patches: item.start()

    def tearDown(self):
        for item in reversed(self.patches): item.stop()
        self.temp.cleanup()

    def test_registered_external_folder_detects_and_restores_modified_file(self):
        target = self.project / "app.py"
        target.write_text("value = 1\n", encoding="utf-8")
        root = change_protection.register_root(self.project, "External project")
        target.write_text("value = 2\n", encoding="utf-8")
        changes = change_protection.scan_root(root["id"])
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["kind"], "modified")
        restored = change_protection.restore_event(changes[0]["id"], confirmed=True)
        self.assertEqual(restored["status"], "restored")
        self.assertEqual(target.read_text("utf-8"), "value = 1\n")
        self.assertTrue((self.checkpoints / f"{restored['safety_checkpoint']}.zip").exists())

    def test_registered_external_folder_detects_new_and_deleted_files(self):
        old = self.project / "old.txt"; old.write_text("old", encoding="utf-8")
        root = change_protection.register_root(self.project)
        old.unlink(); new = self.project / "new.txt"; new.write_text("new", encoding="utf-8")
        changes = change_protection.scan_root(root["id"])
        kinds = {x["path"]:x["kind"] for x in changes}
        self.assertEqual(kinds, {"new.txt":"created", "old.txt":"deleted"})
        deleted = next(x for x in changes if x["kind"] == "deleted")
        change_protection.restore_event(deleted["id"], confirmed=True)
        self.assertEqual(old.read_text("utf-8"), "old")
        created = next(x for x in changes if x["kind"] == "created")
        change_protection.restore_event(created["id"], confirmed=True)
        self.assertFalse(new.exists())

    def test_monitor_skips_credential_files(self):
        (self.project / ".env").write_text("API_KEY=secret-value", encoding="utf-8")
        (self.project / "safe.txt").write_text("safe", encoding="utf-8")
        root = change_protection.register_root(self.project)
        self.assertEqual(root["baseline_files"], 1)
        self.assertNotIn(".env", change_protection._load_roots()[root["id"]]["baseline"])


class RemoteRecoveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.audit_patch = patch.object(governance, "AUDIT", Path(self.temp.name) / "audit.jsonl")
        self.audit_patch.start()

    def tearDown(self):
        self.audit_patch.stop()
        self.temp.cleanup()

    async def test_remote_revert_requires_explicit_confirmation(self):
        with self.assertRaisesRegex(ValueError, "Explicit confirmation"):
            await remote_recovery.revert_commit("github", "owner/repo", "a"*40)

    async def test_remote_revert_requires_token_without_leaking_it(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "token is not configured"):
                await remote_recovery.revert_commit("github", "owner/repo", "a"*40, confirmed=True)

    async def test_github_recovery_uses_provider_revert_api_and_returns_new_sha(self):
        class Response:
            status_code = 201
            def json(self): return {"sha":"b"*40,"html_url":"https://github.com/owner/repo/commit/"+"b"*40}
        class Client:
            def __init__(self, **kwargs): pass
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
            async def post(self, url, headers, json):
                self.url=url; self.headers=headers
                return Response()
        with patch.dict(os.environ, {"GOKS_GITHUB_TOKEN":"test-token"}), patch.object(remote_recovery.httpx, "AsyncClient", Client):
            result=await remote_recovery.revert_commit("github","owner/repo","a"*40,confirmed=True)
        self.assertEqual(result["status"],"revert_commit_created")
        self.assertEqual(result["revert_commit"],"b"*40)
        self.assertIn("/commit/" + "b"*40, result["url"])


if __name__ == "__main__":
    unittest.main()
