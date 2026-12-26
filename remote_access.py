"""Explicitly enabled, single-device local-network pairing for the mobile companion."""
from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import threading
import time
from pathlib import Path

import psutil
from paths import DATA

STATE_FILE = DATA / "remote_access.json"
_LOCK = threading.RLock()
_PAIR_FAILURES: dict[str, dict] = {}
_PAIR_MAX_ATTEMPTS = 5
_PAIR_WINDOW_SECONDS = 10 * 60
_PAIR_LOCKOUT_SECONDS = 10 * 60


def _peer_key(peer_id: str | None) -> str:
    try:
        return str(ipaddress.ip_address(str(peer_id)))
    except ValueError:
        return "local"


def _check_pair_lockout(peer_key: str, now: float) -> None:
    record = _PAIR_FAILURES.get(peer_key)
    if not record:
        return
    if float(record.get("blocked_until") or 0) > now:
        remaining = max(1, int(float(record["blocked_until"]) - now))
        raise ValueError(f"Too many incorrect pairing attempts. Try again in {remaining} seconds.")
    if float(record.get("blocked_until") or 0) or now - float(record.get("window_started") or 0) > _PAIR_WINDOW_SECONDS:
        _PAIR_FAILURES.pop(peer_key, None)


def _record_pair_failure(peer_key: str, now: float) -> None:
    record = _PAIR_FAILURES.get(peer_key)
    if not record or now - float(record.get("window_started") or 0) > _PAIR_WINDOW_SECONDS:
        record = {"count": 0, "window_started": now, "blocked_until": 0}
    record["count"] = int(record.get("count", 0)) + 1
    if record["count"] >= _PAIR_MAX_ATTEMPTS:
        record["blocked_until"] = now + _PAIR_LOCKOUT_SECONDS
    _PAIR_FAILURES[peer_key] = record
    while len(_PAIR_FAILURES) > 256:
        _PAIR_FAILURES.pop(next(iter(_PAIR_FAILURES)))


def _default() -> dict:
    return {"enabled": False, "pair_code": None, "pair_expires": 0,
            "session_hash": None, "paired_at": None}


def _load() -> dict:
    try:
        saved = json.loads(STATE_FILE.read_text("utf-8"))
        if isinstance(saved, dict):
            return {**_default(), **saved}
    except (OSError, ValueError, TypeError):
        pass
    return _default()


_STATE = _load()


def _save() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    temp = STATE_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(_STATE, indent=2), "utf-8")
    try:
        os.chmod(temp, 0o600)
    except OSError:
        pass
    temp.replace(STATE_FILE)
    try:
        os.chmod(STATE_FILE, 0o600)
    except OSError:
        pass


def local_ipv4_addresses() -> list[str]:
    addresses = set()
    try:
        for rows in psutil.net_if_addrs().values():
            for row in rows:
                if row.family != 2:  # socket.AF_INET, kept numeric to avoid platform-specific enums
                    continue
                try:
                    ip = ipaddress.ip_address(row.address)
                    if ip.version == 4 and ip.is_private and not ip.is_loopback and not ip.is_link_local:
                        addresses.add(str(ip))
                except ValueError:
                    continue
    except Exception:
        return []
    return sorted(addresses)


def enable() -> dict:
    with _LOCK:
        _PAIR_FAILURES.clear()
        _STATE.update({
            "enabled": True,
            "pair_code": f"{secrets.randbelow(1_000_000):06d}",
            "pair_expires": time.time() + 15 * 60,
            "session_hash": None,
            "paired_at": None,
        })
        _save()
        return status()


def disable() -> dict:
    with _LOCK:
        _PAIR_FAILURES.clear()
        _STATE.update(_default())
        _save()
        return status()


def status() -> dict:
    with _LOCK:
        enabled = bool(_STATE.get("enabled"))
        expires = float(_STATE.get("pair_expires") or 0)
        code = _STATE.get("pair_code") if enabled and expires > time.time() else None
        return {
            "enabled": enabled,
            "paired": bool(_STATE.get("session_hash")),
            "pair_code": code,
            "pair_expires_in": max(0, int(expires - time.time())) if code else 0,
            "addresses": local_ipv4_addresses() if enabled else [],
            "port": int(os.getenv("REMOTE_PORT", "8766")),
            "scope": "This laptop on the same private Wi-Fi network only",
        }


def pair(code: str, peer_id: str | None = None) -> str:
    with _LOCK:
        if not _STATE.get("enabled"):
            raise ValueError("Laptop access is switched off. Enable it in Workbench first.")
        if _STATE.get("session_hash"):
            raise ValueError("A phone is already paired. Disable and re-enable laptop access to pair a new phone.")
        now = time.time()
        peer_key = _peer_key(peer_id)
        _check_pair_lockout(peer_key, now)
        if not isinstance(code, str) or len(code) != 6 or not code.isdigit():
            _record_pair_failure(peer_key, now)
            raise ValueError("Enter the six-digit code shown on the laptop.")
        expires = float(_STATE.get("pair_expires") or 0)
        expected = str(_STATE.get("pair_code") or "")
        if expires <= now or not expected or not hmac.compare_digest(code, expected):
            _record_pair_failure(peer_key, now)
            raise ValueError("Pairing code is incorrect or has expired. Generate a new code on the laptop.")
        _PAIR_FAILURES.pop(peer_key, None)
        token = secrets.token_urlsafe(32)
        _STATE["session_hash"] = hashlib.sha256(token.encode("utf-8")).hexdigest()
        _STATE["pair_code"] = None
        _STATE["pair_expires"] = 0
        _STATE["paired_at"] = int(now)
        _save()
        return token

def authenticate(token: str | None) -> bool:
    if not isinstance(token, str) or not token:
        return False
    with _LOCK:
        if not _STATE.get("enabled") or not _STATE.get("session_hash"):
            return False
        supplied = hashlib.sha256(token.encode("utf-8")).hexdigest()
        return hmac.compare_digest(supplied, str(_STATE["session_hash"]))


def unpair(token: str | None) -> dict:
    """Revoke the current phone session and issue a fresh short-lived pairing code."""
    with _LOCK:
        if not authenticate(token):
            raise ValueError("This phone is not paired.")
        _STATE["session_hash"] = None
        _STATE["paired_at"] = None
        _STATE["pair_code"] = f"{secrets.randbelow(1_000_000):06d}"
        _STATE["pair_expires"] = time.time() + 15 * 60
        _save()
        return status()
