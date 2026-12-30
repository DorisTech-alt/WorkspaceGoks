"""Explicit, read-only GitHub release checks for the desktop updater UI."""
from __future__ import annotations

import re
from urllib.parse import urlparse

import httpx


REPOSITORY = "DorisTech-alt/WorkspaceGoks"
LATEST_RELEASE_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
_RELEASE_TAG = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
_ALLOWED_ASSETS = {
    "Goks-Setup.exe": "windows_setup",
    "Goks-Windows-Portable.zip": "windows_portable",
    "Goks-Companion.apk": "android_apk",
    "WorkspaceGoks-Setup.exe": "windows_setup",
    "WorkspaceGoks-Windows-Portable.zip": "windows_portable",
    "WorkspaceGoks-Companion.apk": "android_apk",
    "SHA256SUMS.txt": "checksums",
}
# Prefer the Goks-branded download when a release publishes both names for older clients.
_ASSET_PRIORITY = {
    "Goks-Setup.exe": 2,
    "Goks-Windows-Portable.zip": 2,
    "Goks-Companion.apk": 2,
    "SHA256SUMS.txt": 2,
    "WorkspaceGoks-Setup.exe": 1,
    "WorkspaceGoks-Windows-Portable.zip": 1,
    "WorkspaceGoks-Companion.apk": 1,
}


def _version(value: str) -> tuple[int, int, int]:
    match = _RELEASE_TAG.fullmatch(str(value or "").strip())
    if not match:
        raise ValueError("Release version must use MAJOR.MINOR.PATCH format.")
    return tuple(int(part) for part in match.groups())


def _trusted_release_asset(asset: dict) -> tuple[str, str] | None:
    name = str(asset.get("name") or "")
    key = _ALLOWED_ASSETS.get(name)
    url = str(asset.get("browser_download_url") or "")
    parsed = urlparse(url)
    if not key or parsed.scheme != "https" or parsed.hostname != "github.com":
        return None
    expected_prefix = f"/{REPOSITORY}/releases/download/"
    if not parsed.path.startswith(expected_prefix) or parsed.path.rsplit("/", 1)[-1] != name:
        return None
    return key, url


def format_release_check(current_version: str, release: dict) -> dict:
    if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
        raise ValueError("GitHub did not return a stable published release.")
    tag = str(release.get("tag_name") or "")
    latest = tag[1:] if tag.startswith("v") else tag
    current_key = _version(current_version)
    latest_key = _version(latest)
    release_url = str(release.get("html_url") or "")
    parsed_release = urlparse(release_url)
    if parsed_release.scheme != "https" or parsed_release.hostname != "github.com":
        raise ValueError("GitHub returned an invalid release page URL.")

    selected_assets = {}
    for asset in release.get("assets") or []:
        if isinstance(asset, dict):
            trusted = _trusted_release_asset(asset)
            if trusted:
                key, url = trusted
                priority = _ASSET_PRIORITY.get(str(asset.get("name") or ""), 0)
                if key not in selected_assets or priority > selected_assets[key][0]:
                    selected_assets[key] = (priority, url)
    assets = {key: value[1] for key, value in selected_assets.items()}

    base = {
        "current_version": "v" + ".".join(map(str, current_key)),
        "latest_version": "v" + ".".join(map(str, latest_key)),
        "release_url": release_url,
        "published_at": str(release.get("published_at") or ""),
        "release_notes": str(release.get("body") or "")[:6000],
        "assets": assets,
    }
    if latest_key > current_key:
        return {"status": "update_available", **base}
    return {"status": "current", **base}


def check_latest_release(current_version: str, client_get=None) -> dict:
    """Fetch the latest stable release; this function never downloads release assets."""
    _version(current_version)
    get = client_get or httpx.get
    response = get(
        LATEST_RELEASE_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "Goks-update-check",
        },
        timeout=10.0,
    )
    if response.status_code == 404:
        return {
            "status": "no_release",
            "current_version": "v" + current_version.lstrip("v"),
            "message": "No stable release has been published yet.",
        }
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError("GitHub returned an invalid release response.") from exc
    return format_release_check(current_version, payload)
