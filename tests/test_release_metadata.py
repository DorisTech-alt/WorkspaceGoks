import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class ReleaseMetadataTests(unittest.TestCase):
    def test_release_version_and_owner_details_are_consistent(self):
        release = json.loads((ROOT / "static" / "release.json").read_text("utf-8"))
        self.assertEqual(release["version"], "1.4.0")
        self.assertEqual(release["developer"], "Oyafunke adewunmi joel")
        self.assertEqual(release["publisher"], "Oyafunke adewunmi joel")
        self.assertEqual(release["company"], "Adegoke Technologies Limited")
        self.assertEqual(release["support_email"], "wunmiade69@gmail.com")

    def test_new_pages_and_rights_are_bundled_in_frontend(self):
        html = (ROOT / "static" / "index.html").read_text("utf-8")
        for marker in ('id="guide"', 'id="updates"', 'id="about"', 'id="guideBtn"', 'id="updatesBtn"', 'id="aboutBtn"', 'release.json'):
            self.assertIn(marker, html)
        self.assertIn("Oyafunke adewunmi joel", html)
        self.assertIn("Adegoke Technologies Limited", html)
        self.assertIn("Copy chat", html)
        self.assertIn("Share chat", html)
        self.assertIn("addEventListener('paste'", html)
        self.assertIn("async function copyTextToClipboard", html)
        self.assertNotIn("navigator.clipboard.writeText(text)", html)
        self.assertIn("simple user guide", html)
        self.assertNotIn("Online models receive the same active Workbench tools", html)
        self.assertIn("wunmiade69@gmail.com", html)

    def test_installer_and_executable_metadata_match_release(self):
        installer = (ROOT / "installer.iss").read_text("utf-8")
        version_info = (ROOT / "version_info.txt").read_text("utf-8")
        self.assertIn('#define AppVersion "1.4.0"', installer)
        self.assertIn("AppPublisher=Oyafunke adewunmi joel", installer)
        self.assertIn("VersionInfoCompany=Adegoke Technologies Limited", installer)
        self.assertIn("StringStruct('CompanyName', 'Adegoke Technologies Limited')", version_info)
        self.assertIn("StringStruct('ProductVersion', '1.4.0')", version_info)

    def test_windows_workflow_checks_current_company_and_version(self):
        workflow = (ROOT / ".github" / "workflows" / "build-windows.yml").read_text("utf-8")
        self.assertIn('$exeInfo.CompanyName -ne "Adegoke Technologies Limited"', workflow)
        self.assertIn('$exeInfo.ProductVersion -ne "1.4.0"', workflow)
        self.assertNotIn('$exeInfo.CompanyName -ne "Oyafunke adewunmi joel"', workflow)
        self.assertNotIn('$exeInfo.ProductVersion -ne "1.2.0"', workflow)

    def test_tagged_windows_releases_require_verified_authenticode_signatures(self):
        workflow = (ROOT / ".github" / "workflows" / "build-windows.yml").read_text("utf-8")
        for marker in (
            "WINDOWS_SIGNING_PFX_BASE64",
            "WINDOWS_SIGNING_PFX_PASSWORD",
            'if ($env:GITHUB_REF_TYPE -eq "tag")',
            '$signtool.FullName sign',
            '$signtool.FullName verify',
            "Get-AuthenticodeSignature",
            "certificateIdentity",
            "Adegoke Technologies Limited",
            "signed=false",
            'throw "A tagged Windows release must be signed.',
        ):
            self.assertIn(marker, workflow)

        guide = (ROOT / "WINDOWS_CODE_SIGNING.md").read_text("utf-8")
        self.assertIn("Settings → Secrets and variables → Actions", guide)
        self.assertIn("Do not commit the PFX file", guide)
        self.assertIn("SmartScreen reputation is separate", guide)

    def test_creator_usage_terms_are_packaged(self):
        terms = (ROOT / "PRODUCT-RIGHTS.md").read_text("utf-8")
        self.assertIn("may not sell, resell, sublicense", terms)
        self.assertIn("written permission", terms)


if __name__ == "__main__":
    unittest.main()
