"""Registered-folder change monitoring with bounded snapshots and recovery.

Uses watchdog filesystem notifications when installed, plus periodic reconciliation
scans to recover missed notifications. Only explicitly registered folders are read.
Credential-like paths/content, symlinks and files above configured limits are excluded.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import threading
import time
import uuid
from pathlib import Path, PurePosixPath
from typing import Any, Callable

import governance
from paths import BUNDLE, DATA, WORKSPACE_DEFAULT

ROOT = DATA / "change_protection"
ROOTS = ROOT / "roots.json"
BLOBS = ROOT / "blobs"
EVENTS = ROOT / "events"
for _path in (ROOT, BLOBS, EVENTS):
    _path.mkdir(parents=True, exist_ok=True)

LOCK = threading.RLock()
MONITOR_LOCK = threading.RLock()
SKIP = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "__pycache__",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".dart_tool", "build", "dist",
    "coverage", ".next", ".nuxt", "target", "vendor", ".idea", ".vscode",
    ".ssh", ".aws", ".gnupg", ".kube", ".docker", ".azure",
}
SECRET = {
    ".env", ".env.local", ".env.production", ".netrc", ".pgpass", ".git-credentials",
    "credentials.json", "secrets.json", "id_rsa", "id_ed25519", ".npmrc", ".pypirc",
    "login data", "cookies", "web data", "local state", "key4.db", "logins.json",
}
SECRET_BYTES = re.compile(
    rb"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|"
    rb"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    rb"sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
    rb"(?i:api[_-]?key|password|secret|token)\s*[:=]\s*[\"'][^\"']{8,})"
)
MAX_FILE = 25 * 1024 * 1024
MAX_FILES = 10000
MAX_BLOB_STORE = 512 * 1024 * 1024
RECONCILE_SECONDS = 15.0

_STOP = threading.Event()
_OBSERVERS: dict[str, Any] = {}
_MONITOR_STARTED = False
_CHANGE_CALLBACK: Callable[[dict], None] | None = None
_ACTIVE_PROCESSES: dict[str, dict] = {}
_BLOB_USAGE = 0
_BLOB_USAGE_PATH: str | None = None


def _load_roots() -> dict:
    try:
        data = json.loads(ROOTS.read_text("utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_roots(rows: dict) -> None:
    ROOTS.parent.mkdir(parents=True, exist_ok=True)
    tmp = ROOTS.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, indent=2), "utf-8")
    tmp.replace(ROOTS)


def _blob_usage() -> int:
    global _BLOB_USAGE, _BLOB_USAGE_PATH
    current = str(BLOBS.resolve())
    if _BLOB_USAGE_PATH != current:
        _BLOB_USAGE = sum(p.stat().st_size for p in BLOBS.iterdir() if p.is_file() and not p.name.endswith(".tmp"))
        _BLOB_USAGE_PATH = current
    return _BLOB_USAGE


def _blob(data: bytes) -> str | None:
    global _BLOB_USAGE
    digest = hashlib.sha256(data).hexdigest()
    dest = BLOBS / digest
    if dest.exists():
        return digest
    if _blob_usage() + len(data) > MAX_BLOB_STORE:
        return None
    BLOBS.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    try:
        tmp.write_bytes(data)
        tmp.replace(dest)
    except OSError:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        return None
    _BLOB_USAGE += len(data)
    return digest


def _excluded_rel(rel: str) -> bool:
    parts = [x.lower() for x in PurePosixPath(rel).parts]
    return (not parts or any(x in SKIP or x in SECRET or x.startswith(".env") or
            x.endswith((".pem", ".key", ".p12", ".pfx", ".jks", ".keystore")) for x in parts))


def _read_snapshot(root: Path, rel: str) -> tuple[dict | None, str | None]:
    if _excluded_rel(rel):
        return None, "protected_path"
    target = root / Path(*PurePosixPath(rel).parts)
    try:
        if target.is_symlink() or not target.is_file():
            return None, "not_regular_file"
        stat = target.stat()
        if stat.st_size > MAX_FILE:
            return None, "file_too_large"
        data = target.read_bytes()
        if SECRET_BYTES.search(data):
            return None, "credential_pattern"
        digest = hashlib.sha256(data).hexdigest()
        blob = _blob(data)
        return {"hash": digest, "blob": blob, "size": len(data), "mtime_ns": stat.st_mtime_ns}, (None if blob else "snapshot_capacity")
    except OSError:
        return None, "unavailable"


def _scan(root: Path, previous: dict[str, dict[str, Any]] | None = None) -> tuple[dict[str, dict[str, Any]], dict]:
    found: dict[str, dict[str, Any]] = {}
    stats = {"files_seen": 0, "tracked_files": 0, "excluded_protected": 0,
             "excluded_oversize": 0, "snapshot_capacity": 0, "unavailable": 0,
             "file_limit_reached": False}
    candidates: list[tuple[str, Path]] = []
    count = 0
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d.lower() not in SKIP and not (Path(base) / d).is_symlink()]
        for name in files:
            f = Path(base) / name
            try:
                rel = f.relative_to(root).as_posix()
                stats["files_seen"] += 1
                candidates.append((rel, f))
            except (OSError, ValueError):
                continue

    # Prefer paths that were not in the previous baseline. This keeps the
    # bounded scan useful for newly created files instead of allowing a large
    # set of unchanged files to consume the entire tracking budget.
    prior_paths = previous or {}
    candidates.sort(key=lambda item: (item[0] in prior_paths, item[0]))
    for rel, f in candidates:
        try:
                if _excluded_rel(rel) or f.is_symlink():
                    stats["excluded_protected"] += 1
                    continue
                stat = f.stat()
                if stat.st_size > MAX_FILE:
                    stats["excluded_oversize"] += 1
                    continue
                prior = (previous or {}).get(rel)
                if prior and prior.get("size") == stat.st_size and prior.get("mtime_ns") == stat.st_mtime_ns:
                    found[rel] = prior
                    count += 1
                else:
                    snapshot, reason = _read_snapshot(root, rel)
                    if reason == "credential_pattern" or reason == "protected_path":
                        stats["excluded_protected"] += 1
                        continue
                    if reason == "file_too_large":
                        stats["excluded_oversize"] += 1
                        continue
                    if reason == "unavailable":
                        stats["unavailable"] += 1
                        continue
                    if snapshot:
                        found[rel] = snapshot
                        count += 1
                        if reason == "snapshot_capacity":
                            stats["snapshot_capacity"] += 1
                stats["tracked_files"] = count
                if count >= MAX_FILES:
                    stats["file_limit_reached"] = True
                    return found, stats
        except (OSError, ValueError):
            continue
    stats["tracked_files"] = count
    return found, stats


def _active_processes() -> list[dict]:
    return [{"name": x.get("name", "process"), "pid": x.get("pid")}
            for x in _ACTIVE_PROCESSES.values()]


def set_process_context(name: str, pid: int, active: bool = True) -> None:
    key = str(name)
    with LOCK:
        if active:
            _ACTIVE_PROCESSES[key] = {"name": key[:100], "pid": int(pid)}
        else:
            _ACTIVE_PROCESSES.pop(key, None)


def set_change_callback(callback: Callable[[dict], None] | None) -> None:
    global _CHANGE_CALLBACK
    _CHANGE_CALLBACK = callback


def _notify_change(row: dict) -> None:
    callback = _CHANGE_CALLBACK
    if callback:
        try:
            callback(dict(row))
        except Exception as exc:
            governance.audit("live change callback failed", 2, "failed", {"change_id": row.get("id"), "reason": str(exc)[:180]})


def _event(root_id: str, root: Path, rel: str, kind: str, before: dict | None,
           after: dict | None, source: str = "filesystem_monitor", reason: str | None = None) -> dict:
    eid = "change-" + time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
    row = {
        "id": eid, "root_id": root_id, "root": str(root), "path": rel, "kind": kind,
        "detected_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "before_hash": (before or {}).get("hash"), "before_blob": (before or {}).get("blob"),
        "after_hash": (after or {}).get("hash"), "after_blob": (after or {}).get("blob"),
        "restore_available": bool((before or {}).get("blob")) or (before is None and kind == "created"),
        "snapshot_warning": reason if reason in {"snapshot_capacity", "file_too_large", "credential_pattern", "unavailable", "not_regular_file"} else None,
        "source": source, "active_processes": _active_processes(),
        "attribution": "active_processes_are_context_not_proof_of_causation",
        "restored": False,
    }
    EVENTS.mkdir(parents=True, exist_ok=True)
    (EVENTS / f"{eid}.json").write_text(json.dumps(row, indent=2), "utf-8")
    governance.audit("registered folder change detected", 2, "warning", {
        "change_id": eid, "root": str(root), "path": rel, "kind": kind,
        "source": source, "active_processes": row["active_processes"],
        "restore_available": row["restore_available"],
    })
    _notify_change(row)
    return row


def _record_single_path(root_id: str, root: Path, rel: str, source: str = "watchdog_event") -> dict | None:
    if not rel or _excluded_rel(rel):
        return None
    with LOCK:
        rows = _load_roots()
        row = rows.get(root_id)
        if not row:
            return None
        before = row.get("baseline", {}).get(rel)
        after, reason = _read_snapshot(root, rel)
        target = root / Path(*PurePosixPath(rel).parts)
        if reason in {"file_too_large", "credential_pattern", "unavailable", "not_regular_file"} and target.exists():
            # It still exists, but cannot currently be snapshotted safely. Never
            # mislabel it as deleted or offer a destructive restore.
            event = _event(root_id, root, rel, "tracking_suspended", before, None, source, reason)
            event["restore_available"] = False
            (EVENTS / f"{event['id']}.json").write_text(json.dumps(event, indent=2), "utf-8")
            row.setdefault("baseline", {}).pop(rel, None)
        elif after is None:
            # Only a confirmed missing path is a deletion. An unavailable read
            # is not sufficient evidence that the file disappeared.
            if before is None:
                return None
            if target.exists():
                return None
            kind = "deleted"
            event = _event(root_id, root, rel, kind, before, None, source, reason)
            row.setdefault("baseline", {}).pop(rel, None)
        elif (before or {}).get("hash") == after.get("hash"):
            return None
        else:
            kind = "created" if before is None else "modified"
            event = _event(root_id, root, rel, kind, before, after, source, reason)
            row.setdefault("baseline", {})[rel] = after
        baseline = row.setdefault("baseline", {})
        row["last_scan"] = time.time()
        row["coverage"] = {**(row.get("coverage") or {}), "last_event": event["id"], "watcher": "watchdog"}
        rows[root_id] = row
        _save_roots(rows)
        return event


def _record_deleted_path(root_id: str, root: Path, rel: str, source: str = "watchdog_event") -> dict | None:
    if not rel or _excluded_rel(rel):
        return None
    with LOCK:
        rows = _load_roots()
        row = rows.get(root_id)
        if not row:
            return None
        before = row.get("baseline", {}).get(rel)
        if before is None:
            # Preserve the fact that an untracked/very short-lived path was observed,
            # but do not claim it can be restored.
            return _event(root_id, root, rel, "observed_transient_delete", None, None, source, "no_retained_baseline")
        event = _event(root_id, root, rel, "deleted", before, None, source)
        row.setdefault("baseline", {}).pop(rel, None)
        row["last_scan"] = time.time()
        row["coverage"] = {**(row.get("coverage") or {}), "last_event": event["id"], "watcher": "watchdog"}
        rows[root_id] = row
        _save_roots(rows)
        return event


def _is_within(path: Path, parent: Path) -> bool:
    return path == parent or parent in path.parents


def _safe_root(path: str | Path) -> Path:
    candidate = Path(path).expanduser()
    if candidate.is_symlink():
        raise ValueError("Choose an existing, non-symlink folder to monitor.")
    root = candidate.resolve()
    if not root.is_dir():
        raise ValueError("Choose an existing, non-symlink folder to monitor.")

    data_root = DATA.resolve()
    bundle_root = BUNDLE.resolve()
    workspace_root = Path(os.getenv("WORKSPACE", str(WORKSPACE_DEFAULT))).expanduser().resolve()
    # The explicitly designated workspace (and its children) is the only
    # permitted subtree inside the source/data bundle. This prevents a user
    # from accidentally registering Goks' own settings, libraries or backups.
    inside_workspace = _is_within(root, workspace_root)
    inside_data = _is_within(root, data_root)
    inside_bundle = _is_within(root, bundle_root)
    contains_bundle = _is_within(bundle_root, root)
    contains_data = _is_within(data_root, root)
    contains_workspace = _is_within(workspace_root, root)
    if (root == Path(root.anchor) or contains_data or contains_bundle or
            (contains_workspace and root != workspace_root) or
            (inside_data and not inside_workspace) or
            (inside_bundle and not inside_workspace) or
            _is_within(root, ROOT.resolve())):
        raise ValueError("This folder contains or is reserved for Goks system data. Choose the Workbench workspace or a separate project folder.")
    return root


def register_root(path: str | Path, label: str = "") -> dict:
    root = _safe_root(path)
    with LOCK:
        rows = _load_roots()
        for existing in rows.values():
            existing_path = Path(existing["path"]).resolve()
            if existing_path == root:
                changed = False
                if label and existing.get("label") != label:
                    existing["label"] = label
                    changed = True
                if not existing.get("enabled", True):
                    baseline, stats = _scan(root)
                    existing["baseline"] = baseline
                    existing["coverage"] = stats
                    existing["enabled"] = True
                    existing["last_scan"] = time.time()
                    changed = True
                if changed:
                    rows[existing["id"]] = existing
                    _save_roots(rows)
                result = {k: v for k, v in existing.items() if k != "baseline"} | {"baseline_files": len(existing.get("baseline", {}))}
                _sync_observers()
                return result
            if existing_path in root.parents or root in existing_path.parents:
                raise ValueError("This folder overlaps another registered folder. Monitor the parent or child folder, not both.")
        baseline, stats = _scan(root)
        rid = "watch-" + uuid.uuid4().hex[:10]
        row = {"id": rid, "path": str(root), "label": (label or root.name)[:100],
               "created_at": time.time(), "baseline": baseline, "last_scan": time.time(),
               "enabled": True, "coverage": stats}
        rows[rid] = row
        _save_roots(rows)
        governance.audit("folder monitoring enabled", 2, "success", {
            "root_id": rid, "path": str(root), "baseline_files": len(baseline), "coverage": stats,
        })
    _sync_observers()
    return {k: v for k, v in row.items() if k != "baseline"} | {"baseline_files": len(baseline)}


def list_roots() -> list[dict]:
    with LOCK:
        return [{k: v for k, v in x.items() if k != "baseline"} |
                {"baseline_files": len(x.get("baseline", {}))} for x in _load_roots().values()]


def remove_root(root_id: str) -> bool:
    with LOCK:
        rows = _load_roots()
        row = rows.get(root_id)
        if not row:
            return False
        row["enabled"] = False
        row["disabled_at"] = time.time()
        rows[root_id] = row
        _save_roots(rows)
    _stop_observer(root_id)
    governance.audit("folder monitoring paused", 2, "success", {"root_id": root_id, "path": row["path"]})
    return True


def scan_root(root_id: str) -> list[dict]:
    with LOCK:
        rows = _load_roots()
        row = rows.get(root_id)
        if not row:
            raise ValueError("Monitored folder was not found.")
        if not row.get("enabled", True):
            raise ValueError("Monitoring is paused for this folder. Resume it before scanning.")
        root = Path(row["path"]).resolve()
        if not root.is_dir():
            raise ValueError("Monitored folder is no longer available.")
        before = row.get("baseline", {})
        after, stats = _scan(root, before)
        changes = []
        for rel in sorted(set(before) | set(after)):
            old, new = before.get(rel), after.get(rel)
            if (old or {}).get("hash") == (new or {}).get("hash"):
                continue
            target = root / Path(*PurePosixPath(rel).parts)
            reason = "snapshot_capacity" if new and not new.get("blob") else None
            if new is None and target.exists():
                if stats.get("file_limit_reached"):
                    # A truncated directory walk can omit still-existing files.
                    # Preserve their last baseline rather than inventing deletes.
                    after[rel] = old
                    continue
                _unused, exclusion = _read_snapshot(root, rel)
                if exclusion in {"file_too_large", "credential_pattern", "unavailable", "not_regular_file"}:
                    if exclusion in {"file_too_large", "credential_pattern"}:
                        kind = "tracking_suspended"
                        event = _event(root_id, root, rel, kind, old, None, "reconciliation_scan", exclusion)
                        event["restore_available"] = False
                        (EVENTS / f"{event['id']}.json").write_text(json.dumps(event, indent=2), "utf-8")
                        changes.append(event)
                        continue
                    # Preserve the last known baseline while access is temporarily
                    # unavailable; the next scan can detect a later readable state.
                    after[rel] = old
                    continue
            kind = "created" if old is None else ("deleted" if new is None else "modified")
            event = _event(root_id, root, rel, kind, old, new, "reconciliation_scan", reason)
            changes.append(event)
        row["baseline"] = after
        row["last_scan"] = time.time()
        row["coverage"] = {**stats, "watcher": monitor_status()["backend"]}
        rows[root_id] = row
        _save_roots(rows)
        return changes


def scan_all() -> list[dict]:
    all_changes = []
    for row in list_roots():
        if row.get("enabled"):
            try:
                all_changes.extend(scan_root(row["id"]))
            except Exception as exc:
                governance.audit("folder monitor scan failed", 2, "failed", {"root_id": row["id"], "reason": str(exc)[:200]})
    return all_changes


def list_events(root_id: str | None = None, limit: int = 100) -> list[dict]:
    rows = []
    for p in sorted(EVENTS.glob("change-*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            row = json.loads(p.read_text("utf-8"))
        except (OSError, ValueError):
            continue
        if root_id and row.get("root_id") != root_id:
            continue
        rows.append(row)
        if len(rows) >= max(1, min(int(limit), 500)):
            break
    return rows


def attach_validation(event_ids: list[str], validation_id: str, status: str, summary: str = "") -> None:
    for event_id in event_ids:
        p = EVENTS / (re.sub(r"[^a-zA-Z0-9_-]", "-", event_id) + ".json")
        try:
            row = json.loads(p.read_text("utf-8"))
            row["validation_id"] = validation_id
            row["validation_status"] = status
            row["validation_summary"] = summary[:350]
            p.write_text(json.dumps(row, indent=2), "utf-8")
        except (OSError, ValueError):
            continue


def restore_event(event_id: str, confirmed: bool = False) -> dict:
    if confirmed is not True:
        raise ValueError("Explicit confirmation is required before restoring a monitored file.")
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "-", event_id)
    if safe_id != event_id:
        raise ValueError("Invalid change event identifier.")
    p = EVENTS / (safe_id + ".json")
    if not p.is_file():
        raise ValueError("Change event was not found.")
    event = json.loads(p.read_text("utf-8"))
    if event.get("restored"):
        raise ValueError("This change event has already been restored.")
    if not event.get("restore_available"):
        raise ValueError("No safe previous file snapshot is available for this change.")
    root_record = _load_roots().get(event.get("root_id", ""))
    if not root_record:
        raise ValueError("The monitored-folder record is missing; re-register the original folder before recovery.")
    recorded_root = Path(event["root"])
    if recorded_root.is_symlink():
        raise ValueError("Refusing recovery because the monitored folder path is now a symbolic link.")
    root = recorded_root.resolve()
    if Path(root_record["path"]).resolve() != root:
        raise ValueError("The change event no longer matches its registered folder. Recovery was blocked.")
    rel = PurePosixPath(event["path"])
    if rel.is_absolute() or not rel.parts or ".." in rel.parts or _excluded_rel(str(rel)):
        raise ValueError("Unsafe recovery path.")
    candidate = root / Path(*rel.parts)
    probe = root
    for part in rel.parts:
        probe = probe / part
        if probe.is_symlink():
            raise ValueError("Refusing to restore through a symbolic link.")
    target = candidate.resolve()
    if root not in target.parents:
        raise ValueError("Recovery path resolves outside the registered folder.")
    if not root.is_dir():
        raise ValueError("Monitored folder is unavailable.")

    # Do not overwrite a later edit that happened after the event being rolled back.
    current_hash = None
    if target.is_file():
        try:
            if target.stat().st_size > MAX_FILE:
                raise ValueError("The current file is larger than the recovery limit. Refusing to read or overwrite it.")
            current_data = target.read_bytes()
            current_hash = hashlib.sha256(current_data).hexdigest()
        except OSError as exc:
            raise ValueError("Could not inspect the current file before recovery.") from exc
    expected_after = event.get("after_hash")
    if event["kind"] == "deleted":
        if target.exists():
            raise ValueError("The file exists again. Review its current contents before restoring this deletion event.")
    elif event["kind"] == "created":
        if current_hash != expected_after:
            raise ValueError("The created file has changed since this event. Refusing to delete newer content.")
    elif event["kind"] == "modified":
        if current_hash != expected_after:
            raise ValueError("The file has changed again since this event. Restore the latest change event instead.")
    else:
        raise ValueError("This event type does not support rollback.")

    safety = governance.create_checkpoint(root)
    previous = event.get("before_blob")
    if previous:
        blob = (BLOBS / previous).resolve()
        if BLOBS.resolve() not in blob.parents or not blob.is_file() or hashlib.sha256(blob.read_bytes()).hexdigest() != previous:
            raise ValueError("Previous file snapshot is missing or failed its integrity check.")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(blob, target)
    elif event.get("kind") == "created":
        target.unlink()
    else:
        raise ValueError("No retained previous version exists for this change.")
    event["restored_at"] = time.time()
    event["restored"] = True
    event["safety_checkpoint"] = safety["id"]
    p.write_text(json.dumps(event, indent=2), "utf-8")
    governance.audit("monitored file restored", 3, "success", {
        "change_id": event_id, "path": str(target), "safety_checkpoint": safety["id"],
    })
    return {"status": "restored", "path": str(target), "safety_checkpoint": safety["id"]}


# ---------- event-driven watcher with periodic reconciliation ----------
def _watchdog_types():
    try:
        from watchdog.events import FileSystemEventHandler
        from watchdog.observers import Observer
        return FileSystemEventHandler, Observer
    except ImportError:
        return None, None


def _stop_observer(root_id: str) -> None:
    with MONITOR_LOCK:
        observer = _OBSERVERS.pop(root_id, None)
    if observer:
        try:
            observer.stop()
            observer.join(timeout=2.0)
        except Exception:
            pass


def _event_rel_path(event_path: str | Path, root: Path) -> str:
    """Normalize watchdog paths before converting them to a monitored relative path."""
    candidate = Path(event_path).resolve(strict=False)
    base = root.resolve(strict=False)
    return candidate.relative_to(base).as_posix()


def _sync_observers() -> None:
    if not _MONITOR_STARTED:
        return
    BaseHandler, Observer = _watchdog_types()
    if not BaseHandler or not Observer:
        return
    with MONITOR_LOCK:
        roots = {r["id"]: r for r in list_roots() if r.get("enabled")}
        for root_id in list(_OBSERVERS):
            if root_id not in roots:
                _stop_observer(root_id)
        for root_id, row in roots.items():
            if root_id in _OBSERVERS:
                continue
            root = Path(row["path"])
            if not root.is_dir():
                continue

            def make_handler(bound_root_id: str, bound_root: Path):
                class Handler(BaseHandler):
                    def on_created(self, event):
                        if not event.is_directory:
                            try: _record_single_path(bound_root_id, bound_root, _event_rel_path(event.src_path, bound_root))
                            except (ValueError, OSError): pass
                    def on_modified(self, event):
                        if not event.is_directory:
                            try: _record_single_path(bound_root_id, bound_root, _event_rel_path(event.src_path, bound_root))
                            except (ValueError, OSError): pass
                    def on_deleted(self, event):
                        if not event.is_directory:
                            try: _record_deleted_path(bound_root_id, bound_root, _event_rel_path(event.src_path, bound_root))
                            except (ValueError, OSError): pass
                    def on_moved(self, event):
                        if not event.is_directory:
                            try: _record_deleted_path(bound_root_id, bound_root, _event_rel_path(event.src_path, bound_root), "watchdog_move")
                            except (ValueError, OSError): pass
                            try: _record_single_path(bound_root_id, bound_root, _event_rel_path(event.dest_path, bound_root), "watchdog_move")
                            except (ValueError, OSError): pass
                return Handler()

            observer = Observer()
            observer.schedule(make_handler(root_id, root), str(root), recursive=True)
            try:
                observer.start()
                _OBSERVERS[root_id] = observer
            except Exception as exc:
                governance.audit("filesystem observer start failed", 2, "warning", {"root_id": root_id, "reason": str(exc)[:180]})


def monitor_status() -> dict:
    BaseHandler, _Observer = _watchdog_types()
    watchdog_ready = bool(BaseHandler and _Observer)
    roots = [x for x in list_roots() if x.get("enabled")]
    with MONITOR_LOCK:
        active = len(_OBSERVERS)
    if watchdog_ready and active >= len(roots):
        backend = "watchdog+reconciliation"
    elif watchdog_ready and active:
        backend = "watchdog_partial+reconciliation"
    else:
        backend = "polling_fallback"
    return {
        "running": bool(_MONITOR_STARTED),
        "backend": backend,
        "event_driven": watchdog_ready and active > 0,
        "watchdog_installed": watchdog_ready,
        "active_watchers": active,
        "enabled_roots": len(roots),
        "unwatched_roots": max(0, len(roots) - active),
        "reconciliation_seconds": RECONCILE_SECONDS if backend == "watchdog+reconciliation" else 3.0,
        "max_file_bytes": MAX_FILE,
        "max_files_per_folder": MAX_FILES,
        "snapshot_store_limit_bytes": MAX_BLOB_STORE,
        "snapshot_store_used_bytes": _blob_usage(),
    }


def _monitor_loop():
    while not _STOP.is_set():
        status = monitor_status()
        interval = RECONCILE_SECONDS if status["backend"] == "watchdog+reconciliation" else 3.0
        if _STOP.wait(interval):
            break
        scan_all()
        _sync_observers()


def start_monitor():
    global _MONITOR_STARTED
    if _MONITOR_STARTED:
        _sync_observers()
        return
    _STOP.clear()
    _MONITOR_STARTED = True
    _sync_observers()
    threading.Thread(target=_monitor_loop, daemon=True, name="goks-folder-monitor").start()


def stop_monitor():
    global _MONITOR_STARTED
    _STOP.set()
    _MONITOR_STARTED = False
    with MONITOR_LOCK:
        ids = list(_OBSERVERS)
    for root_id in ids:
        _stop_observer(root_id)
