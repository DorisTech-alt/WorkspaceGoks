import unittest
from unittest.mock import Mock

import release_updates


class ReleaseUpdateTests(unittest.TestCase):
    def release(self, **overrides):
        value = {
            "tag_name": "v1.4.0",
            "draft": False,
            "prerelease": False,
            "html_url": "https://github.com/DorisTech-alt/WorkspaceGoks/releases/tag/v1.4.0",
            "published_at": "2026-12-24T00:00:00Z",
            "body": "Security and reliability updates.",
            "assets": [
                {"name": "WorkspaceGoks-Setup.exe", "browser_download_url":
                 "https://github.com/DorisTech-alt/WorkspaceGoks/releases/download/v1.4.0/WorkspaceGoks-Setup.exe"},
                {"name": "WorkspaceGoks-Companion.apk", "browser_download_url":
                 "https://github.com/DorisTech-alt/WorkspaceGoks/releases/download/v1.4.0/WorkspaceGoks-Companion.apk"},
                {"name": "malicious.exe", "browser_download_url":
                 "https://evil.example/malicious.exe"},
            ],
        }
        value.update(overrides)
        return value

    def test_newer_release_is_detected_and_only_known_github_assets_are_linked(self):
        result = release_updates.format_release_check("1.3.0", self.release())
        self.assertEqual(result["status"], "update_available")
        self.assertEqual(result["latest_version"], "v1.4.0")
        self.assertIn("windows_setup", result["assets"])
        self.assertIn("android_apk", result["assets"])
        self.assertNotIn("malicious.exe", str(result["assets"]))

    def test_same_or_older_release_is_not_reported_as_an_update(self):
        result = release_updates.format_release_check("1.4.0", self.release(tag_name="v1.4.0"))
        self.assertEqual(result["status"], "current")
        result = release_updates.format_release_check("1.5.0", self.release(tag_name="v1.4.0"))
        self.assertEqual(result["status"], "current")

    def test_prerelease_and_draft_are_rejected(self):
        with self.assertRaises(ValueError):
            release_updates.format_release_check("1.3.0", self.release(prerelease=True))
        with self.assertRaises(ValueError):
            release_updates.format_release_check("1.3.0", self.release(draft=True))

    def test_invalid_tags_hosts_and_asset_paths_are_not_trusted(self):
        with self.assertRaises(ValueError):
            release_updates.format_release_check("1.3.0", self.release(tag_name="latest"))
        bad = self.release(html_url="https://evil.example/release")
        with self.assertRaises(ValueError):
            release_updates.format_release_check("1.3.0", bad)
        mismatched_asset = self.release(assets=[{
            "name": "WorkspaceGoks-Setup.exe",
            "browser_download_url": "https://github.com/DorisTech-alt/WorkspaceGoks/releases/download/v1.4.0/unknown.exe",
        }])
        result = release_updates.format_release_check("1.3.0", mismatched_asset)
        self.assertNotIn("windows_setup", result["assets"])

    def test_goks_branded_assets_are_preferred_when_both_names_exist(self):
        release = self.release(assets=[
            {"name": "WorkspaceGoks-Setup.exe", "browser_download_url":
             "https://github.com/DorisTech-alt/WorkspaceGoks/releases/download/v1.4.0/WorkspaceGoks-Setup.exe"},
            {"name": "WorkspaceGoks-Windows-Portable.zip", "browser_download_url":
             "https://github.com/DorisTech-alt/WorkspaceGoks/releases/download/v1.4.0/WorkspaceGoks-Windows-Portable.zip"},
            {"name": "WorkspaceGoks-Companion.apk", "browser_download_url":
             "https://github.com/DorisTech-alt/WorkspaceGoks/releases/download/v1.4.0/WorkspaceGoks-Companion.apk"},
            {"name": "Goks-Setup.exe", "browser_download_url":
             "https://github.com/DorisTech-alt/WorkspaceGoks/releases/download/v1.4.0/Goks-Setup.exe"},
            {"name": "Goks-Windows-Portable.zip", "browser_download_url":
             "https://github.com/DorisTech-alt/WorkspaceGoks/releases/download/v1.4.0/Goks-Windows-Portable.zip"},
            {"name": "Goks-Companion.apk", "browser_download_url":
             "https://github.com/DorisTech-alt/WorkspaceGoks/releases/download/v1.4.0/Goks-Companion.apk"},
        ])
        assets = release_updates.format_release_check("1.3.0", release)["assets"]
        self.assertTrue(assets["windows_setup"].endswith("/Goks-Setup.exe"))
        self.assertTrue(assets["windows_portable"].endswith("/Goks-Windows-Portable.zip"))
        self.assertTrue(assets["android_apk"].endswith("/Goks-Companion.apk"))

    def test_goks_branded_asset_urls_still_need_matching_github_paths(self):
        release = self.release(assets=[{
            "name": "Goks-Setup.exe",
            "browser_download_url": "https://github.com/DorisTech-alt/WorkspaceGoks/releases/download/v1.4.0/other.exe",
        }])
        self.assertNotIn("windows_setup", release_updates.format_release_check("1.3.0", release)["assets"])

    def test_missing_release_returns_a_non_error_status(self):
        response = Mock(status_code=404)
        response.status_code = 404
        response.raise_for_status.return_value = None
        result = release_updates.check_latest_release("1.3.0", client_get=lambda *a, **k: response)
        self.assertEqual(result["status"], "no_release")


if __name__ == "__main__":
    unittest.main()
