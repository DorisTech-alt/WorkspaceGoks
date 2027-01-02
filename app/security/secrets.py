"""Cross-platform secret storage for Goks API keys and credentials.

Windows: uses the Windows Data Protection API (DPAPI) via ``online_models`` for
backward compatibility with existing ``dpapi:v1:`` prefixed values.
macOS: uses the keychain through the ``keyring`` library.
Linux: uses the Secret Service API / KWallet through ``keyring``, with a
Fernet-encrypted file fallback bound to the machine ID when ``keyring`` is
unavailable.
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet

from paths import DATA

_DPAPI_PREFIX = "dpapi:v1:"
_FERNET_PREFIX = "fernet:v1:"
_MACHINE_ID_FILES = (
    "/etc/machine-id",
    "/var/lib/dbus/machine-id",
)


def _is_windows() -> bool:
    return os.name == "nt"


def _read_machine_id() -> str:
    """Read a stable machine identifier for Fernet key derivation on Linux."""
    for path in _MACHINE_ID_FILES:
        try:
            return Path(path).read_text(encoding="utf-8").strip()[:64]
        except OSError:
            continue
    # Fallback: use the user's home directory path as a machine-bound secret.
    return str(Path.home())[:64]


def _fernet_key_from_machine() -> bytes:
    """Derive a Fernet key from the machine ID (Linux fallback only)."""
    machine_id = _read_machine_id()
    digest = base64.urlsafe_b64encode(
        __import__("hashlib").sha256(machine_id.encode("utf-8")).digest()
    )
    return digest


def _fernet_path() -> Path:
    return DATA / "secrets" / "fernet.key"


def _load_or_create_fernet() -> Fernet:
    """Load or create a machine-bound Fernet key for Linux secret storage."""
    key_path = _fernet_path()
    key_path.parent.mkdir(parents=True, exist_ok=True)
    if key_path.exists():
        key = key_path.read_text("utf-8").strip()
    else:
        key = _fernet_key_from_machine().decode("ascii")
        key_path.write_text(key, "utf-8")
        try:
            os.chmod(key_path, 0o600)
        except OSError:
            pass
    return Fernet(key.encode("ascii"))


def _try_keyring() -> Optional[object]:
    """Import and return the keyring module if available."""
    try:
        import keyring  # type: ignore

        return keyring
    except ImportError:
        return None


_SERVICE_NAME = "Goks"


def encrypt(value: str) -> str:
    """Encrypt a secret string for at-rest storage.

    Returns a prefixed token indicating the backend used:
    - ``dpapi:v1:`` on Windows (existing format, forward-compatible)
    - ``fernet:v1:`` on Linux/macOS when keyring is unavailable
    - ``keyring:v1:`` is not stored as a prefix; keyring handles storage itself
      and this function returns the raw value with a ``keyring:v1:`` prefix so
      callers know to read it back through keyring.
    """
    if not value:
        return value

    if _is_windows():
        # Delegate to the existing DPAPI implementation for backward compat.
        import online_models  # imported lazily to avoid hard dependency at module load

        return online_models._protect_api_key(value)

    keyring_mod = _try_keyring()
    if keyring_mod is not None:
        try:
            keyring_mod.set_password(_SERVICE_NAME, "api_key", value)
            return f"keyring:v1:"
        except Exception:
            # Fall through to Fernet if keyring fails.
            pass

    fernet = _load_or_create_fernet()
    token = fernet.encrypt(value.encode("utf-8")).decode("ascii")
    return f"{_FERNET_PREFIX}{token}"


def decrypt(stored: str) -> str:
    """Decrypt a previously stored secret string.

    Accepts ``dpapi:v1:``, ``fernet:v1:``, ``keyring:v1:``, or plaintext values
    (plaintext is returned as-is for backward compatibility with legacy installs
    that stored keys unencrypted).
    """
    if not stored:
        return stored

    if stored.startswith(_DPAPI_PREFIX):
        if _is_windows():
            import online_models

            return online_models._unprotect_api_key(stored)
        raise RuntimeError("DPAPI-protected key cannot be decrypted on non-Windows.")

    if stored.startswith(_FERNET_PREFIX):
        token = stored[len(_FERNET_PREFIX) :]
        fernet = _load_or_create_fernet()
        return fernet.decrypt(token.encode("ascii")).decode("utf-8")

    if stored.startswith("keyring:v1:"):
        keyring_mod = _try_keyring()
        if keyring_mod is None:
            raise RuntimeError("keyring is not available to read the stored secret.")
        try:
            value = keyring_mod.get_password(_SERVICE_NAME, "api_key")
            return value or ""
        except Exception as exc:
            raise RuntimeError(f"Failed to read secret from keyring: {exc}") from exc

    # Plaintext legacy value: return as-is.
    return stored


def is_encrypted(stored: str) -> bool:
    """Return True if the stored value uses an encrypted prefix."""
    return bool(stored) and (
        stored.startswith(_DPAPI_PREFIX)
        or stored.startswith(_FERNET_PREFIX)
        or stored.startswith("keyring:v1:")
    )
