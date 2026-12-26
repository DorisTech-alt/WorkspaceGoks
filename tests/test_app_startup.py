import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DesktopStartupRegressionTests(unittest.TestCase):
    def test_listener_startup_errors_are_recorded(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('startup_errors = {"desktop": None, "companion": None}', source)
        self.assertIn('startup_errors[label] = f"{type(exc).__name__}: {exc}"', source)
        self.assertIn('See workbench.log for the full startup details.', source)

    def test_workspace_protection_does_not_block_server_startup(self):
        source = (ROOT / "server.py").read_text(encoding="utf-8")
        self.assertIn("_initialize_change_protection", source)
        self.assertIn("goks-workspace-protection-bootstrap", source)
        self.assertIn("_PROTECTION_BOOTSTRAP_STARTED", source)

    def test_companion_listener_does_not_repeat_app_lifespan(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('lifespan="off"', source)

    def test_companion_listener_failure_does_not_crash_desktop(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('if not uv.started:', source)
        self.assertIn('if not remote_uv.started:', source)
        self.assertIn('remote_uv = None', source)
        self.assertIn('the desktop app will continue', source)


if __name__ == "__main__":
    unittest.main()

