"""Tests for app.security.paths - workspace-scoped file access control."""
import os
import unittest
from pathlib import Path
from app.security.paths import resolve, blocked


class PathsTests(unittest.TestCase):
    def setUp(self):
        self.workspace = Path("/tmp/test_ws_resolve").resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)

    def test_relative_path_inside_workspace(self):
        result = resolve("sub/file.txt", self.workspace)
        self.assertEqual(result, self.workspace / "sub" / "file.txt")

    def test_blocked_env_file(self):
        with self.assertRaises(ValueError):
            resolve(".env", self.workspace)

    def test_blocked_ssh_dir(self):
        with self.assertRaises(ValueError):
            resolve(".ssh/id_rsa", self.workspace)

    def test_outside_workspace_blocked(self):
        with self.assertRaises(ValueError):
            resolve("/etc/passwd", self.workspace)

    def test_home_scope_allows_home(self):
        result = resolve("~/file.txt", self.workspace, scope="home")
        self.assertEqual(result, Path.home() / "file.txt")

    def test_full_scope_allows_anywhere(self):
        result = resolve("/etc/passwd", self.workspace, scope="full")
        # On Windows, absolute paths resolve to the current drive letter
        expected = Path("/etc/passwd")
        if os.name == "nt":
            expected = Path(Path.cwd().drive + "/etc/passwd")
        self.assertEqual(result, expected)

    def test_blocked_function(self):
        self.assertTrue(blocked(Path("/home/user/.ssh/id_rsa")))
        self.assertTrue(blocked(Path("/home/user/.env")))
        self.assertFalse(blocked(Path("/home/user/project/file.txt")))


if __name__ == "__main__":
    unittest.main()
