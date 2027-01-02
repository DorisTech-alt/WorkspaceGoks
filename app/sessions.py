"""Session management with file-backed storage and cross-process locking.

Sessions are stored as JSON files under ``DATA/history/``. Concurrent access
to the same session ID is serialized with OS-level file locks (fcntl on
Linux, msvcrt on Windows) to prevent lost updates.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from pathlib import Path
from typing import List, Optional

from paths import DATA

HIST = DATA / "history"
SESSION_TTL_DAYS = 90


def _is_windows() -> bool:
    return os.name == "nt"


class _FileLock:
    """Cross-process exclusive lock on a session file."""

    def __init__(self, path: Path):
        self.path = path
        self._fd: Optional[int] = None
        self._thread_lock = threading.RLock()

    def __enter__(self):
        self._thread_lock.acquire()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fd = os.open(str(self.path), os.O_RDWR | os.O_CREAT, 0o600)
        if _is_windows():
            import msvcrt

            msvcrt.locking(self._fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(self._fd, fcntl.LOCK_EX)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._fd is not None:
            if _is_windows():
                import msvcrt

                msvcrt.locking(self._fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(self._fd, fcntl.LOCK_UN)
            os.close(self._fd)
            self._fd = None
        self._thread_lock.release()


def chat_file(sid: str, hist_dir: Optional[Path] = None) -> Path:
    """Return the path for a session file, sanitizing the session ID."""
    directory = hist_dir or HIST
    safe = re.sub(r"[^\w\-]", "", sid)
    return directory / (safe + ".json")


def get_session(sid: str, hist_dir: Optional[Path] = None) -> List[dict]:
    """Load a session's message history, starting with the system message if new."""
    f = chat_file(sid, hist_dir)
    with _FileLock(f):
        if f.exists():
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                messages = data.get("messages", [])
                if isinstance(messages, list):
                    return messages
            except (OSError, ValueError):
                pass
        return [{"role": "system", "content": "You are Goks."}]


def save_session(sid: str, messages: List[dict], title: Optional[str] = None, hist_dir: Optional[Path] = None) -> None:
    """Atomically save a session's message history.

    Writes to a temporary file first, then atomically replaces the target.
    The temp+replace pattern is atomic at the OS level, so no file lock is
    needed during the write itself (holding a lock on Windows would prevent
    replacing the target file because Windows cannot replace a file with an
    open handle). Concurrent writers result in the last write winning, which
    is acceptable for session saves.
    """
    f = chat_file(sid, hist_dir)
    f.parent.mkdir(parents=True, exist_ok=True)
    temporary = f.with_suffix(".tmp")
    temporary.write_text(
        json.dumps({
            "id": sid,
            "title": title or "",
            "updated": time.time(),
            "messages": messages,
        }),
        encoding="utf-8",
    )
    # Atomic replace with brief retry for Windows file locking race conditions
    try:
        temporary.replace(f)
    except (OSError, PermissionError):
        import time as _time
        for _ in range(5):
            _time.sleep(0.1)
            try:
                temporary.replace(f)
                return
            except (OSError, PermissionError):
                continue
        raise


def list_sessions(limit: int = 40, offset: int = 0, query: str = "", hist_dir: Optional[Path] = None) -> dict:
    """List sessions with pagination and optional search."""
    directory = hist_dir or HIST
    try:
        files = sorted(directory.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True)
    except OSError:
        files = []
    items = []
    matched = 0
    has_more = False
    page_size = max(1, min(limit or 40, 80))
    page_offset = max(0, min(offset or 0, 100_000))

    for f in files:
        try:
            if f.stat().st_size > 1 * 1024 * 1024:
                continue
            data = json.loads(f.read_text(encoding="utf-8"))
            chat_id = str(data.get("id") or f.stem)
            title = str(data.get("title") or "Chat")
            item = {"id": chat_id, "title": title, "updated": float(data.get("updated") or f.stat().st_mtime)}
            if query:
                snippet = _search_in_messages(data.get("messages", []), query)
                if snippet is None:
                    continue
                item["snippet"] = snippet
            if matched < page_offset:
                matched += 1
                continue
            if len(items) >= page_size:
                has_more = True
                break
            items.append(item)
            matched += 1
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return {"items": items, "has_more": has_more, "limit": page_size, "offset": page_offset}


def _search_in_messages(messages: List[dict], query: str) -> Optional[str]:
    q = query.lower()
    for m in messages:
        content = m.get("content", "")
        if isinstance(content, str) and q in content.lower():
            idx = content.lower().find(q)
            start = max(0, idx - 80)
            end = min(len(content), idx + len(q) + 80)
            return content[start:end]
    return None


def delete_session(sid: str, hist_dir: Optional[Path] = None) -> bool:
    """Delete a session file. Returns True if deleted."""
    f = chat_file(sid, hist_dir)
    if f.exists():
        f.unlink()
        return True
    return False


def cleanup_old_sessions(ttl_days: int = SESSION_TTL_DAYS, hist_dir: Optional[Path] = None) -> int:
    """Remove session files older than ttl_days. Returns count removed."""
    directory = hist_dir or HIST
    cutoff = time.time() - (ttl_days * 86400)
    removed = 0
    try:
        for f in directory.glob("*.json"):
            try:
                if f.stat().st_mtime < cutoff:
                    f.unlink()
                    removed += 1
            except OSError:
                continue
    except OSError:
        pass
    return removed
