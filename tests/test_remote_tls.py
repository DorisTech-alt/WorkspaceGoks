import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography import x509
from cryptography.hazmat.primitives import serialization

import remote_tls


class RemoteTlsIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cert_patch = patch.object(remote_tls, "CERT_FILE", self.root / "companion-cert.pem")
        self.key_patch = patch.object(remote_tls, "KEY_FILE", self.root / "companion.key")
        self.cert_patch.start()
        self.key_patch.start()

    def tearDown(self):
        self.cert_patch.stop()
        self.key_patch.stop()
        self.temp.cleanup()

    def test_generates_matching_certificate_and_private_key(self):
        cert_path, key_path = remote_tls.ensure_certificate()
        certificate = x509.load_pem_x509_certificate(Path(cert_path).read_bytes())
        private_key = serialization.load_pem_private_key(
            remote_tls._unprotect_key(Path(key_path).read_bytes()), password=None
        )
        cert_public = certificate.public_key().public_bytes(
            serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        key_public = private_key.public_key().public_bytes(
            serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        self.assertEqual(cert_public, key_public)
        self.assertIn("WorkspaceGoks Local Companion", certificate.subject.rfc4514_string())
        sans = certificate.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        self.assertIn("localhost", sans.get_values_for_type(x509.DNSName))
        self.assertIn("127.0.0.1", [str(value) for value in sans.get_values_for_type(x509.IPAddress)])

    def test_identity_is_stable_and_fingerprint_is_sha256(self):
        cert_path, key_path = remote_tls.ensure_certificate()
        original_cert = Path(cert_path).read_bytes()
        original_key = Path(key_path).read_bytes()
        fingerprint = remote_tls.fingerprint()
        self.assertEqual(len(fingerprint.split(":")), 32)
        self.assertTrue(all(len(part) == 2 for part in fingerprint.split(":")))
        remote_tls.ensure_certificate()
        self.assertEqual(Path(cert_path).read_bytes(), original_cert)
        self.assertEqual(Path(key_path).read_bytes(), original_key)

    def test_runtime_key_file_contains_matching_private_key_and_is_private(self):
        cert_path, _ = remote_tls.ensure_certificate()
        runtime_path = Path(remote_tls.create_runtime_key_file())
        try:
            private_key = serialization.load_pem_private_key(runtime_path.read_bytes(), password=None)
            certificate = x509.load_pem_x509_certificate(Path(cert_path).read_bytes())
            cert_public = certificate.public_key().public_bytes(
                serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
            )
            key_public = private_key.public_key().public_bytes(
                serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
            )
            self.assertEqual(cert_public, key_public)
            if os.name != "nt":
                self.assertEqual(runtime_path.stat().st_mode & 0o077, 0)
        finally:
            runtime_path.unlink(missing_ok=True)

    def test_mismatched_certificate_and_key_are_replaced(self):
        remote_tls.ensure_certificate()
        first_fingerprint = remote_tls.fingerprint()
        # Corrupt only the key; ensure_certificate must generate a new pair.
        remote_tls.KEY_FILE.write_bytes(b"not a private key")
        remote_tls.ensure_certificate()
        self.assertNotEqual(remote_tls.fingerprint(), first_fingerprint)
        certificate = x509.load_pem_x509_certificate(remote_tls.CERT_FILE.read_bytes())
        private_key = serialization.load_pem_private_key(
            remote_tls._unprotect_key(remote_tls.KEY_FILE.read_bytes()), password=None
        )
        self.assertEqual(
            certificate.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo),
            private_key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo),
        )


if __name__ == "__main__":
    unittest.main()
