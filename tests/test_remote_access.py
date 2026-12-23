import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import remote_access


class RemoteAccessPairingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_state = dict(remote_access._STATE)
        self.file_patch = patch.object(remote_access, "STATE_FILE", Path(self.temp.name) / "remote.json")
        self.file_patch.start()
        remote_access._STATE.update(remote_access._default())
        remote_access._PAIR_FAILURES.clear()

    def tearDown(self):
        remote_access._STATE.clear()
        remote_access._STATE.update(self.old_state)
        remote_access._PAIR_FAILURES.clear()
        self.file_patch.stop()
        self.temp.cleanup()

    def test_remote_access_is_disabled_by_default(self):
        status = remote_access.status()
        self.assertFalse(status["enabled"])
        self.assertFalse(status["paired"])
        self.assertIsNone(status["pair_code"])
        self.assertEqual(status["addresses"], [])

    def test_pairing_issues_a_single_session_token_and_hides_pair_code(self):
        enabled = remote_access.enable()
        self.assertTrue(enabled["enabled"])
        self.assertEqual(len(enabled["pair_code"]), 6)
        token = remote_access.pair(enabled["pair_code"])
        self.assertTrue(remote_access.authenticate(token))
        self.assertIsNone(remote_access.status()["pair_code"])
        with self.assertRaisesRegex(ValueError, "already paired"):
            remote_access.pair("123456")

    def test_wrong_or_expired_code_cannot_pair(self):
        enabled = remote_access.enable()
        with self.assertRaisesRegex(ValueError, "incorrect or has expired"):
            remote_access.pair("000000" if enabled["pair_code"] != "000000" else "111111")
        expires_at = remote_access._STATE["pair_expires"]
        with patch.object(remote_access.time, "time", return_value=expires_at + 1):
            with self.assertRaisesRegex(ValueError, "incorrect or has expired"):
                remote_access.pair(enabled["pair_code"])

    def test_pairing_lockout_blocks_sixth_attempt_from_same_ip(self):
        with patch.object(remote_access.time, "time", return_value=1000):
            enabled = remote_access.enable()
            wrong = "000000" if enabled["pair_code"] != "000000" else "111111"
            for _ in range(remote_access._PAIR_MAX_ATTEMPTS):
                with self.assertRaisesRegex(ValueError, "incorrect or has expired"):
                    remote_access.pair(wrong, peer_id="192.168.1.45")
            with self.assertRaisesRegex(ValueError, "Too many incorrect pairing attempts"):
                remote_access.pair(enabled["pair_code"], peer_id="192.168.1.45")

    def test_pairing_attempt_limits_are_isolated_by_device_ip(self):
        with patch.object(remote_access.time, "time", return_value=2000):
            enabled = remote_access.enable()
            wrong = "000000" if enabled["pair_code"] != "000000" else "111111"
            for _ in range(remote_access._PAIR_MAX_ATTEMPTS):
                with self.assertRaises(ValueError):
                    remote_access.pair(wrong, peer_id="192.168.1.45")
            token = remote_access.pair(enabled["pair_code"], peer_id="192.168.1.46")
            self.assertTrue(remote_access.authenticate(token))

    def test_disabling_remote_access_revokes_the_existing_phone(self):
        enabled = remote_access.enable()
        token = remote_access.pair(enabled["pair_code"])
        remote_access.disable()
        self.assertFalse(remote_access.authenticate(token))
        self.assertFalse(remote_access.status()["enabled"])

    def test_paired_phone_can_revoke_its_own_session(self):
        enabled = remote_access.enable()
        token = remote_access.pair(enabled["pair_code"])
        renewed = remote_access.unpair(token)
        self.assertFalse(remote_access.authenticate(token))
        self.assertTrue(renewed["enabled"])
        self.assertFalse(renewed["paired"])
        self.assertEqual(len(renewed["pair_code"]), 6)

    def test_invalid_pair_code_is_rejected_before_comparison(self):
        remote_access.enable()
        for code in ("", "123", "1234567", "abcdef", "12 456"):
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, "six-digit"):
                    remote_access.pair(code)


if __name__ == "__main__":
    unittest.main()
