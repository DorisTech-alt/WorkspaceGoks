"""Self-signed, locally pinned TLS identity for the Android companion listener."""
from __future__ import annotations

import base64
import hashlib
import ipaddress
import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psutil
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
from paths import DATA

CERT_FILE = DATA / "remote-companion-cert.pem"
KEY_FILE = DATA / "remote-companion.key"
_CERT_LOCK = __import__("threading").RLock()
_KEY_PREFIX = b"WGDPAPI1:"


def _write_atomic(path: Path, content: bytes, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    temp = Path(temp_name)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        try:
            os.chmod(temp, mode)
        except OSError:
            pass
        temp.replace(path)
        try:
            os.chmod(path, mode)
        except OSError:
            pass
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass


def _protect_key(pem: bytes) -> bytes:
    if os.name != "nt":
        return pem
    from online_models import _dpapi_transform
    return _KEY_PREFIX + base64.b64encode(_dpapi_transform(pem, True))


def _unprotect_key(stored: bytes) -> bytes:
    if stored.startswith(_KEY_PREFIX):
        if os.name != "nt":
            raise RuntimeError("The companion TLS private key is protected for its original Windows user account.")
        from online_models import _dpapi_transform
        encrypted = base64.b64decode(stored[len(_KEY_PREFIX):], validate=True)
        return _dpapi_transform(encrypted, False)
    return stored


def _private_ipv4_addresses() -> list[str]:
    values = set()
    try:
        for rows in psutil.net_if_addrs().values():
            for row in rows:
                try:
                    ip = ipaddress.ip_address(row.address)
                except ValueError:
                    continue
                if ip.version == 4 and ip.is_private and not ip.is_loopback and not ip.is_link_local:
                    values.add(str(ip))
    except Exception:
        pass
    return sorted(values)


def _generate_identity() -> tuple[bytes, bytes]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "NG"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Adegoke Technologies Limited"),
        x509.NameAttribute(NameOID.COMMON_NAME, "WorkspaceGoks Local Companion"),
    ])
    now = datetime.now(timezone.utc)
    sans = [
        x509.DNSName("localhost"),
        x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
    ]
    for address in _private_ipv4_addresses():
        sans.append(x509.IPAddress(ipaddress.ip_address(address)))
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=3650))
        .add_extension(x509.SubjectAlternativeName(sans), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(private_key, hashes.SHA256())
    )
    cert_pem = certificate.public_bytes(serialization.Encoding.PEM)
    key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    return cert_pem, key_pem


def ensure_certificate() -> tuple[str, str]:
    """Create or validate a persistent certificate and protected private-key file."""
    with _CERT_LOCK:
        if CERT_FILE.exists() and KEY_FILE.exists():
            try:
                certificate = x509.load_pem_x509_certificate(CERT_FILE.read_bytes())
                private_key = serialization.load_pem_private_key(_unprotect_key(KEY_FILE.read_bytes()), password=None)
                cert_public = certificate.public_key().public_bytes(
                    serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
                )
                key_public = private_key.public_key().public_bytes(
                    serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
                )
                expiry = certificate.not_valid_after_utc
                if cert_public == key_public and expiry > datetime.now(timezone.utc) + timedelta(days=7):
                    return str(CERT_FILE), str(KEY_FILE)
            except Exception:
                # A damaged or inaccessible local identity is replaced; the phone
                # will require a new fingerprint comparison and pairing.
                pass
        cert_pem, key_pem = _generate_identity()
        _write_atomic(CERT_FILE, cert_pem, 0o644)
        _write_atomic(KEY_FILE, _protect_key(key_pem), 0o600)
        return str(CERT_FILE), str(KEY_FILE)


def fingerprint() -> str:
    certificate_path, _ = ensure_certificate()
    certificate = x509.load_pem_x509_certificate(Path(certificate_path).read_bytes())
    digest = hashlib.sha256(certificate.public_bytes(serialization.Encoding.DER)).digest()
    return ":".join(f"{byte:02X}" for byte in digest)


def create_runtime_key_file() -> str:
    """Write the private key briefly so Uvicorn can load its TLS context."""
    _, key_path = ensure_certificate()
    key_pem = _unprotect_key(Path(key_path).read_bytes())
    runtime = DATA / "remote-companion-runtime.key"
    _write_atomic(runtime, key_pem, 0o600)
    return str(runtime)
