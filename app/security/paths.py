"""Workspace-scoped file access control for Goks.

Provides ``resolve()`` and ``blocked()`` used by file-reading/writing tools
to keep user data inside the active workspace while allowing scoped expansion
to home or full access. Credential directories and filenames are blocked at
every access level.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

DENY_PARTS = {
    ".ssh", ".aws", ".gnupg", ".kube", ".docker", ".azure",
    ".config", ".local", ".cache",
}
DENY_NAMES = {
    "login data", "cookies", "web data", "local state", "key4.db", "logins.json",
    ".env", ".env.local", ".env.production", "id_rsa", "id_ed25519",
    "credentials.json", "secrets.json", ".npmrc", ".pypirc", ".netrc", ".pgpass",
    ".git-credentials",
}
BLOCKED_EXTENSIONS = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore")


def blocked(p: Path) -> bool:
    """Return True if a resolved path contains credential or secret material."""
    parts = [x.lower() for x in p.parts]
    return any(
        x in DENY_PARTS
        or x in DENY_NAMES
        or x.startswith(".env")
        or x.endswith(BLOCKED_EXTENSIONS)
        for x in parts
    )


def resolve(
    p: str,
    workspace: Path,
    scope: str = "workspace",
    skills_dir: Optional[Path] = None,
    know_dir: Optional[Path] = None,
) -> Path:
    """Resolve a user-supplied path under the configured access scope.

    - Relative paths always live inside ``workspace``.
    - Absolute paths depend on scope: workspace (default), home, or full.
    - Credential directories and filenames are blocked at every level.
    """
    raw = os.path.expanduser(p or ".")
    full = (Path(raw) if os.path.isabs(raw) else workspace / raw).resolve()

    if blocked(full):
        raise ValueError(
            "Blocked: this path may contain credentials or browser secrets. "
            "Credential protection applies at every file-access level."
        )

    if scope == "full":
        return full

    roots = [workspace]
    if skills_dir is not None:
        roots.append(skills_dir)
    if know_dir is not None:
        roots.append(know_dir)
    if scope == "home":
        roots.append(Path.home().resolve())

    if not any(full == r or r in full.parents for r in roots):
        raise ValueError(
            f"'{p}' is outside the allowed area (access level: {scope}). "
            "The user can raise the file access level in the sidebar."
        )
    return full
