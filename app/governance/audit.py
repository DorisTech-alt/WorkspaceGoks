"""Cryptographically signed audit log for Goks.

Each audit entry is appended to ``DATA/governance/audit.jsonl`` with a SHA-256
hash chain: ``prev_hash`` links to the previous entry, making tampering
detectable. A verification endpoint can recompute the chain and report any
breaks.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from paths import DATA

AUDIT_FILE = DATA / "governance" / "audit.jsonl"

PERMISSIONS = {
    1: {"name": "Read-only inspection"},
    2: {"name": "Safe development commands"},
    3: {"name": "Approved file edits"},
    4: {"name": "Package installation and network access"},
    5: {"name": "Deployment, system changes and destructive actions"},
}


def _last_hash() -> str:
    """Return the SHA-256 hash of the last line in the audit file, or empty."""
    try:
        with open(AUDIT_FILE, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            if size == 0:
                return ""
            # Read last 4KB to find the final line
            f.seek(max(0, size - 4096))
            data = f.read()
        lines = data.decode("utf-8", errors="replace").splitlines()
        if not lines:
            return ""
        last = lines[-1].strip()
        if not last:
            return ""
        try:
            entry = json.loads(last)
            return entry.get("hash", "")
        except (ValueError, KeyError):
            return ""
    except OSError:
        return ""


def _compute_hash(entry: Dict[str, Any]) -> str:
    """Compute SHA-256 hash of an audit entry (excluding its own hash field)."""
    entry_copy = {k: v for k, v in entry.items() if k != "hash"}
    payload = json.dumps(entry_copy, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def audit(action: str, level: int = 1, result: str = "recorded", details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Append a signed audit entry to the audit log.

    Returns the entry dict. Each entry includes:
    - time, action, permission_level, permission, result, details
    - prev_hash: hash of the previous entry
    - hash: SHA-256 of this entry (excluding the hash field itself)
    """
    from paths import DATA as _DATA
    _DATA_governance = _DATA / "governance"
    _DATA_governance.mkdir(parents=True, exist_ok=True)

    prev_hash = _last_hash()
    entry = {
        "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "action": action,
        "permission_level": level,
        "permission": PERMISSIONS.get(level, {}).get("name", "Unknown"),
        "result": result,
        "details": details or {},
        "prev_hash": prev_hash,
    }
    entry["hash"] = _compute_hash(entry)

    line = json.dumps(entry, ensure_ascii=False) + "\n"
    with open(AUDIT_FILE, "a", encoding="utf-8") as f:
        f.write(line)
    return entry


def verify_chain(limit: Optional[int] = None) -> dict:
    """Verify the integrity of the audit hash chain.

    Returns a dict with ``valid`` (bool), ``entries_checked`` (int),
    and ``breaks`` (list of line numbers where the chain breaks).
    """
    try:
        lines = AUDIT_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {"valid": True, "entries_checked": 0, "breaks": []}

    if not lines:
        return {"valid": True, "entries_checked": 0, "breaks": []}

    if limit:
        lines = lines[-limit:]

    breaks = []
    prev_hash = ""
    checked = 0

    for i, line in enumerate(lines, 1):
        try:
            entry = json.loads(line)
        except (ValueError, json.JSONDecodeError):
            breaks.append(i)
            continue

        expected_prev = prev_hash
        actual_prev = entry.get("prev_hash", "")
        if actual_prev != expected_prev:
            breaks.append(i)

        # Recompute this entry's hash
        entry_copy = {k: v for k, v in entry.items() if k != "hash"}
        payload = json.dumps(entry_copy, sort_keys=True, ensure_ascii=False).encode("utf-8")
        expected_hash = hashlib.sha256(payload).hexdigest()
        actual_hash = entry.get("hash", "")
        if actual_hash != expected_hash:
            breaks.append(i)

        prev_hash = actual_hash
        checked += 1

    return {
        "valid": len(breaks) == 0,
        "entries_checked": checked,
        "breaks": breaks,
    }
