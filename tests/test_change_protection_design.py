import base64
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import change_protection
import design_lib
import governance
import paths
import remote_recovery


class DesignReferenceTests(unittest.TestCase):
    def test_open_source_reference_catalogue_is_license_aware(self):
        records = design_lib.list_references()
        self.assertGreaterEqual(len(records), 8)
        self.assertTrue(all(x.get('license') in {'MIT', 'ISC'} for x in records))
        self.assertTrue(all(x.get('source_url', '').startswith('https://') and x.get('license_url', '').startswith('https://') for x in records))

    def test_reference_lookup_rejects_unknown_and_invalid_names(self):
        self.assertIsNone(design_lib.get_reference('../tokens'))
        self.assertIsNone(design_lib.get_reference('not-a-real-reference'))

    def test_design_tokens_include_complete_foundation_scales(self):
        tokens = design_lib.load_tokens()
        self.assertIn('weight', tokens['type'])
        self.assertIn('leading', tokens['type'])
        self.assertIn('tracking', tokens['type'])
        self.assertIn('shadow', tokens)
        self.assertIn('breakpoints', tokens['layout'])

class SeedUpdateTests(unittest.TestCase):
    def test_new_library_assets_are_added_without_overwriting_user_edits(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            source = base / "bundled"; source.mkdir()
            destination = base / "user-data"
            (source / "design-system").mkdir()
            (source / "design-system" / "existing.json").write_text('{"version": 2}', encoding="utf-8")
            (source / "design-system" / "new-template.json").write_text('{"name": "new"}', encoding="utf-8")
            existing_dest = destination / "design-system"
            existing_dest.mkdir(parents=True)
            (existing_dest / "existing.json").write_text('{"version": 1, "custom": true}', encoding="utf-8")
            paths._copy_missing_tree(source, destination)
            self.assertEqual(json.loads((existing_dest / "existing.json").read_text("utf-8")), {"version": 1, "custom": True})
            self.assertEqual(json.loads((existing_dest / "new-template.json").read_text("utf-8")), {"name": "new"})


class ChangeProtectionHardeningTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root = self.base / "repo"; self.root.mkdir()
        self.blobs = self.base / "blobs"; self.blobs.mkdir()
        self.events = self.base / "events"; self.events.mkdir()
        self.checkpoints = self.base / "checkpoints"; self.checkpoints.mkdir()
        self.audit = self.base / "audit.jsonl"
        self.roots_file = self.base / "roots.json"
        self.patches = [
            patch.object(change_protection, "ROOT", self.base / "protection"),
            patch.object(change_protection, "BLOBS", self.blobs),
            patch.object(change_protection, "EVENTS", self.events),
            patch.object(change_protection, "ROOTS", self.roots_file),
            patch.object(governance, "CHECKPOINTS", self.checkpoints),
            patch.object(governance, "AUDIT", self.audit),
        ]
        for item in self.patches: item.start()

    def tearDown(self):
        for item in reversed(self.patches): item.stop()
        self.temp.cleanup()

    def test_unavailable_read_is_not_reported_as_file_deletion(self):
        file = self.root / "app.py"; file.write_text("version=1", encoding="utf-8")
        registered = change_protection.register_root(self.root)
        fake_stats = {"files_seen": 1, "tracked_files": 0, "excluded_protected": 0,
                      "excluded_oversize": 0, "snapshot_capacity": 0, "unavailable": 1,
                      "file_limit_reached": False}
        with patch.object(change_protection, "_scan", return_value=({}, fake_stats)), \
             patch.object(change_protection, "_read_snapshot", return_value=(None, "unavailable")):
            events = change_protection.scan_root(registered["id"])
        self.assertEqual(events, [])
        self.assertIn("app.py", change_protection._load_roots()[registered["id"]]["baseline"])

    def test_file_limit_does_not_turn_unscanned_existing_files_into_deletions(self):
        old = self.root / "z-old.txt"; old.write_text("old", encoding="utf-8")
        registered = change_protection.register_root(self.root)
        new = self.root / "a-new.txt"; new.write_text("new", encoding="utf-8")
        with patch.object(change_protection, "MAX_FILES", 1):
            events = change_protection.scan_root(registered["id"])
        self.assertFalse(any(x["path"] == "z-old.txt" and x["kind"] == "deleted" for x in events))
        self.assertTrue(any(x["path"] == "a-new.txt" and x["kind"] == "created" for x in events))

    def test_oversized_file_is_reported_as_unprotected_not_deleted(self):
        file = self.root / "app.py"; file.write_text("small", encoding="utf-8")
        registered = change_protection.register_root(self.root)
        file.write_text("this content is now larger than limit", encoding="utf-8")
        with patch.object(change_protection, "MAX_FILE", 10):
            events = change_protection.scan_root(registered["id"])
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["kind"], "tracking_suspended")
        self.assertFalse(events[0]["restore_available"])

    def test_restore_refuses_to_overwrite_a_later_edit(self):
        file = self.root / "app.py"; file.write_text("version=1", encoding="utf-8")
        registered = change_protection.register_root(self.root)
        file.write_text("version=2", encoding="utf-8")
        event = change_protection.scan_root(registered["id"])[0]
        file.write_text("version=3", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "changed again"):
            change_protection.restore_event(event["id"], confirmed=True)
        self.assertEqual(file.read_text("utf-8"), "version=3")

    def test_paused_folder_keeps_recovery_history_and_can_be_resumed(self):
        file = self.root / "app.py"; file.write_text("before", encoding="utf-8")
        registered = change_protection.register_root(self.root)
        file.write_text("after", encoding="utf-8")
        event = change_protection.scan_root(registered["id"])[0]
        self.assertTrue(change_protection.remove_root(registered["id"]))
        paused = next(x for x in change_protection.list_roots() if x["id"] == registered["id"])
        self.assertFalse(paused["enabled"])
        with self.assertRaisesRegex(ValueError, "paused"):
            change_protection.scan_root(registered["id"])
        resumed = change_protection.register_root(self.root)
        self.assertEqual(resumed["id"], registered["id"])
        self.assertTrue(resumed["enabled"])
        change_protection.restore_event(event["id"], confirmed=True)
        self.assertEqual(file.read_text("utf-8"), "before")

    def test_restore_refuses_a_symlink_introduced_after_change_detection(self):
        file = self.root / "app.py"; file.write_text("before", encoding="utf-8")
        registered = change_protection.register_root(self.root)
        file.write_text("after", encoding="utf-8")
        event = change_protection.scan_root(registered["id"])[0]
        other = self.root / "other.txt"; other.write_text("do not touch", encoding="utf-8")
        file.unlink()
        file.symlink_to(other)
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            change_protection.restore_event(event["id"], confirmed=True)
        self.assertEqual(other.read_text("utf-8"), "do not touch")

    def test_system_data_and_application_folders_cannot_be_registered(self):
        app_data = self.base / "app-data"; app_data.mkdir()
        workspace = app_data / "workspace"; workspace.mkdir()
        libraries = app_data / "libraries"; libraries.mkdir()
        bundle = app_data / "bundle"; bundle.mkdir()
        with patch.object(change_protection, "DATA", app_data), \
             patch.object(change_protection, "BUNDLE", bundle), \
             patch.object(change_protection, "WORKSPACE_DEFAULT", workspace), \
             patch.dict(os.environ, {"WORKSPACE": str(workspace)}):
            self.assertEqual(change_protection._safe_root(workspace), workspace.resolve())
            project = self.base / "separate-project"; project.mkdir()
            self.assertEqual(change_protection._safe_root(project), project.resolve())
            with self.assertRaisesRegex(ValueError, "Goks system data"):
                change_protection._safe_root(libraries)
            with self.assertRaisesRegex(ValueError, "Goks system data"):
                change_protection._safe_root(app_data)
            with self.assertRaisesRegex(ValueError, "Goks system data"):
                change_protection._safe_root(bundle)
            with self.assertRaisesRegex(ValueError, "Goks system data"):
                change_protection._safe_root(self.base)
            with self.assertRaisesRegex(ValueError, "Goks system data"):
                change_protection._safe_root(self.base / "app-data" / "..")

    def test_watchdog_handlers_keep_their_own_registered_root(self):
        class BaseHandler:
            pass
        class FakeObserver:
            instances = []
            def __init__(self): self.handler = None; self.path = None; self.started = False; self.__class__.instances.append(self)
            def schedule(self, handler, path, recursive=True): self.handler = handler; self.path = path
            def start(self): self.started = True
            def stop(self): self.started = False
            def join(self, timeout=None): pass

        root_a = self.base / "a"; root_b = self.base / "b"
        root_a.mkdir(); root_b.mkdir()
        file_a = root_a / "a.txt"; file_a.write_text("a1", encoding="utf-8")
        file_b = root_b / "b.txt"; file_b.write_text("b1", encoding="utf-8")
        observer_map = {}
        with patch.object(change_protection, "_MONITOR_STARTED", True), \
             patch.object(change_protection, "_OBSERVERS", observer_map), \
             patch.object(change_protection, "_watchdog_types", return_value=(BaseHandler, FakeObserver)):
            a = change_protection.register_root(root_a)
            b = change_protection.register_root(root_b)
            self.assertEqual(len(FakeObserver.instances), 2)
            file_a.write_text("a2", encoding="utf-8")
            FakeObserver.instances[0].handler.on_modified(SimpleNamespace(is_directory=False, src_path=str(file_a)))
            file_b.write_text("b2", encoding="utf-8")
            FakeObserver.instances[1].handler.on_modified(SimpleNamespace(is_directory=False, src_path=str(file_b)))
            events_a = change_protection.list_events(a["id"])
            events_b = change_protection.list_events(b["id"])
            self.assertTrue(any(x["path"] == "a.txt" for x in events_a))
            self.assertTrue(any(x["path"] == "b.txt" for x in events_b))


class DesignLibraryTests(unittest.TestCase):
    def test_industry_assets_templates_presets_and_playbooks_exist(self):
        templates = {x["name"] for x in design_lib.all_templates()}
        components = {x["name"] for x in design_lib.all_components()}
        presets = {x["name"] for x in design_lib.list_presets()}
        patterns = {x["name"] for x in design_lib.list_patterns()}
        self.assertTrue({"commerce-storefront", "commerce-product-page", "trading-terminal",
                         "trading-bot-dashboard", "wallet-overview", "software-project-dashboard",
                         "agency-marketing-website", "auth-sign-in", "project-kanban", "account-settings", "support-center", "product-onboarding"}.issubset(templates))
        self.assertTrue({"product-card", "wallet-balance-card", "market-ticker", "risk-limit-card",
                         "transaction-row", "breadcrumb", "avatar-stack", "filter-toolbar", "activity-timeline", "notification-item", "file-dropzone", "segmented-control", "progress-stepper"}.issubset(components))
        self.assertTrue({"commerce-atelier", "fintech-terminal", "wallet-modern", "saas-indigo"}.issubset(presets))
        self.assertGreaterEqual(len(patterns), 7)

    def test_every_industry_preset_passes_all_colour_contrast_checks(self):
        for preset in design_lib.list_presets():
            failed = [x for x in design_lib.contrast_report(design_lib.preset_tokens(preset["name"])) if not x["passes"]]
            self.assertEqual(failed, [], preset["name"])

    def test_templates_pass_without_accessibility_errors_and_search_is_relevant(self):
        for item in design_lib.all_templates():
            errors = [x for x in design_lib.check_all(item.get("html", ""), item.get("css", "")) if x["level"] == "error"]
            self.assertEqual(errors, [], item["name"])
        self.assertIn("trading-bot-dashboard", {x["name"] for x in design_lib.search("trading bot", 10)})
        self.assertIn("wallet-transfer", {x["name"] for x in design_lib.search("wallet transfer", 10)})
        self.assertIn("commerce-checkout-flow", {x["name"] for x in design_lib.search("checkout flow", 10)})
        self.assertIn("fintech-terminal", {x["name"] for x in design_lib.search("fintech terminal", 10)})
        self.assertIn("creative-studio", {x["name"] for x in design_lib.search("agency creative website", 20)})

    def test_template_export_contains_editable_html_css_and_usage_notes(self):
        data, filename = design_lib.template_export("wallet-overview")
        self.assertIn("wallet-overview", filename)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = set(z.namelist())
            self.assertTrue({"wallet-overview/index.html", "wallet-overview/styles.css", "wallet-overview/README.md"}.issubset(names))
            self.assertIn("not a connected payment", z.read("wallet-overview/README.md").decode("utf-8"))

    def test_full_design_export_includes_templates_presets_and_ux_playbooks(self):
        data, _filename = design_lib.build_export()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = set(z.namelist())
            self.assertIn("goks-design-system/TEMPLATES.md", names)
            self.assertIn("goks-design-system/UX_PATTERNS.md", names)
            self.assertIn("goks-design-system/patterns/trading-risk-controls.md", names)
            self.assertIn("goks-design-system/presets/fintech-terminal.json", names)
            manifest = json.loads(z.read("goks-design-system/manifest.json"))
            self.assertGreaterEqual(len(manifest["templates"]), 15)
            self.assertGreaterEqual(len(manifest["ux_patterns"]), 12)
            self.assertGreaterEqual(len(manifest["open_source_references"]), 8)
            self.assertEqual(manifest["design_token_version"], "1.2.0")


class RemoteFileRecoveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.audit_patch = patch.object(governance, "AUDIT", Path(self.temp.name) / "audit.jsonl")
        self.audit_patch.start()

    def tearDown(self):
        self.audit_patch.stop()
        self.temp.cleanup()

    async def test_file_restore_validates_path_before_remote_request(self):
        with patch.dict(os.environ, {"GOKS_GITHUB_TOKEN": "test-token"}), self.assertRaisesRegex(ValueError, "safe repository-relative"):
            await remote_recovery.restore_file("github", "owner/repo", "../secret.txt", "a"*40, "main", True)

    async def test_gitlab_file_restore_can_recreate_a_missing_file(self):
        old_content = b"restored text"
        class Response:
            def __init__(self, status, data): self.status_code, self.data, self.text = status, data, json.dumps(data)
            def json(self): return self.data
        class Client:
            def __init__(self, **kwargs): self.methods=[]
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
            async def get(self, url, headers, params):
                self.methods.append(("GET",url,params))
                if params["ref"] == "a"*40:
                    return Response(200,{"file_name":"readme.txt","content":base64.b64encode(old_content).decode(),"size":len(old_content)})
                return Response(404,{"message":"file not found"})
            async def post(self,url,headers,json):
                self.payload=json
                return Response(201,{"commit_id":"c"*40,"web_url":"https://gitlab.com/group/project/-/commit/"+"c"*40})
        client_ref={}
        def make_client(**kwargs):
            client_ref["client"]=Client(**kwargs);return client_ref["client"]
        with patch.dict(os.environ,{"GOKS_GITLAB_TOKEN":"test-token"}), patch.object(remote_recovery.httpx,"AsyncClient",make_client):
            result=await remote_recovery.restore_file("gitlab","group/project","README.md","a"*40,"main",True)
        self.assertEqual(result["status"],"file_restored_by_new_commit")
        self.assertEqual(result["restore_commit"],"c"*40)
        self.assertEqual(base64.b64decode(client_ref["client"].payload["content"]),old_content)
        self.assertEqual(client_ref["client"].payload["encoding"],"base64")

    async def test_github_file_restore_creates_a_new_commit_using_historical_content(self):
        old_content = b"export const title = 'old';\n"
        class Response:
            def __init__(self, status, data): self.status_code, self.data, self.text = status, data, json.dumps(data)
            def json(self): return self.data
        class Client:
            def __init__(self, **kwargs): self.calls=[]
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
            async def get(self, url, headers, params):
                self.calls.append(("GET", url, params))
                if params["ref"] == "history-sha" or params["ref"] == "a"*40:
                    return Response(200, {"type":"file", "content":base64.b64encode(old_content).decode(), "sha":"historical-blob"})
                return Response(200, {"type":"file", "sha":"current-blob"})
            async def put(self, url, headers, json):
                self.payload=json
                return Response(200, {"commit":{"sha":"b"*40,"html_url":"https://github.com/owner/repo/commit/"+"b"*40}})
        client_ref = {}
        def make_client(**kwargs):
            c=Client(**kwargs);client_ref["client"]=c;return c
        with patch.dict(os.environ, {"GOKS_GITHUB_TOKEN":"test-token"}), patch.object(remote_recovery.httpx, "AsyncClient", make_client):
            result = await remote_recovery.restore_file("github", "owner/repo", "src/app.js", "a"*40, "main", True)
        self.assertEqual(result["status"], "file_restored_by_new_commit")
        self.assertEqual(result["restore_commit"], "b"*40)
        self.assertEqual(base64.b64decode(client_ref["client"].payload["content"]), old_content)
        self.assertEqual(client_ref["client"].payload["sha"], "current-blob")
        self.assertEqual(client_ref["client"].payload["branch"], "main")


if __name__ == "__main__":
    unittest.main()
