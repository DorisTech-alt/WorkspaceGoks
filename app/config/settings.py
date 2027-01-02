"""Unified settings management for Goks.

Centralizes all user-configurable settings with defaults, validation,
persistence to ``settings.json``, and environment-variable precedence.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

# Default settings. Keys match the keys used in settings.json.
DEFAULTS: Dict[str, Any] = {
    "scope": "workspace",
    "keep_vision": False,
    "memory_saver": False,
    "auto_tune": True,
    "disabled_tools": [],
    # Media endpoints (image / video)
    "media_image_endpoint": "",
    "media_image_key": "",
    "media_video_endpoint": "",
    "media_video_key": "",
    # Knowledge base
    "knowledge_semantic_search": False,
    # Validation behavior
    "validation_auto_run_tests": False,
    # Image adapter preference when no external endpoint is configured
    "image_default_adapter": "local",  # local | cloudflare | comfyui | pollinations
    # UI
    "theme": "system",  # system | light | dark
}

VALID_SCOPES = {"workspace", "home", "full"}
VALID_IMAGE_ADAPTERS = {"local", "cloudflare", "comfyui", "pollinations"}


class Settings:
    """Thread-unsafe in-memory settings with file persistence.

    Environment variables take precedence over saved settings for media
    endpoints and keys, matching existing behavior.
    """

    def __init__(self, settings_file: Path):
        self._file = settings_file
        self._data: Dict[str, Any] = dict(DEFAULTS)
        self._load()

    def _load(self) -> None:
        try:
            raw = json.loads(self._file.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key, value in raw.items():
                    if key in DEFAULTS:
                        self._data[key] = value
        except (OSError, ValueError):
            pass

    def save(self) -> None:
        self._file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._file.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self._data, indent=2), encoding="utf-8")
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        try:
            tmp.replace(self._file)
        except (OSError, PermissionError):
            if self._file.exists():
                self._file.unlink()
            tmp.replace(self._file)

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, DEFAULTS.get(key, default))

    def set(self, key: str, value: Any) -> None:
        if key not in DEFAULTS:
            raise KeyError(f"Unknown setting: {key}")
        self._validate(key, value)
        self._data[key] = value

    def __getitem__(self, key: str) -> Any:
        return self.get(key)

    def __setitem__(self, key: str, value: Any) -> None:
        self.set(key, value)

    def update(self, changes: Dict[str, Any]) -> None:
        for key, value in changes.items():
            self.set(key, value)
        self.save()

    def _validate(self, key: str, value: Any) -> None:
        if key == "scope" and value not in VALID_SCOPES:
            raise ValueError(f"scope must be one of {sorted(VALID_SCOPES)}")
        if key == "image_default_adapter" and value not in VALID_IMAGE_ADAPTERS:
            raise ValueError(
                f"image_default_adapter must be one of {sorted(VALID_IMAGE_ADAPTERS)}"
            )
        if key in {"keep_vision", "memory_saver", "auto_tune", "knowledge_semantic_search", "validation_auto_run_tests"}:
            if not isinstance(value, bool):
                raise ValueError(f"{key} must be boolean")
        if key == "disabled_tools":
            if not isinstance(value, list):
                raise ValueError("disabled_tools must be a list")
            if not all(isinstance(x, str) for x in value):
                raise ValueError("disabled_tools items must be strings")

    def as_dict(self) -> Dict[str, Any]:
        return dict(self._data)

    # ---- media endpoint resolution (env takes precedence) ----

    def media_endpoint(self, kind: str) -> str:
        """Return configured media endpoint for 'image' or 'video'."""
        env_var = os.getenv(f"{kind.upper()}_API_URL", "").strip()
        if env_var:
            return env_var
        return str(self.get(f"media_{kind}_endpoint", ""))

    def media_key(self, kind: str) -> str:
        """Return configured media API key for 'image' or 'video'."""
        env_var = os.getenv(f"{kind.upper()}_API_KEY", "").strip()
        if env_var:
            return env_var
        return str(self.get(f"media_{kind}_key", ""))

    @classmethod
    def defaults(cls) -> Dict[str, Any]:
        return dict(DEFAULTS)
