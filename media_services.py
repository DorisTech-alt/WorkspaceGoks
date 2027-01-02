"""Local configuration for image and video generation endpoints.

API keys are protected with Windows DPAPI when running on Windows. The app
never sends saved keys back to the browser.
"""
from __future__ import annotations

import copy
import json
import os
import re
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import online_models
from paths import DATA

from app.security.secrets import encrypt as _encrypt_secret, decrypt as _decrypt_secret

FILE = DATA / "media_services.json"
KINDS = {"image", "video"}


def _read() -> dict:
    try:
        data = json.loads(FILE.read_text("utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    result = {}
    for kind in KINDS:
        item = data.get(kind)
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or "").strip()[:1200]
        key = item.get("api_key") or ""
        if isinstance(key, str) and key:
            key = _decrypt_secret(key)
        result[kind] = {"url": url, "api_key": key if isinstance(key, str) else ""}
    return result


def _write(data: dict) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True)
    persisted = copy.deepcopy(data)
    for item in persisted.values():
        if isinstance(item, dict) and isinstance(item.get("api_key"), str):
            item["api_key"] = _encrypt_secret(item["api_key"])
    temporary = FILE.with_name(FILE.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        temporary.write_text(json.dumps(persisted, indent=2), "utf-8")
        try:
            os.chmod(temporary, 0o600)
        except OSError:
            pass
        temporary.replace(FILE)
        try:
            os.chmod(FILE, 0o600)
        except OSError:
            pass
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


def validate_endpoint(value: str) -> str:
    value = str(value or "").strip()
    if not value:
        return ""
    if len(value) > 1200 or re.search(r"\s", value):
        raise ValueError("Enter a valid media API endpoint URL.")
    try:
        parsed = urlsplit(value)
    except ValueError as exc:
        raise ValueError("Enter a valid media API endpoint URL.") from exc
    local = (parsed.hostname or "").lower() in {"localhost", "127.0.0.1", "::1"}
    if parsed.scheme != "https" and not (parsed.scheme == "http" and local):
        raise ValueError("Use an HTTPS endpoint. HTTP is allowed only for localhost media services.")
    if not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Enter the media API URL without credentials, query strings or fragments.")
    return value.rstrip("/")


def get_service(kind: str) -> dict:
    if kind not in KINDS:
        raise ValueError("Choose image or video.")
    return _read().get(kind, {"url": "", "api_key": ""})


def set_service(kind: str, url: str, api_key: str = "") -> dict:
    if kind not in KINDS:
        raise ValueError("Choose image or video.")
    endpoint = validate_endpoint(url)
    current = _read()
    previous = current.get(kind, {"url": "", "api_key": ""})
    key = str(api_key or "").strip() or previous.get("api_key", "")
    if len(key) > 4096:
        raise ValueError("The media API key is too long.")
    if not endpoint:
        current.pop(kind, None)
    else:
        current[kind] = {"url": endpoint, "api_key": key}
    _write(current)
    return {"kind": kind, "configured": bool(endpoint), "has_api_key": bool(key), "url": endpoint}


def public_config() -> dict:
    result = {}
    saved = _read()
    for kind in sorted(KINDS):
        item = saved.get(kind, {})
        # Environment variables take precedence; endpoint values are safe to display.
        env_local = os.getenv("LOCAL_" + kind.upper() + "_API_URL", "")
        env_hosted = os.getenv(kind.upper() + "_API_URL", "")
        url = env_local or env_hosted or item.get("url", "")
        managed_by_environment = bool(env_local or env_hosted)
        if env_local:
            has_api_key = bool(os.getenv("LOCAL_" + kind.upper() + "_API_KEY"))
        elif env_hosted:
            has_api_key = bool(os.getenv(kind.upper() + "_API_KEY"))
        else:
            has_api_key = bool(item.get("api_key"))
        result[kind] = {
            "url": url,
            "configured": bool(url),
            "mode": "local" if (env_local or (not env_hosted and item.get("url", "").startswith(("http://localhost", "http://127.0.0.1", "http://[::1]")))) else ("hosted" if url else "not connected"),
            "has_api_key": has_api_key,
            "managed_by_environment": managed_by_environment,
        }
    return result
