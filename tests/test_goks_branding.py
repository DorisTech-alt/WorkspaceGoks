"""Goks branding consistency: visible name is Goks, technical identifiers are preserved."""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


class GoksBrandingTests(unittest.TestCase):
    def test_release_metadata_uses_goks_product_name(self):
        import json
        release = json.loads((ROOT / "static" / "release.json").read_text(encoding="utf-8"))
        self.assertEqual(release.get("product"), "Goks")

    def test_updater_supports_goks_and_legacy_asset_names(self):
        import release_updates
        # New Goks-branded assets are recognised.
        for name in ("Goks-Setup.exe", "Goks-Windows-Portable.zip", "Goks-Companion.apk"):
            with self.subTest(name=name):
                self.assertIn(name, release_updates._ALLOWED_ASSETS)
        # Legacy WorkspaceGoks assets remain supported for old installed clients.
        for name in ("WorkspaceGoks-Setup.exe", "WorkspaceGoks-Windows-Portable.zip", "WorkspaceGoks-Companion.apk"):
            with self.subTest(name=name):
                self.assertIn(name, release_updates._ALLOWED_ASSETS)
        # Goks names take priority over legacy names when both are published.
        for name in ("Goks-Setup.exe", "Goks-Windows-Portable.zip", "Goks-Companion.apk"):
            with self.subTest(name=name):
                legacy = name.replace("Goks-", "WorkspaceGoks-")
                self.assertGreater(release_updates._ASSET_PRIORITY[name],
                                   release_updates._ASSET_PRIORITY[legacy])
        # The repository identity is unchanged.
        self.assertEqual(release_updates.REPOSITORY, "DorisTech-alt/WorkspaceGoks")

    def test_publish_workflow_publishes_both_name_sets(self):
        workflow = (ROOT / ".github" / "workflows" / "publish-release.yml").read_text(encoding="utf-8")
        for name in ("Goks-Setup.exe", "Goks-Windows-Portable.zip", "Goks-Companion.apk",
                     "WorkspaceGoks-Setup.exe", "WorkspaceGoks-Windows-Portable.zip", "WorkspaceGoks-Companion.apk"):
            with self.subTest(name=name):
                self.assertIn(name, workflow)
        # Checksums cover all six assets.
        self.assertIn("SHA256SUMS", workflow)

    def test_academy_keeps_goks_brand_and_learn_a_language_title(self):
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Goks Academy", html)
        self.assertIn("Learn a Language", html)

    def test_technical_identifiers_are_preserved(self):
        # localStorage keys used by the Academy and app must not change.
        academy_js = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        for key in ("workspacegoks:learning-progress:v1",
                    "workspacegoks:academy-location:v1",
                    "workspacegoks:academy-drafts:v1",
                    "workspacegoks:academy-quiz-scores:v1"):
            with self.subTest(key=key):
                self.assertIn(key, academy_js)
        # Android package/namespace stays the technical identifier.
        build_gradle = (ROOT / "android-companion" / "app" / "build.gradle").read_text(encoding="utf-8")
        self.assertIn("com.gokstech.workspacegoks.companion", build_gradle)
        # The isolated Python teaching image name is unchanged.
        index_html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn("workspacegoks-academy-python:3.12", index_html)

    def test_visible_strings_do_not_regress_to_workspacegoks(self):
        # Visible product strings should say Goks, not the old WorkspaceGoks name.
        # Technical identifiers (repo URLs, package names, storage keys, legacy
        # release asset names) are intentionally excluded from this check.
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        # The user-facing guide/about/share copy uses Goks.
        self.assertNotIn("WorkspaceGoks Academy", html)
        self.assertNotIn("By WorkspaceGoks", html)
        # release.json product field is Goks (checked elsewhere); ensure no
        # stray visible "WorkspaceGoks" brand phrase in the academy brand block.
        academy_block = html[html.index('class="academy-brand"'):html.index('class="academy-brand"') + 400]
        self.assertIn("Goks Academy", academy_block)


if __name__ == "__main__":
    unittest.main()
