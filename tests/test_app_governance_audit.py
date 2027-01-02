"""Tests for app.governance.audit - signed audit log chain."""
import unittest
import tempfile
from pathlib import Path
import app.governance.audit as audit_mod


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.orig_file = audit_mod.AUDIT_FILE
        self.tmp_file = Path(tempfile.mktemp(suffix=".jsonl"))
        self.tmp_file.parent.mkdir(parents=True, exist_ok=True)
        audit_mod.AUDIT_FILE = self.tmp_file

    def tearDown(self):
        audit_mod.AUDIT_FILE = self.orig_file
        self.tmp_file.unlink(missing_ok=True)

    def test_write_and_verify_chain(self):
        audit_mod.audit("action one", 1, "success")
        audit_mod.audit("action two", 2, "failed", {"reason": "test"})
        audit_mod.audit("action three", 3, "warning")

        result = audit_mod.verify_chain()
        self.assertTrue(result["valid"])
        self.assertEqual(result["entries_checked"], 3)
        self.assertEqual(result["breaks"], [])

    def test_hash_chain_linked(self):
        e1 = audit_mod.audit("first", 1, "success")
        e2 = audit_mod.audit("second", 2, "success")
        e3 = audit_mod.audit("third", 3, "success")

        self.assertEqual(e2["prev_hash"], e1["hash"])
        self.assertEqual(e3["prev_hash"], e2["hash"])

    def test_tamper_detection(self):
        audit_mod.audit("first", 1, "success")
        audit_mod.audit("second", 2, "success")

        # Tamper with the first entry
        lines = self.tmp_file.read_text().splitlines()
        import json
        entry = json.loads(lines[0])
        entry["result"] = "tampered"
        lines[0] = json.dumps(entry)
        self.tmp_file.write_text("\n".join(lines))

        result = audit_mod.verify_chain()
        self.assertFalse(result["valid"])
        self.assertGreater(len(result["breaks"]), 0)

    def test_empty_audit_file(self):
        if self.tmp_file.exists():
            self.tmp_file.unlink()
        result = audit_mod.verify_chain()
        self.assertTrue(result["valid"])
        self.assertEqual(result["entries_checked"], 0)


if __name__ == "__main__":
    unittest.main()
