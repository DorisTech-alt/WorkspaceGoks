"""SQLite knowledge base with full-text search for Goks.

Replaces the line-based markdown storage in ``brain.py`` with a proper
SQLite database supporting keyword (FTS5) search. Existing ``.md`` knowledge
files can be migrated with ``scripts/migrate_knowledge.py``.

Schema:
    entries(slug, kind, text, source, tags, created_at, updated_at, embedding_id)
    fts_entries (standalone FTS5 table, synced manually)
"""
from __future__ import annotations

import hashlib
import sqlite3
import time
from pathlib import Path
from typing import List, Optional

from paths import DATA

DB_PATH = DATA / "knowledge.db"

KIND_LABELS = {
    "lesson": "lessons", "lessons": "lessons",
    "fact": "facts", "facts": "facts",
    "project": "projects", "projects": "projects",
    "preference": "preferences", "preferences": "preferences",
}


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


def init_db() -> None:
    """Initialize the knowledge database and FTS5 virtual table."""
    DATA.mkdir(parents=True, exist_ok=True)
    conn = _connect()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS entries (
                slug         TEXT PRIMARY KEY,
                kind         TEXT NOT NULL,
                text         TEXT NOT NULL,
                source       TEXT DEFAULT '',
                tags         TEXT DEFAULT '',
                created_at   TEXT NOT NULL,
                updated_at   TEXT NOT NULL,
                embedding_id TEXT DEFAULT ''
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS fts_entries
                USING fts5(slug, text, tokenize='unicode61');
            CREATE INDEX IF NOT EXISTS idx_entries_kind ON entries(kind);
            CREATE INDEX IF NOT EXISTS idx_entries_created ON entries(created_at);
            """
        )
        # Sync FTS index for existing entries
        rows = conn.execute("SELECT slug, text FROM entries").fetchall()
        for slug, text in rows:
            conn.execute("DELETE FROM fts_entries WHERE slug = ?", (slug,))
            conn.execute(
                "INSERT INTO fts_entries(slug, text) VALUES (?, ?)",
                (slug, text),
            )
        conn.commit()
    finally:
        conn.close()


def _slug(kind: str, text: str) -> str:
    digest = hashlib.sha256(f"{kind}:{text}".encode("utf-8")).hexdigest()[:16]
    return f"{kind}-{digest}"


def _sync_fts(conn: sqlite3.Connection, slug: str, text: str) -> None:
    conn.execute("DELETE FROM fts_entries WHERE slug = ?", (slug,))
    conn.execute(
        "INSERT INTO fts_entries(slug, text) VALUES (?, ?)",
        (slug, text),
    )


def remember(kind: str, text: str, source: str = "", tags: str = "") -> str:
    """Save a knowledge entry. Returns the entry slug."""
    init_db()
    kind = KIND_LABELS.get(kind.lower().strip(), kind.lower().strip())
    text = " ".join(str(text or "").split())[:600]
    if not text:
        raise ValueError("Nothing to remember")
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    slug = _slug(kind, text)
    conn = _connect()
    try:
        existing = conn.execute(
            "SELECT slug FROM entries WHERE slug = ?", (slug,)
        ).fetchone()
        if existing:
            conn.execute(
                """UPDATE entries SET text=?, source=?, tags=?, updated_at=?
                   WHERE slug=?""",
                (text, source, tags, now, slug),
            )
            _sync_fts(conn, slug, text)
            conn.commit()
            return slug
        conn.execute(
            """INSERT INTO entries(slug, kind, text, source, tags, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (slug, kind, text, source, tags, now, now),
        )
        _sync_fts(conn, slug, text)
        conn.commit()
        return slug
    finally:
        conn.close()


def entries(kind: Optional[str] = None, limit: int = 100) -> List[dict]:
    """List knowledge entries, optionally filtered by kind."""
    init_db()
    conn = _connect()
    try:
        if kind:
            kind = KIND_LABELS.get(kind.lower().strip(), kind.lower().strip())
            rows = conn.execute(
                """SELECT slug, kind, text, source, tags, created_at, updated_at
                   FROM entries WHERE kind = ? ORDER BY created_at DESC LIMIT ?""",
                (kind, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT slug, kind, text, source, tags, created_at, updated_at
                   FROM entries ORDER BY created_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [
            {
                "slug": r[0], "kind": r[1], "text": r[2], "source": r[3],
                "tags": r[4], "created_at": r[5], "updated_at": r[6],
            }
            for r in rows
        ]
    finally:
        conn.close()


def search(query: str, limit: int = 6) -> List[dict]:
    """Full-text search across knowledge entries."""
    init_db()
    if not query or not query.strip():
        return []
    conn = _connect()
    try:
        rows = conn.execute(
            """SELECT e.slug, e.kind, e.text, e.source, e.tags, e.created_at, e.updated_at,
                      bm25(fts_entries) AS rank
               FROM fts_entries
               JOIN entries e ON e.slug = fts_entries.slug
               WHERE fts_entries MATCH ?
               ORDER BY rank
               LIMIT ?""",
            (query, limit),
        ).fetchall()
        return [
            {
                "slug": r[0], "kind": r[1], "text": r[2], "source": r[3],
                "tags": r[4], "created_at": r[5], "updated_at": r[6],
                "rank": r[7],
            }
            for r in rows
        ]
    finally:
        conn.close()


def forget(kind: str, text: str) -> bool:
    """Remove a knowledge entry by kind and text. Returns True if deleted."""
    init_db()
    kind = KIND_LABELS.get(kind.lower().strip(), kind.lower().strip())
    text = " ".join(str(text or "").split())[:600]
    slug = _slug(kind, text)
    conn = _connect()
    try:
        cur = conn.execute("DELETE FROM entries WHERE slug = ?", (slug,))
        conn.execute("DELETE FROM fts_entries WHERE slug = ?", (slug,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def migrate_from_md_files(knowledge_dir: Path) -> int:
    """Import existing knowledge .md files into SQLite. Returns count imported."""
    init_db()
    count = 0
    for md_file in knowledge_dir.glob("*.md"):
        kind_label = md_file.stem  # lessons, facts, projects, preferences
        kind = kind_label.rstrip("s") if kind_label.endswith("s") else kind_label
        try:
            lines = md_file.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            line = line.strip()
            if line.startswith("- "):
                entry_text = line[2:].strip()
                if entry_text:
                    try:
                        remember(kind, entry_text, source=str(md_file.name))
                        count += 1
                    except ValueError:
                        continue
    return count
