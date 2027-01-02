"""Tests for app.security.secrets - cross-platform secret encryption."""
import unittest
from app.security.secrets import encrypt, decrypt, is_encrypted


class SecretsTests(unittest.TestCase):
    def test_round_trip_encrypted(self):
        value = "sk-test1234567890abcdef"
        enc = encrypt(value)
        self.assertTrue(is_encrypted(enc))
        self.assertNotEqual(enc, value)
        self.assertEqual(decrypt(enc), value)

    def test_plaintext_passthrough(self):
        self.assertEqual(decrypt("plaintext"), "plaintext")
        self.assertFalse(is_encrypted("plaintext"))

    def test_empty_value(self):
        self.assertEqual(encrypt(""), "")
        self.assertEqual(decrypt(""), "")
        self.assertFalse(is_encrypted(""))

    def test_different_values_different_tokens(self):
        enc1 = encrypt("value-a")
        enc2 = encrypt("value-b")
        self.assertNotEqual(enc1, enc2)


if __name__ == "__main__":
    unittest.main()
