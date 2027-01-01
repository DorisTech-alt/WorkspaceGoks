"""Visual design studio: licensed image discovery, local assets, editable design docs and code export."""
from __future__ import annotations

import base64
import hashlib
import html
import io
import json
import mimetypes
import os
import re
import time
import uuid
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

import httpx
import design_lib
from paths import DATA, WORKSPACE_DEFAULT

ROOT = DATA / "design_studio"
DOCS = ROOT / "documents"
COMPONENTS = ROOT / "components"
MANIFEST = ROOT / "assets.json"
MAX_ASSET_BYTES = 15 * 1024 * 1024
ALLOWED_LICENSES = {"cc0", "pdm", "by", "by-sa"}
ALLOWED_STYLE_KEYS = {
    "color", "backgroundColor", "fontSize", "fontWeight", "fontFamily", "fontStyle", "textDecoration",
    "textAlign", "padding", "paddingTop", "paddingBottom", "margin", "marginTop", "marginBottom",
    "borderRadius", "border", "borderWidth", "borderStyle", "borderColor", "boxShadow", "opacity",
    "width", "height", "maxWidth", "maxHeight", "minHeight", "minWidth", "objectFit", "objectPosition",
    "aspectRatio", "display", "gap", "alignItems", "justifyContent", "flexDirection", "flexWrap",
    "gridTemplateColumns", "letterSpacing", "lineHeight", "overflow",
}
IMAGE_SIGNATURES = {
    "image/jpeg": lambda b: b.startswith(b"\xff\xd8\xff"),
    "image/png": lambda b: b.startswith(b"\x89PNG\r\n\x1a\n"),
    "image/webp": lambda b: len(b) > 12 and b[:4] == b"RIFF" and b[8:12] == b"WEBP",
    "image/gif": lambda b: b.startswith((b"GIF87a", b"GIF89a")),
    "image/avif": lambda b: len(b) > 12 and b[4:12] in (b"ftypavif", b"ftypavis"),
}


def _ensure() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    COMPONENTS.mkdir(parents=True, exist_ok=True)
    (ROOT / "cache").mkdir(parents=True, exist_ok=True)


def _clean_query(value: str) -> str:
    query = " ".join((value or "").split()).strip()
    if not query or len(query) > 160:
        raise ValueError("Enter an image search phrase between 1 and 160 characters.")
    return query


def _https_url(value: str) -> str:
    value = str(value or "").strip()[:1200]
    parsed = urlparse(value)
    if parsed.scheme == "https" and parsed.netloc and not parsed.username and not parsed.password and not re.search(r"\s", value):
        return value
    return ""


def _search_provider_get(client, url: str, **kwargs):
    """Retry transient network and provider rate-limit/server failures."""
    last_error = None
    for attempt in range(3):
        try:
            response = client.get(url, **kwargs)
            if response.status_code not in {429, 500, 502, 503, 504} or attempt == 2:
                return response
            retry_after = response.headers.get("retry-after", "")
            try:
                delay = min(2.0, max(0.35, float(retry_after)))
            except (TypeError, ValueError):
                delay = 0.35 * (attempt + 1)
            time.sleep(delay)
        except httpx.HTTPError as exc:
            last_error = exc
            if attempt == 2:
                raise
            time.sleep(0.35 * (attempt + 1))
    if last_error:
        raise last_error
    raise RuntimeError("Image provider request did not complete.")


PROVIDERS = ("openverse", "unsplash", "wikimedia", "met", "nasa")
FREE_PROVIDERS = ("openverse", "wikimedia", "met", "nasa")
_MET_LICENSE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
_NASA_LICENSE_URL = "https://www.nasa.gov/nasa-brand-center/images-and-media/"


def _strip_html(value) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", str(value or "")))
    return " ".join(text.split())[:240]


def _allowed_license_code(value: str) -> str:
    """Map a provider licence label to the commercial-use licences Goks accepts."""
    text = _strip_html(value).lower()
    if not text or re.search(r"\b(?:nc|nd)\b|non.?commercial|no.?deriv", text):
        return ""
    if "cc0" in text:
        return "cc0"
    if "public domain" in text or text == "pd" or text.startswith(("pd ", "pd-", "pdm")):
        return "pdm"
    if re.search(r"\b(?:cc[\s-]?by[\s-]?sa|by-sa|by sa)\b", text):
        return "by-sa"
    if re.search(r"\bcc[\s-]?by\b", text) or re.fullmatch(r"by(?:[\s-]?\d(?:\.\d)?)?", text):
        return "by"
    return ""


def _nasa_https(value: str) -> str:
    value = str(value or "").strip()
    if value.startswith("http://"):
        parsed = urlparse(value)
        host = (parsed.hostname or "").lower()
        if host == "nasa.gov" or host.endswith(".nasa.gov"):
            value = "https://" + value[len("http://"):]
    return _https_url(value)


def _search_unsplash(client, query: str, page: int) -> dict:
    key = os.getenv("UNSPLASH_ACCESS_KEY", "").strip()
    response = _search_provider_get(client,
        "https://api.unsplash.com/search/photos",
        headers={"Authorization": f"Client-ID {key}"},
        params={"query": query, "page": page, "per_page": 18, "content_filter": "high"},
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Unsplash returned an unexpected response.")
    results = []
    for photo in payload.get("results", []):
        if not isinstance(photo, dict):
            continue
        user = photo.get("user") or {}
        links = photo.get("links") or {}
        urls = photo.get("urls") or {}
        image_url = _https_url(urls.get("regular") or urls.get("small"))
        if not image_url:
            continue
        username = user.get("username") or ""
        profile = (user.get("links") or {}).get("html") or "https://unsplash.com"
        if username:
            profile = f"https://unsplash.com/@{username}"
        joiner = "&" if "?" in profile else "?"
        profile += joiner + "utm_source=goks&utm_medium=referral"
        landing = links.get("html") or "https://unsplash.com"
        joiner = "&" if "?" in landing else "?"
        landing += joiner + "utm_source=goks&utm_medium=referral"
        results.append({
            "id": str(photo.get("id", "")), "provider": "unsplash",
            "title": photo.get("alt_description") or photo.get("description") or "Unsplash photograph",
            "creator": user.get("name") or "Unsplash photographer",
            "creator_url": _https_url(profile), "source_url": _https_url(landing),
            "src": image_url, "thumbnail": urls.get("small") or image_url,
            "width": photo.get("width"), "height": photo.get("height"),
            "license": "Unsplash License", "license_url": "https://unsplash.com/license",
            "attribution": "Photo by " + (user.get("name") or "the photographer") + " on Unsplash",
            "download_location": links.get("download_location"),
            "hotlink_required": True,
        })
    return {"results": results, "total": payload.get("total", len(results))}


def _search_openverse(client, query: str, page: int) -> dict:
    response = _search_provider_get(client,
        "https://api.openverse.org/v1/images/",
        params={
            "q": query, "page": page, "page_size": 18,
            "mature": "false", "license_type": "commercial",
            "license": ",".join(sorted(ALLOWED_LICENSES)),
        },
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Openverse returned an unexpected response.")
    results = []
    for photo in payload.get("results", []):
        if not isinstance(photo, dict):
            continue
        license_code = (photo.get("license") or "").lower()
        image_url = _https_url(photo.get("url") or "")
        thumb = _https_url(photo.get("thumbnail") or image_url)
        if license_code not in ALLOWED_LICENSES or not image_url:
            continue
        if not thumb:
            thumb = image_url
        results.append({
            "id": str(photo.get("id", "")), "provider": "openverse",
            "title": photo.get("title") or "Untitled image",
            "creator": photo.get("creator") or "Creator not identified",
            "creator_url": _https_url(photo.get("creator_url") or ""),
            "source_url": _https_url(photo.get("foreign_landing_url") or photo.get("detail_url") or ""),
            "src": image_url, "thumbnail": thumb,
            "width": photo.get("width"), "height": photo.get("height"),
            "license": license_code.upper() + ((" " + str(photo.get("license_version"))) if photo.get("license_version") else ""),
            "license_url": _https_url(photo.get("license_url") or ""),
            "attribution": photo.get("attribution") or "",
            "hotlink_required": False,
        })
    return {"results": results, "total": payload.get("result_count", len(results))}


def _search_wikimedia(client, query: str, page: int) -> dict:
    response = _search_provider_get(client,
        "https://commons.wikimedia.org/w/api.php",
        params={
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": "filetype:bitmap " + query, "gsrnamespace": 6, "gsrlimit": 18,
            "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 640,
        },
    )
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError:
        return {"results": [], "total": 0,
                "message": "Wikimedia Commons returned an unreadable response. Try again shortly or choose another free source."}
    if isinstance(payload, dict) and payload.get("error"):
        error = payload.get("error") or {}
        code = str(error.get("code") or "").lower()
        busy = "busy" in code or "too-many" in code
        return {"results": [], "total": 0,
                "message": ("Wikimedia Commons search is busy right now. Try again in a moment or choose another free source."
                            if busy else "Wikimedia Commons could not complete that search. Try another phrase or source.")}
    pages = ((payload.get("query") or {}).get("pages") or {}) if isinstance(payload, dict) else {}
    results = []

    def meta(info: dict, key: str) -> str:
        raw = (info.get("extmetadata") or {}).get(key) or {}
        return str(raw.get("value") or "") if isinstance(raw, dict) else ""

    for entry in pages.values():
        if not isinstance(entry, dict):
            continue
        info = (entry.get("imageinfo") or [{}])[0]
        if not isinstance(info, dict):
            continue
        license_name = _strip_html(meta(info, "LicenseShortName") or meta(info, "License"))[:80]
        if not _allowed_license_code(license_name):
            continue
        image_url = _https_url(info.get("url") or "")
        if not image_url:
            continue
        thumb = _https_url(info.get("thumburl") or "") or image_url
        title = str(entry.get("title") or "Wikimedia Commons image")
        if title.lower().startswith("file:"):
            title = title[5:]
        title = title[:200] or "Wikimedia Commons image"
        creator = _strip_html(meta(info, "Artist")) or "Wikimedia Commons contributor"
        results.append({
            "id": str(entry.get("pageid") or ""), "provider": "wikimedia",
            "title": title, "creator": creator, "creator_url": "",
            "source_url": _https_url(info.get("descriptionurl") or ""),
            "src": image_url, "thumbnail": thumb,
            "width": info.get("width"), "height": info.get("height"),
            "license": license_name, "license_url": _https_url(meta(info, "LicenseUrl") or ""),
            "attribution": title + " by " + creator + " (" + license_name + ")",
            "hotlink_required": False,
        })
    return {"results": results, "total": len(results), "page": page}


def _search_met(client, query: str, page: int) -> dict:
    response = _search_provider_get(client,
        "https://collectionapi.metmuseum.org/public/collection/v1/search",
        params={"hasImages": "true", "q": query},
    )
    response.raise_for_status()
    payload = response.json()
    object_ids = []
    for value in (payload.get("objectIDs") or []) if isinstance(payload, dict) else []:
        text = str(value)
        if text.isdigit() and len(text) <= 12:
            object_ids.append(text)
        if len(object_ids) >= 6:
            break
    results = []
    for object_id in object_ids:
        try:
            detail_response = _search_provider_get(
                client, f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{object_id}")
            if detail_response.status_code != 200:
                continue
            item = detail_response.json()
        except (httpx.HTTPError, ValueError):
            continue
        if not isinstance(item, dict) or not item.get("isPublicDomain"):
            continue
        image_url = _https_url(item.get("primaryImage") or "")
        thumb = _https_url(item.get("primaryImageSmall") or "") or image_url
        if not image_url:
            continue
        title = _strip_html(item.get("title") or item.get("objectName") or "The Met artwork") or "The Met artwork"
        creator = _strip_html(item.get("artistDisplayName") or "") or "Unknown maker"
        source = _https_url(item.get("objectURL") or "") or (
            f"https://www.metmuseum.org/art/collection/search/{object_id}")
        results.append({
            "id": object_id, "provider": "met",
            "title": title[:200], "creator": creator[:160],
            "creator_url": _https_url(item.get("artistWikidata_URL") or ""),
            "source_url": source, "src": image_url, "thumbnail": thumb,
            "width": None, "height": None,
            "license": "Public Domain (CC0)", "license_url": _MET_LICENSE_URL,
            "attribution": title + " by " + creator + " — The Metropolitan Museum of Art (CC0)",
            "hotlink_required": False,
        })
    return {"results": results, "total": len(results)}


def _search_nasa(client, query: str, page: int) -> dict:
    response = _search_provider_get(client,
        "https://images-api.nasa.gov/search",
        params={"q": query, "media_type": "image", "page_size": 18},
    )
    response.raise_for_status()
    payload = response.json()
    items = ((payload.get("collection") or {}).get("items") or []) if isinstance(payload, dict) else []
    results = []
    for item in items:
        if not isinstance(item, dict):
            continue
        entries = item.get("data") or []
        data = entries[0] if entries and isinstance(entries[0], dict) else {}
        candidates = []
        for link in item.get("links") or []:
            if not isinstance(link, dict):
                continue
            url = _nasa_https(link.get("href") or "")
            if url:
                candidates.append((url, int(link.get("width") or 0) or 0))
        if not candidates:
            continue
        thumb = min(candidates, key=lambda pair: pair[1] or 10**9)[0]
        medium = [pair for pair in candidates if 500 <= pair[1] <= 2200]
        if medium:
            src = max(medium, key=lambda pair: pair[1])[0]
        else:
            src = max(candidates, key=lambda pair: pair[1])[0]
        title = _strip_html(data.get("title") or "NASA image") or "NASA image"
        creator = _strip_html(data.get("secondary_creator") or data.get("center") or "") or "NASA"
        nasa_id = str(data.get("nasa_id") or "")
        source = ("https://images.nasa.gov/details/" + nasa_id
                  if re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", nasa_id) else "https://images.nasa.gov/")
        results.append({
            "id": nasa_id, "provider": "nasa",
            "title": title[:200], "creator": creator[:160], "creator_url": "",
            "source_url": source, "src": src, "thumbnail": thumb,
            "width": None, "height": None,
            "license": "Public Domain (NASA)", "license_url": _NASA_LICENSE_URL,
            "attribution": title + " — " + creator + " / NASA",
            "hotlink_required": False,
        })
    return {"results": results, "total": len(results)}


_SEARCHERS = {
    "openverse": _search_openverse,
    "unsplash": _search_unsplash,
    "wikimedia": _search_wikimedia,
    "met": _search_met,
    "nasa": _search_nasa,
}


def _search_one(provider: str, query: str, page: int) -> dict:
    with httpx.Client(timeout=15, follow_redirects=True,
                      headers={"User-Agent": "Goks-DesignStudio/1.0 (licensed image search)"}) as client:
        return _SEARCHERS[provider](client, query, page)


def search_assets(query: str, provider: str = "openverse", page: int = 1) -> dict:
    """Search openly licensed commercial-use imagery from free and optional providers."""
    query = _clean_query(query)
    provider = (provider or "openverse").lower().strip()
    if provider in {"", "free", "all-free", "all_free"}:
        provider = "all"
    if provider not in PROVIDERS and provider != "all":
        raise ValueError("Choose Openverse, Wikimedia Commons, The Met, NASA, Unsplash or all free sources as the image source.")
    page = max(1, min(int(page or 1), 10))
    if provider == "unsplash" and not os.getenv("UNSPLASH_ACCESS_KEY", "").strip():
        return {
            "provider": "unsplash", "query": query, "results": [],
            "configured": False,
            "message": "Unsplash is not connected yet. Set UNSPLASH_ACCESS_KEY in the app environment, restart Goks, and search again. Openverse, Wikimedia Commons, The Met, NASA and local uploads work without this key.",
        }
    if provider == "all":
        results, warnings, counts, seen = [], [], {}, set()
        for source in FREE_PROVIDERS:
            try:
                payload = _search_one(source, query, page)
            except httpx.HTTPStatusError as exc:
                code = exc.response.status_code
                warnings.append(source + (" (rate limited)" if code == 429 else " (HTTP " + str(code) + ")"))
                counts[source] = 0
                continue
            except (httpx.HTTPError, ValueError):
                warnings.append(source + " (unavailable)")
                counts[source] = 0
                continue
            rows = payload.get("results") or []
            counts[source] = len(rows)
            if not rows and payload.get("message"):
                warnings.append(str(payload["message"]))
            for row in rows:
                key = str(row.get("src") or row.get("id") or "")
                if key and key in seen:
                    continue
                if key:
                    seen.add(key)
                results.append(row)
        response = {"provider": "all", "query": query, "results": results, "configured": True,
                    "total": len(results), "page": page, "sources": counts}
        if warnings:
            prefix = ("Some free sources had problems: " + "; ".join(warnings[:4]) + ". ") if warnings else ""
            response["message"] = prefix + (
                str(len(results)) + " image results came from the other free sources."
                if results else "No results came back from the free image sources. Check the network and try again."
            )
        return response
    try:
        payload = _search_one(provider, query, page)
        return {"provider": provider, "query": query, "configured": True, **payload}
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        if provider == "unsplash" and code in (401, 403):
            message = "Unsplash rejected the configured API key. Check UNSPLASH_ACCESS_KEY and the app's API status."
        elif code == 429:
            message = "The image provider rate limit has been reached. Wait before searching again."
        else:
            message = f"The image provider returned HTTP {code}."
        return {"provider": provider, "query": query, "results": [],
                "configured": provider != "unsplash" or bool(os.getenv("UNSPLASH_ACCESS_KEY")),
                "message": message}
    except (httpx.HTTPError, ValueError):
        return {"provider": provider, "query": query, "results": [],
                "message": "Image search is temporarily unavailable. Check the network and try again."}


def trigger_unsplash_insert(download_location: str) -> dict:
    key = os.getenv("UNSPLASH_ACCESS_KEY", "").strip()
    if not key:
        raise ValueError("Unsplash is not connected. Configure UNSPLASH_ACCESS_KEY first.")
    parsed = urlparse(download_location or "")
    if parsed.scheme != "https" or parsed.netloc != "api.unsplash.com" or not re.fullmatch(r"/photos/[A-Za-z0-9_-]{3,80}/download", parsed.path):
        raise ValueError("Invalid Unsplash download-location URL.")
    with httpx.Client(timeout=12, follow_redirects=True) as client:
        response = client.get(download_location, headers={"Authorization": f"Client-ID {key}"})
        response.raise_for_status()
        data = response.json()
    return {"ok": True, "photo_id": parsed.path.split("/")[2], "download_event": True, "url": data.get("url")}


def _manifest() -> list[dict]:
    _ensure()
    try:
        data = json.loads(MANIFEST.read_text("utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def list_local_assets() -> list[dict]:
    return [x for x in _manifest() if (Path(x.get("path", "")).is_file())]


def upload_asset(filename: str, mime_type: str, encoded: str, alt: str = "") -> dict:
    """Save a user-provided raster image into the active workspace."""
    filename = Path(filename or "image").name[:140]
    mime_type = (mime_type or "").split(";", 1)[0].strip().lower()
    if mime_type not in IMAGE_SIGNATURES:
        raise ValueError("Upload a JPEG, PNG, WebP, GIF or AVIF image. SVG and executable formats are not accepted.")
    if not isinstance(encoded, str) or len(encoded) > (MAX_ASSET_BYTES * 4 // 3) + 16:
        raise ValueError("Image is larger than the 15 MB upload limit.")
    try:
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError):
        raise ValueError("The uploaded image data is invalid.")
    if not data or len(data) > MAX_ASSET_BYTES:
        raise ValueError("Image is empty or larger than the 15 MB upload limit.")
    if not IMAGE_SIGNATURES[mime_type](data):
        raise ValueError("The file contents do not match the declared image type.")
    ext = mimetypes.guess_extension(mime_type) or ".img"
    if ext == ".jpe":
        ext = ".jpg"
    digest = hashlib.sha256(data).hexdigest()
    filename = re.sub(r"[^A-Za-z0-9._-]+", "-", Path(filename).stem).strip("-.")[:55] or "image"
    target_dir = Path(os.getenv("WORKSPACE", str(WORKSPACE_DEFAULT))).expanduser() / "design-assets"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{filename}-{digest[:10]}{ext}"
    target.write_bytes(data)
    asset = {
        "id": digest[:20], "name": filename, "filename": target.name, "path": str(target),
        "src": "/files/design-assets/" + target.name, "mime_type": mime_type,
        "size": len(data), "alt": " ".join((alt or filename).split())[:240],
        "provider": "local upload", "license": "User-provided", "created_at": int(time.time()),
    }
    rows = [x for x in _manifest() if x.get("id") != asset["id"]]
    rows.insert(0, asset)
    MANIFEST.write_text(json.dumps(rows[:500], indent=2), "utf-8")
    return asset


def _safe_link(value: str) -> str:
    value = str(value or "").strip()[:600]
    if not value:
        return ""
    if value.startswith(("#", "mailto:", "tel:")):
        return value if not re.search(r"[\r\n<>]", value) else ""
    if re.match(r"^https://", value, re.I):
        return _https_url(value)
    if re.fullmatch(r"(?:pages/)?[a-z0-9]+(?:-[a-z0-9]+)*\.html", value, re.I):
        return value
    return ""


def _safe_color(value, default: str) -> str:
    value = str(value or "").strip()
    return value if re.fullmatch(r"#[0-9a-fA-F]{6}", value) else default


_LOGO_MARKS = {
    "circle": '<circle cx="32" cy="32" r="30" fill="{bg}"/>',
    "rounded": '<rect x="2" y="2" width="60" height="60" rx="16" fill="{bg}"/>',
    "hexagon": '<path d="M32 2 58 17v30L32 62 6 47V17Z" fill="{bg}"/>',
}


def _logo_svg(node: dict, node_attr: str = "", style_attr: str = "") -> str:
    """Build a self-contained, scalable logo mark from validated node fields."""
    mark = node.get("logo_mark") if node.get("logo_mark") in _LOGO_MARKS else "circle"
    bg, fg = _safe_color(node.get("logo_bg"), "#123c42"), _safe_color(node.get("logo_fg"), "#a8edce")
    label = " ".join(str(node.get("alt") or node.get("text") or "Logo").split())[:120] or "Logo"
    text = " ".join(str(node.get("text") or "").split())[:12]
    size = 26 if len(text) <= 3 else (18 if len(text) <= 6 else 13)
    font = "Georgia, 'Times New Roman', serif" if mark != "none" else "system-ui, -apple-system, 'Segoe UI', sans-serif"
    body = _LOGO_MARKS[mark].format(bg=bg) if mark != "none" else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" '
            f'aria-label="{html.escape(label, quote=True)}"{node_attr}{style_attr} '
            f'style="display:block;width:100%;height:auto">{body}'
            f'<text x="32" y="34" text-anchor="middle" dominant-baseline="middle" '
            f'font-family="{font}" font-weight="700" font-size="{size}" fill="{fg}">{html.escape(text)}</text></svg>')


TEMPLATE_TEXT_TAGS = {
    "h1", "h2", "h3", "h4", "h5", "h6", "p", "a", "button", "li",
    "blockquote", "figcaption", "small", "dt", "dd", "label",
}
INLINE_TEXT_TAGS = {"em", "strong", "b", "i", "u", "span", "br", "small", "sup", "sub", "mark"}
BLOCKED_INLINE_TAGS = {"script", "style", "iframe", "object", "embed", "template", "svg", "math", "noscript"}
VOID_HTML_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}
MAX_TEMPLATE_EDIT_CHARS = 1200


class _InlineTextSanitizer(HTMLParser):
    """Keep safe inline formatting and drop attributes, markup and scripts."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.open_tags: list[str] = []
        self.blocked = 0

    def handle_starttag(self, tag, attrs):
        if tag in BLOCKED_INLINE_TAGS:
            self.blocked += 1
            return
        if self.blocked:
            return
        if tag == "br":
            self.parts.append("<br>")
        elif tag in INLINE_TEXT_TAGS:
            self.parts.append(f"<{tag}>")
            self.open_tags.append(tag)

    def handle_startendtag(self, tag, attrs):
        if tag in BLOCKED_INLINE_TAGS or self.blocked:
            return
        if tag == "br":
            self.parts.append("<br>")
        elif tag in INLINE_TEXT_TAGS:
            self.parts.append(f"<{tag}></{tag}>")

    def handle_endtag(self, tag):
        if tag in BLOCKED_INLINE_TAGS:
            if self.blocked:
                self.blocked -= 1
            return
        if self.blocked:
            return
        if tag in INLINE_TEXT_TAGS and tag != "br" and tag in self.open_tags:
            while self.open_tags:
                top = self.open_tags.pop()
                self.parts.append(f"</{top}>")
                if top == tag:
                    break

    def handle_data(self, data):
        if not self.blocked and data:
            self.parts.append(html.escape(data, quote=False))

    def result(self) -> str:
        while self.open_tags:
            self.parts.append(f"</{self.open_tags.pop()}>")
        return "".join(self.parts)


def _sanitize_inline_html(value: str) -> str:
    parser = _InlineTextSanitizer()
    parser.feed(str(value or "")[:MAX_TEMPLATE_EDIT_CHARS])
    parser.close()
    return parser.result()


class _TemplateSlotParser(HTMLParser):
    """Locate editable leaf text elements and their inner HTML offsets."""

    def __init__(self, source: str):
        super().__init__(convert_charrefs=True)
        self.source = source
        self.line_offsets = [0]
        for line in source.splitlines(keepends=True):
            self.line_offsets.append(self.line_offsets[-1] + len(line))
        self.root = {"tag": None, "children": [], "text": [], "candidate": False, "inner_start": 0, "inner_end": 0}
        self.stack = [self.root]
        self.candidates: list[dict] = []
        self.broken = False

    def _position(self) -> int:
        line, column = self.getpos()
        if 1 <= line <= len(self.line_offsets):
            return self.line_offsets[line - 1] + column
        return len(self.source)

    def handle_starttag(self, tag, attrs):
        node = {"tag": tag, "children": [], "text": [], "candidate": tag in TEMPLATE_TEXT_TAGS,
                "inner_start": 0, "inner_end": 0}
        self.stack[-1]["children"].append(node)
        if tag in VOID_HTML_TAGS:
            return
        node["inner_start"] = self._position() + len(self.get_starttag_text() or "")
        if node["candidate"]:
            self.candidates.append(node)
        self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = {"tag": tag, "children": [], "text": [], "candidate": False, "inner_start": 0, "inner_end": 0}
        self.stack[-1]["children"].append(node)

    def handle_endtag(self, tag):
        if len(self.stack) <= 1 or self.stack[-1]["tag"] != tag:
            self.broken = True
            for index in range(len(self.stack) - 1, 0, -1):
                if self.stack[index]["tag"] == tag:
                    del self.stack[index:]
                    return
            return
        node = self.stack.pop()
        if node["candidate"]:
            node["inner_end"] = self._position()

    def handle_data(self, data):
        self.stack[-1]["text"].append(data)


def _template_edit_slots(template_html: str) -> list[tuple[int, int]]:
    parser = _TemplateSlotParser(template_html)
    try:
        parser.feed(template_html)
        parser.close()
    except Exception:
        return []
    if parser.broken or len(parser.stack) != 1:
        return []

    def node_text(node):
        parts = list(node["text"])
        for child in node["children"]:
            parts.append(node_text(child))
        return "".join(parts)

    def has_candidate_descendant(node):
        for child in node["children"]:
            if child["candidate"] or has_candidate_descendant(child):
                return True
        return False

    def inline_only(node):
        """Editable text slots may only contain inline formatting, never controls or layout blocks."""
        for child in node["children"]:
            if child["tag"] not in INLINE_TEXT_TAGS or not inline_only(child):
                return False
        return True

    slots = []
    for node in parser.candidates:
        if has_candidate_descendant(node):
            continue
        if not inline_only(node):
            continue
        if not node_text(node).strip():
            continue
        slots.append((node["inner_start"], node["inner_end"]))
    return slots


def _apply_template_edits(template_html: str, edits) -> str:
    """Apply inline text edits to a template fragment without touching its other markup."""
    if not isinstance(edits, dict) or not edits:
        return template_html
    slots = _template_edit_slots(template_html)
    if not slots:
        return template_html
    replacements = []
    for index, (start, end) in enumerate(slots):
        key = str(index)
        if key in edits and isinstance(edits[key], str):
            replacements.append((start, end, _sanitize_inline_html(edits[key])))
    if not replacements:
        return template_html
    result = template_html
    for start, end, value in sorted(replacements, key=lambda item: item[0], reverse=True):
        result = result[:start] + value + result[end:]
    return result


def _safe_nodes(nodes) -> list[dict]:
    if not isinstance(nodes, list):
        return []
    if len(nodes) > 250:
        raise ValueError("A page can contain at most 250 design elements.")
    clean_nodes, seen_ids = [], set()
    for item in nodes:
        if not isinstance(item, dict):
            continue
        kind = item.get("type")
        if kind not in {"section", "heading", "paragraph", "button", "image", "product",
                        "template", "library_component", "shape", "divider", "logo"}:
            continue
        template_id = ""
        template_title = ""
        template_edits = {}
        library_component_id = ""
        if kind == "template":
            template_id = str(item.get("template_id") or "").strip().lower()
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", template_id):
                continue
            approved_template = design_lib.get_template(template_id)
            if not approved_template or approved_template.get("status") != "approved":
                continue
            template_title = " ".join(str(approved_template.get("title") or template_id).split())[:120]
            raw_edits = item.get("template_edits")
            if isinstance(raw_edits, dict):
                for key, value in raw_edits.items():
                    if len(template_edits) >= 200:
                        break
                    key = str(key)
                    if not re.fullmatch(r"\d{1,3}", key) or not isinstance(value, str):
                        continue
                    template_edits[key] = _sanitize_inline_html(value)
        if kind == "library_component":
            library_component_id = str(item.get("library_component_id") or item.get("component_id") or "").strip().lower()
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", library_component_id):
                continue
            approved_component = design_lib.get_component(library_component_id)
            if not approved_component or approved_component.get("status") != "approved":
                continue
        styles = item.get("styles") if isinstance(item.get("styles"), dict) else {}
        safe_styles = {}
        for key, value in styles.items():
            if key not in ALLOWED_STYLE_KEYS or not isinstance(value, (str, int, float)):
                continue
            value = str(value).strip()[:80]
            if re.search(r"[;{}]|url\s*\(|expression|javascript|<|>", value, re.I):
                continue
            safe_styles[key] = value
        responsive = {}
        raw_responsive = item.get("responsive") if isinstance(item.get("responsive"), dict) else {}
        for breakpoint in ("tablet", "mobile"):
            source = raw_responsive.get(breakpoint)
            if not isinstance(source, dict):
                continue
            responsive_styles = {}
            for key, value in source.items():
                if key not in ALLOWED_STYLE_KEYS or not isinstance(value, (str, int, float)):
                    continue
                value = str(value).strip()[:80]
                if re.search(r"[;{}]|url\s*\(|expression|javascript|<|>", value, re.I):
                    continue
                responsive_styles[key] = value
            if responsive_styles:
                responsive[breakpoint] = responsive_styles
        requested_id = str(item.get("id") or "")
        node_id = requested_id if re.fullmatch(r"[A-Za-z0-9_-]{8,64}", requested_id) and requested_id not in seen_ids else uuid.uuid4().hex
        seen_ids.add(node_id)
        node = {
            "id": node_id,
            "type": kind, "text": str(item.get("text") or "")[:1200],
            "src": str(item.get("src") or "")[:3000], "alt": str(item.get("alt") or "")[:240],
            "styles": safe_styles, "responsive": responsive,
            "href": _safe_link(item.get("href") or ""),
            "shape_kind": item.get("shape_kind") if item.get("shape_kind") in {"rectangle", "ellipse"} else "rectangle",
            "logo_mark": item.get("logo_mark") if item.get("logo_mark") in {"circle", "rounded", "hexagon", "none"} else "circle",
            "logo_bg": _safe_color(item.get("logo_bg"), "#123c42"),
            "logo_fg": _safe_color(item.get("logo_fg"), "#a8edce"),
            "attribution": str(item.get("attribution") or "")[:800],
            "source_url": _https_url(item.get("source_url") or ""),
            "creator_url": _https_url(item.get("creator_url") or ""),
            "provider": str(item.get("provider") or "")[:40],
            "creator": str(item.get("creator") or "")[:160],
            "license": str(item.get("license") or "")[:80],
            "license_url": _https_url(item.get("license_url") or ""),
            "parent_id": str(item.get("parent_id") or "")[:64] or None,
            "component_id": str(item.get("component_id") or "")[:48],
            "component_name": " ".join(str(item.get("component_name") or "").split())[:80],
            "template_id": template_id,
            "template_title": template_title,
            "library_component_id": library_component_id,
            "library_component_title": (" ".join(str(design_lib.get_component(library_component_id).get("title") or library_component_id).split())[:120] if library_component_id else ""),
        }
        if kind == "template":
            node["template_edits"] = template_edits
        local_src = node["src"].startswith("/files/design-assets/") and ".." not in Path(node["src"]).parts and "\\" not in node["src"]
        if node["src"] and not (_https_url(node["src"]) or local_src):
            node["src"] = ""
        clean_nodes.append(node)

    by_id = {node["id"]: node for node in clean_nodes}
    for node in clean_nodes:
        parent_id = node["parent_id"]
        parent = by_id.get(parent_id or "")
        if parent is None or parent["type"] != "section" or parent_id == node["id"]:
            node["parent_id"] = None
    for node in clean_nodes:
        visited = {node["id"]}
        parent_id = node["parent_id"]
        depth = 0
        while parent_id:
            if parent_id in visited or depth >= 20:
                node["parent_id"] = None
                break
            visited.add(parent_id)
            parent = by_id.get(parent_id)
            parent_id = parent["parent_id"] if parent else None
            depth += 1
    return clean_nodes


def _page_slug(value: str, fallback: str = "page") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-")[:48]
    return slug or fallback


def _safe_document(data: dict) -> dict:
    if not isinstance(data, dict):
        raise ValueError("Design document must be an object.")
    title = " ".join(str(data.get("title") or "Untitled design").split())[:100] or "Untitled design"
    clean_nodes = _safe_nodes(data.get("nodes"))
    theme = data.get("theme") if data.get("theme") in ("light", "dark") else "light"
    doc_id = str(data.get("id") or uuid.uuid4().hex)
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", doc_id):
        doc_id = uuid.uuid4().hex

    pages = []
    raw_pages = data.get("pages") if isinstance(data.get("pages"), list) else []
    if len(raw_pages) > 20:
        raise ValueError("A website design can contain at most 20 pages.")
    if raw_pages:
        seen_page_ids, seen_slugs = set(), set()
        total_elements = 0
        for index, item in enumerate(raw_pages):
            if not isinstance(item, dict):
                continue
            page_title = " ".join(str(item.get("title") or ("Page " + str(index + 1))).split())[:80]
            page_id = str(item.get("id") or uuid.uuid4().hex)
            if not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", page_id) or page_id in seen_page_ids:
                page_id = uuid.uuid4().hex
            seen_page_ids.add(page_id)
            slug = "index" if index == 0 else _page_slug(item.get("slug") or page_title, "page-" + str(index + 1))
            base_slug, suffix = slug, 2
            while slug in seen_slugs:
                slug = base_slug + "-" + str(suffix)
                suffix += 1
            seen_slugs.add(slug)
            page_nodes = _safe_nodes(item.get("nodes"))
            raw_source = item.get("source") if isinstance(item.get("source"), dict) else {}
            page_source = {
                "html": str(raw_source.get("html") or "")[:700_000],
                "css": str(raw_source.get("css") or "")[:250_000],
                "js": str(raw_source.get("js") or "")[:250_000],
            }
            if not any(page_source.values()):
                page_source = {}
            total_elements += len(page_nodes)
            if total_elements > 1000:
                raise ValueError("A website design can contain at most 1,000 elements across all pages.")
            pages.append({"id": page_id, "title": page_title, "slug": slug, "nodes": page_nodes, "source": page_source})
        if not pages:
            pages = [{"id": uuid.uuid4().hex, "title": "Home", "slug": "index", "nodes": clean_nodes}]
    else:
        pages = [{"id": uuid.uuid4().hex, "title": "Home", "slug": "index", "nodes": clean_nodes}]

    active_page_id = str(data.get("active_page_id") or "")
    active_page = next((page for page in pages if page["id"] == active_page_id), pages[0])
    active_page_id = active_page["id"]
    clean_nodes = active_page["nodes"]
    return {
        "id": doc_id, "title": title, "updated_at": int(time.time()), "theme": theme,
        "nodes": clean_nodes, "pages": pages, "active_page_id": active_page_id,
    }

def _component_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", (name or "").lower()).strip("-")[:48]


def save_component(name: str, title: str, nodes: list) -> dict:
    _ensure()
    slug = _component_slug(name)
    if not slug:
        raise ValueError("A reusable component needs a name.")
    if not isinstance(nodes, list) or not nodes or len(nodes) > 100:
        raise ValueError("Select between 1 and 100 elements to save as a component.")
    safe = _safe_document({"id": uuid.uuid4().hex, "title": title or name, "nodes": nodes})
    roots = [node for node in safe["nodes"] if not node["parent_id"]]
    if not roots:
        raise ValueError("A reusable component needs at least one root element.")
    record = {"id": slug, "name": slug, "title": safe["title"], "nodes": safe["nodes"],
              "updated_at": int(time.time()), "version": 1}
    path = COMPONENTS / f"{slug}.json"
    if path.is_file():
        try:
            previous = json.loads(path.read_text("utf-8"))
            record["version"] = int(previous.get("version", 1)) + 1
        except (OSError, ValueError, TypeError):
            pass
    path.write_text(json.dumps(record, indent=2), "utf-8")
    return {"id": slug, "name": slug, "title": record["title"], "elements": len(record["nodes"]),
            "updated_at": record["updated_at"], "version": record["version"]}


def list_components() -> list[dict]:
    _ensure()
    results = []
    for path in sorted(COMPONENTS.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True):
        try:
            item = json.loads(path.read_text("utf-8"))
            results.append({"id": item.get("id", path.stem), "name": item.get("name", path.stem),
                            "title": item.get("title", path.stem), "elements": len(item.get("nodes", [])),
                            "updated_at": item.get("updated_at", 0), "version": item.get("version", 1)})
        except (OSError, ValueError):
            continue
    return results[:100]


def get_component(name: str) -> dict | None:
    slug = _component_slug(name)
    if not slug:
        return None
    try:
        item = json.loads((COMPONENTS / f"{slug}.json").read_text("utf-8"))
        safe = _safe_document({"id": uuid.uuid4().hex, "title": item.get("title", slug), "nodes": item.get("nodes", [])})
        return {"id": slug, "name": slug, "title": safe["title"], "nodes": safe["nodes"],
                "version": item.get("version", 1)}
    except (OSError, ValueError):
        return None


def _component_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", (name or "").lower()).strip("-")[:48]


def save_component(name: str, title: str, nodes: list) -> dict:
    _ensure()
    slug = _component_slug(name)
    if not slug:
        raise ValueError("A reusable component needs a name.")
    if not isinstance(nodes, list) or not nodes or len(nodes) > 100:
        raise ValueError("Select between 1 and 100 elements to save as a component.")
    safe = _safe_document({"id": uuid.uuid4().hex, "title": title or name, "nodes": nodes})
    roots = [node for node in safe["nodes"] if not node["parent_id"]]
    if not roots:
        raise ValueError("A reusable component needs at least one root element.")
    record = {"id": slug, "name": slug, "title": safe["title"], "nodes": safe["nodes"],
              "updated_at": int(time.time()), "version": 1}
    path = COMPONENTS / f"{slug}.json"
    if path.is_file():
        try:
            previous = json.loads(path.read_text("utf-8"))
            record["version"] = int(previous.get("version", 1)) + 1
        except (OSError, ValueError, TypeError):
            pass
    path.write_text(json.dumps(record, indent=2), "utf-8")
    return {"id": slug, "name": slug, "title": record["title"], "elements": len(record["nodes"]),
            "updated_at": record["updated_at"], "version": record["version"]}


def list_components() -> list[dict]:
    _ensure()
    results = []
    for path in sorted(COMPONENTS.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True):
        try:
            item = json.loads(path.read_text("utf-8"))
            results.append({"id": item.get("id", path.stem), "name": item.get("name", path.stem),
                            "title": item.get("title", path.stem), "elements": len(item.get("nodes", [])),
                            "updated_at": item.get("updated_at", 0), "version": item.get("version", 1)})
        except (OSError, ValueError):
            continue
    return results[:100]


def get_component(name: str) -> dict | None:
    slug = _component_slug(name)
    if not slug:
        return None
    try:
        item = json.loads((COMPONENTS / f"{slug}.json").read_text("utf-8"))
        safe = _safe_document({"id": uuid.uuid4().hex, "title": item.get("title", slug), "nodes": item.get("nodes", [])})
        return {"id": slug, "name": slug, "title": safe["title"], "nodes": safe["nodes"],
                "version": item.get("version", 1)}
    except (OSError, ValueError):
        return None


def save_document(data: dict) -> dict:
    _ensure()
    doc = _safe_document(data)
    (DOCS / f"{doc['id']}.json").write_text(json.dumps(doc, indent=2), "utf-8")
    return doc


def list_documents() -> list[dict]:
    _ensure()
    items = []
    for path in sorted(DOCS.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:50]:
        try:
            doc = json.loads(path.read_text("utf-8"))
            pages = doc.get("pages") if isinstance(doc.get("pages"), list) else []
            all_nodes = [node for page in pages for node in (page.get("nodes") or []) if isinstance(node, dict)]
            items.append({"id": doc.get("id"), "title": doc.get("title"), "updated_at": doc.get("updated_at"),
                          "elements": len(all_nodes) if pages else len(doc.get("nodes", [])),
                          "pages": len(pages) if pages else 1})
        except (OSError, ValueError):
            continue
    return items


def get_document(doc_id: str) -> dict | None:
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", doc_id or ""):
        return None
    try:
        return _safe_document(json.loads((DOCS / f"{doc_id}.json").read_text("utf-8")))
    except (OSError, ValueError):
        return None


def _css(styles: dict, *, responsive=False) -> str:
    declarations = []
    for key, value in styles.items():
        if key in ALLOWED_STYLE_KEYS:
            prop = re.sub('[A-Z]', lambda m: '-' + m.group().lower(), key)
            # Breakpoint rules must override the inline desktop styles.
            declarations.append(f"{prop}: {value}" + (' !important' if responsive else ''))
    return ';'.join(declarations)


def _responsive_css(doc: dict) -> str:
    """Compile only validated tablet/mobile overrides into scoped media queries."""
    rules = []
    pages = doc.get("pages") or [{"nodes": doc.get("nodes", [])}]
    for page in pages:
        for node in page.get("nodes", []):
            responsive = node.get("responsive") or {}
            selector = (f'[data-goks-style-id="{node["id"]}"]'
                        if node.get("type") in {"image", "product"}
                        else f'[data-goks-node-id="{node["id"]}"]')
            for breakpoint, query in (("tablet", "(min-width: 641px) and (max-width: 1023px)"),
                                      ("mobile", "(max-width: 640px)")):
                css = _css(responsive.get(breakpoint) or {}, responsive=True)
                if css:
                    rules.append(f"@media {query} {{{selector} {{{css}}}}}")
    return "\n".join(rules)


def _page_navigation_html(pages: list[dict], current_slug: str) -> str:
    if len(pages) < 2:
        return ""
    items = []
    for page in pages:
        slug = page["slug"]
        if current_slug == "index":
            href = "index.html" if slug == "index" else "pages/" + slug + ".html"
        else:
            href = "../index.html" if slug == "index" else slug + ".html"
        current = ' aria-current="page"' if slug == current_slug else ""
        items.append(f'<a href="{html.escape(href, quote=True)}"{current}>{html.escape(page["title"])}</a>')
    return '<nav class="studio-site-nav" aria-label="Main navigation">' + "".join(items) + "</nav>"


def _inject_page_navigation(page_html: str, pages: list[dict], current_slug: str) -> str:
    navigation = _page_navigation_html(pages, current_slug)
    if not navigation:
        return page_html
    return re.sub(r"(<body[^>]*>)", lambda match: match.group(1) + navigation, page_html, count=1, flags=re.I)


def _library_stylesheet(doc: dict) -> str:
    """Return CSS only for approved first-party templates referenced by the document."""
    styles = []
    page_records = doc.get("pages") if isinstance(doc.get("pages"), list) else []
    nodes = [node for page in page_records for node in (page.get("nodes") or [])] if page_records else doc.get("nodes", [])
    for node in nodes:
        if node.get("type") == "template":
            template = design_lib.get_template(node.get("template_id", ""))
            if not template or template.get("status") != "approved":
                continue
            preset = template.get("themePreset", "")
            styles.extend((design_lib.tokens_css(), design_lib.preset_css(preset, doc.get("theme", "light")),
                           design_lib.BASE_CSS, str(template.get("css", ""))))
        elif node.get("type") == "library_component":
            component = design_lib.get_component(node.get("library_component_id", ""))
            if not component or component.get("status") != "approved":
                continue
            styles.extend((design_lib.tokens_css(), design_lib.BASE_CSS, str(component.get("css", ""))))
    return "\n".join(dict.fromkeys(style for style in styles if style))


def _children_by_parent(doc: dict) -> dict:
    children = {}
    for node in doc["nodes"]:
        children.setdefault(node.get("parent_id"), []).append(node)
    return children


def _html_credit(node: dict) -> str:
    if node["provider"] == "unsplash" and node["creator_url"] and node["source_url"]:
        return (f'<figcaption>Photo by <a href="{html.escape(node["creator_url"], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(node["creator"] or "the photographer")}</a> '
                f'on <a href="{html.escape(node["source_url"], quote=True)}" target="_blank" rel="noopener noreferrer">Unsplash</a></figcaption>')
    if node["provider"] == "openverse" or node["attribution"]:
        credit_text = node["attribution"] or ("Image: " + (node["alt"] or "Untitled") + " by " + (node["creator"] or "Creator not identified"))
        source_link = (f' <a href="{html.escape(node["source_url"], quote=True)}" target="_blank" rel="noopener noreferrer">View source</a>' if node["source_url"] else "")
        license_link = (f' · <a href="{html.escape(node["license_url"], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(node["license"])}</a>' if node["license_url"] else "")
        return f'<figcaption>{html.escape(credit_text)}{source_link}{license_link}</figcaption>'
    return ""


def _html_node(node: dict, children: dict, local_assets: bool = False) -> str:
    kind = node["type"]
    style = _css(node["styles"])
    style_attr = f' style="{html.escape(style, quote=True)}"' if style else ""
    node_attr = f' data-goks-node-id="{html.escape(node["id"], quote=True)}"'
    style_id_attr = f' data-goks-style-id="{html.escape(node["id"], quote=True)}"'
    nested = "".join(_html_node(child, children, local_assets) for child in children.get(node["id"], []))
    src = node["src"]
    if local_assets and src.startswith("/files/design-assets/"):
        src = "assets/" + Path(src).name
    if kind == "template":
        template = design_lib.get_template(node.get("template_id", ""))
        if not template or template.get("status") != "approved":
            return ""
        body = _apply_template_edits(str(template.get("html", "")), node.get("template_edits"))
        return '<div class="studio-library-template"' + node_attr + style_attr + '>' + body + "</div>"
    if kind == "library_component":
        component = design_lib.get_component(node.get("library_component_id", ""))
        if not component or component.get("status") != "approved":
            return ""
        return '<div class="studio-library-component"' + node_attr + style_attr + '>' + str(component.get("html", "")) + "</div>"
    if kind == "heading":
        return f'<h1 class="studio-heading"{node_attr}{style_attr}>{html.escape(node["text"])}</h1>'
    if kind == "paragraph":
        return f'<p class="studio-copy"{node_attr}{style_attr}>{html.escape(node["text"])}</p>'
    if kind == "button":
        href = html.escape(node.get("href") or "#", quote=True)
        return f'<a class="studio-button" href="{href}" role="button"{node_attr}{style_attr}>{html.escape(node["text"] or "Learn more")}</a>'
    if kind == "image":
        image = (f'<img src="{html.escape(src, quote=True)}" alt="{html.escape(node["alt"], quote=True)}"{style_id_attr}{style_attr}>'
                 if src else f'<div class="studio-image-empty">{html.escape(node["alt"] or "Add an image from the library")}</div>')
        return f'<figure class="studio-image"{node_attr}>{image}{_html_credit(node)}</figure>'
    if kind == "product":
        image = (f'<img src="{html.escape(src, quote=True)}" alt="{html.escape(node["alt"], quote=True)}"{style_id_attr}{style_attr}>'
                 if src else f'<div class="studio-product-image">{html.escape(node["text"] or "Product image")}</div>')
        return f'<article class="studio-product"{node_attr}><figure>{image}{_html_credit(node)}</figure><h2>{html.escape(node["alt"] or "Product name")}</h2><p>Product details and price</p></article>'
    if kind == "section":
        label = f'<h2 class="studio-section-label">{html.escape(node["text"])}</h2>' if node["text"] else ""
        return f'<section class="studio-section"{node_attr}{style_attr}>{label}{nested}</section>'
    if kind == "shape":
        shape_class = "studio-shape studio-shape-" + node.get("shape_kind", "rectangle")
        return f'<div class="{shape_class}" aria-hidden="true"{node_attr}{style_attr}></div>'
    if kind == "divider":
        return f'<hr class="studio-divider"{node_attr}{style_attr}>'
    if kind == "logo":
        return f'<div class="studio-logo"{node_attr}{style_attr}>{_logo_svg(node)}</div>'
    return ""


def _website_base_stylesheet() -> str:
    """Shared navigation and visual primitive styles used by canvas and exports."""
    return (
        ".studio-site-nav{display:flex;align-items:center;justify-content:flex-end;"
        "gap:clamp(12px,3vw,28px);flex-wrap:wrap;padding:12px 0 22px;margin:0 0 18px;"
        "border-bottom:1px solid #e5e9eb}"
        ".studio-site-nav a,.studio-site-nav button{color:#42525a;text-decoration:none;"
        "padding:5px 8px;border:0;background:transparent;font:inherit;cursor:pointer}"
        ".studio-site-nav a[aria-current=page],.studio-site-nav button[aria-current=page]{"
        "color:#1d6f96;border-bottom:2px solid #1d6f96}"
        ".studio-logo{display:block;min-width:0}"
        ".studio-shape{width:160px;height:100px;min-width:20px;min-height:20px;"
        "background:#b6c7ce;border-radius:8px}"
        ".studio-shape-ellipse{border-radius:50%}"
        ".studio-divider{width:100%;height:1px;border:0;border-top:1px solid #cbd5d9;margin:18px 0}"
    )


def render_document(doc: dict) -> tuple[str, str]:
    """Render an editable design as semantic, nested HTML and responsive CSS."""
    doc = _safe_document(doc)
    children = _children_by_parent(doc)
    markup = "\n".join(_html_node(node, children) for node in children.get(None, []))
    title = html.escape(doc["title"])
    wrapper_tag = "div" if any(node["type"] == "template" for node in doc["nodes"]) else "main"
    wrapper_class = "studio-page studio-page-library" if wrapper_tag == "div" else "studio-page"
    page = f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><link rel="stylesheet" href="styles.css"></head><body><{wrapper_tag} class="{wrapper_class}">\n{markup}\n</{wrapper_tag}></body></html>'
    css = """*{box-sizing:border-box}body{margin:0;background:#f7f8fa;color:#17232b;font:16px/1.55 Inter,system-ui,sans-serif}.studio-page{width:min(1120px,100% - 32px);margin:0 auto;padding:48px 0}.studio-page-library{width:100%;max-width:100%;margin:0;padding:0}.studio-heading{font-size:clamp(2rem,5vw,4.25rem);line-height:1.04;letter-spacing:-.04em;margin:0 0 18px}.studio-copy{max-width:65ch;color:#56636b;margin:0 0 24px}.studio-button{display:inline-flex;align-items:center;min-height:46px;padding:0 20px;border-radius:999px;background:#17232b;color:#fff;text-decoration:none;font-weight:650}.studio-image{margin:24px 0}.studio-image img{display:block;width:100%;max-height:680px;object-fit:cover;border-radius:16px}.studio-image figcaption,.studio-product figcaption{margin-top:7px;color:#68757d;font-size:12px}.studio-product{display:inline-block;vertical-align:top;width:min(260px,100%);margin:8px;padding:12px;border:1px solid #dce2e5;border-radius:14px;background:#fff}.studio-product figure{margin:0}.studio-product img{display:block;width:100%;height:190px;object-fit:cover;border-radius:10px}.studio-product h2{font-size:17px;margin:12px 0 4px}.studio-product p{font-size:13px;color:#68757d;margin:0}.studio-product-image,.studio-image-empty{display:grid;place-items:center;min-height:180px;padding:18px;text-align:center;background:#edf1f2;border-radius:10px;color:#56636b}.studio-section{padding:32px;border-radius:18px;background:#edf1f2;margin:12px 0}.studio-section-label{font-size:1.25rem;margin:0 0 18px}@media(max-width:640px){.studio-page{padding:24px 0}.studio-product{width:calc(50% - 20px);margin:5px}.studio-section{padding:22px}}"""
    css += "\n" + _website_base_stylesheet() + "\n" + _library_stylesheet(doc) + "\n" + _responsive_css(doc)
    return page, css


def _react_node(node: dict, children: dict, indent: int = 2) -> str:
    pad = " " * indent
    style = json.dumps(node["styles"], ensure_ascii=True) if node["styles"] else "{}"
    text_value = "{" + json.dumps(node["text"] or "", ensure_ascii=True) + "}"
    node_id = json.dumps(node["id"], ensure_ascii=True)
    if node["type"] == "template":
        template = design_lib.get_template(node.get("template_id", ""))
        if not template or template.get("status") != "approved":
            return ""
        body = _apply_template_edits(str(template.get("html", "")), node.get("template_edits"))
        return (pad + '<div className="studio-library-template" data-goks-node-id={' + node_id +
                '} style={' + style + '} dangerouslySetInnerHTML={{__html: ' +
                json.dumps(body, ensure_ascii=True) + "}} />")
    if node["type"] == "library_component":
        component = design_lib.get_component(node.get("library_component_id", ""))
        if not component or component.get("status") != "approved":
            return ""
        return (pad + '<div className="studio-library-component" data-goks-node-id={' + node_id +
                '} style={' + style + '} dangerouslySetInnerHTML={{__html: ' +
                json.dumps(str(component.get("html", "")), ensure_ascii=True) + "}} />")
    if node["type"] == "heading":
        return f'{pad}<h1 className="studio-heading" data-goks-node-id={{{node_id}}} style={{{style}}}>{text_value}</h1>'
    if node["type"] == "paragraph":
        return f'{pad}<p className="studio-copy" data-goks-node-id={{{node_id}}} style={{{style}}}>{text_value}</p>'
    if node["type"] == "button":
        href = json.dumps(node.get("href") or "#", ensure_ascii=True)
        return f'{pad}<a className="studio-button" data-goks-node-id={{{node_id}}} href={{{href}}} role="button" style={{{style}}}>{{{json.dumps(node["text"] or "Learn more", ensure_ascii=True)}}}</a>'
    if node["type"] in ("image", "product"):
        src = node["src"]
        if src.startswith("/files/design-assets/"):
            src = "/assets/" + Path(src).name
        media_props = (
            f'nodeId={{{node_id}}} src={{{json.dumps(src, ensure_ascii=True)}}} '
            f'alt={{{json.dumps(node["alt"], ensure_ascii=True)}}} '
            f'provider={{{json.dumps(node["provider"], ensure_ascii=True)}}} '
            f'creator={{{json.dumps(node["creator"], ensure_ascii=True)}}} '
            f'creatorUrl={{{json.dumps(node["creator_url"], ensure_ascii=True)}}} '
            f'sourceUrl={{{json.dumps(node["source_url"], ensure_ascii=True)}}} '
            f'license={{{json.dumps(node["license"], ensure_ascii=True)}}} '
            f'licenseUrl={{{json.dumps(node["license_url"], ensure_ascii=True)}}} '
            f'attribution={{{json.dumps(node["attribution"], ensure_ascii=True)}}}'
        )
        if node["type"] == "product":
            return (f'{pad}<ProductCard {media_props} name={{{json.dumps(node["alt"] or "Product name", ensure_ascii=True)}}} '
                    f'text={{{json.dumps(node["text"], ensure_ascii=True)}}} style={{{style}}} />')
        return f'{pad}<ImageBlock {media_props} style={{{style}}} />'
    if node["type"] == "shape":
        shape = "ellipse" if node.get("shape_kind") == "ellipse" else "rectangle"
        return f'{pad}<div className="studio-shape studio-shape-{shape}" data-goks-node-id={{{node_id}}} style={{{style}}} aria-hidden="true" />'
    if node["type"] == "divider":
        return f'{pad}<hr className="studio-divider" data-goks-node-id={{{node_id}}} style={{{style}}} />'
    if node["type"] == "logo":
        return (pad + '<span className="studio-logo" data-goks-node-id={' + node_id +
                '} style={' + style + '} dangerouslySetInnerHTML={{__html: ' +
                json.dumps(_logo_svg(node), ensure_ascii=True) + "}} />")
    if node["type"] == "section":
        label = f'\n{pad}  <h2 className="studio-section-label">{text_value}</h2>' if node["text"] else ""
        nested = "".join("\n" + _react_node(child, children, indent + 2) for child in children.get(node["id"], []))
        closing_pad = "\n" + pad if nested or label else ""
        return f'{pad}<SectionBlock nodeId={{{node_id}}} style={{{style}}}>{label}{nested}{closing_pad}</SectionBlock>'
    return ""


def export_react_document(data: dict) -> bytes:
    """Export an editable React/Vite website with all pages, navigation and assets."""
    doc = _safe_document(data)
    pages = doc.get("pages") or [{"id": uuid.uuid4().hex, "title": doc["title"], "slug": "index", "nodes": doc["nodes"]}]
    page_entries = []
    responsive_rules = []
    page_styles = []
    for page in pages:
        page_doc = {**doc, "nodes": page["nodes"], "pages": [page]}
        children = _children_by_parent(page_doc)
        rendered = "\n".join(_react_node(node, children, 6) for node in children.get(None, []))
        wrapper_tag = "div" if any(node["type"] == "template" for node in page["nodes"]) else "main"
        wrapper_class = "studio-page studio-page-library" if wrapper_tag == "div" else "studio-page"
        content = f'<{wrapper_tag} className="{wrapper_class}">\n{rendered}\n      </{wrapper_tag}>'
        page_entries.append(
            "{ id: " + json.dumps(page["id"]) + ", title: " + json.dumps(page["title"]) +
            ", content: (\n      " + content + "\n    ) }"
        )
        page_styles.append(_library_stylesheet(page_doc))
        for node in page["nodes"]:
            for breakpoint, query in (("tablet", "(min-width: 641px) and (max-width: 1023px)"),
                                      ("mobile", "(max-width: 640px)")):
                css = _css(node.get("responsive", {}).get(breakpoint, {}), responsive=True)
                if css:
                    selector = (f'[data-goks-style-id="{node["id"]}"]'
                                if node["type"] in {"image", "product"}
                                else f'[data-goks-node-id="{node["id"]}"]')
                    responsive_rules.append(f'@media {query} {{{selector} {{{css}}}}}')
    nav_state = (
        'import { useState } from "react";\n'
        'const websitePages = [\n  ' + ",\n  ".join(page_entries) + "\n];\n"
    )
    app = (
        'import { ImageBlock, ProductCard, SectionBlock } from "./components/DesignBlocks.jsx";\n'
        + nav_state
        + 'export default function App() {\n'
        + '  const [activePageId, setActivePageId] = useState(websitePages[0]?.id);\n'
        + '  const activePage = websitePages.find((page) => page.id === activePageId) || websitePages[0];\n'
        + '  return (\n'
        + '    <>\n'
        + '      {websitePages.length > 1 ? <nav className="studio-site-nav" aria-label="Main navigation">\n'
        + '        {websitePages.map((page) => <button key={page.id} type="button" aria-current={page.id === activePage.id ? "page" : undefined} onClick={() => setActivePageId(page.id)}>{page.title}</button>)}\n'
        + '      </nav> : null}\n'
        + '      {activePage?.content}\n'
        + '    </>\n'
        + '  );\n'
        + '}\n'
    )
    blocks = """import React from "react";

function MediaCredit({ provider, creator, creatorUrl, sourceUrl, license, licenseUrl, attribution }) {
  if (provider === "unsplash" && creatorUrl && sourceUrl) {
    return <figcaption>Photo by <a href={creatorUrl} target="_blank" rel="noreferrer">{creator || "the photographer"}</a> on <a href={sourceUrl} target="_blank" rel="noreferrer">Unsplash</a></figcaption>;
  }
  if (attribution || provider === "openverse") {
    return <figcaption>{attribution || ("Image by " + (creator || "Creator not identified"))} {sourceUrl ? <a href={sourceUrl} target="_blank" rel="noreferrer">Source</a> : null} {licenseUrl ? <a href={licenseUrl} target="_blank" rel="noreferrer">{license || "Licence"}</a> : null}</figcaption>;
  }
  return null;
}

export function ImageBlock({ nodeId, ...props }) {
  return <figure className="studio-image" data-goks-node-id={nodeId}>
    {props.src ? <img data-goks-style-id={nodeId} src={props.src} alt={props.alt || ""} style={props.style} /> : <div className="studio-image-empty">Add an image from the library</div>}
    <MediaCredit {...props} />
  </figure>;
}

export function ProductCard({ nodeId, name, text, style, ...media }) {
  return <article className="studio-product" data-goks-node-id={nodeId}>
    <figure>
      {media.src ? <img data-goks-style-id={nodeId} src={media.src} alt={media.alt || name} style={style} /> : <div className="studio-product-image" data-goks-style-id={nodeId} style={style}>{text || "Product image"}</div>}
      <MediaCredit {...media} />
    </figure>
    <h2>{name}</h2>
    <p>Product details and price</p>
  </article>;
}

export function SectionBlock({ nodeId, children, style }) {
  return <section className="studio-section" data-goks-node-id={nodeId} style={style}>{children}</section>;
}
"""
    styles = """*{box-sizing:border-box}body{margin:0;background:#f7f8fa;color:#17232b;font:16px/1.55 Inter,system-ui,sans-serif}.studio-page{width:min(1120px,100% - 32px);margin:0 auto;padding:48px 0}.studio-page-library{width:100%;max-width:100%;margin:0;padding:0}.studio-heading{font-size:clamp(2rem,5vw,4.25rem);line-height:1.04;letter-spacing:-.04em;margin:0 0 18px}.studio-copy{max-width:65ch;color:#56636b;margin:0 0 24px}.studio-button{display:inline-flex;align-items:center;min-height:46px;padding:0 20px;border-radius:999px;background:#17232b;color:#fff;text-decoration:none;font-weight:650}.studio-image{margin:24px 0}.studio-image img{display:block;width:100%;max-height:680px;object-fit:cover;border-radius:16px}.studio-image figcaption,.studio-product figcaption{margin-top:7px;color:#68757d;font-size:12px}.studio-product{display:inline-block;vertical-align:top;width:min(260px,100%);margin:8px;padding:12px;border:1px solid #dce2e5;border-radius:14px;background:#fff}.studio-product figure{margin:0}.studio-product img{display:block;width:100%;height:190px;object-fit:cover;border-radius:10px}.studio-product h2{font-size:17px;margin:12px 0 4px}.studio-product p{font-size:13px;color:#68757d;margin:0}.studio-product-image,.studio-image-empty{display:grid;place-items:center;min-height:180px;padding:18px;text-align:center;background:#edf1f2;border-radius:10px;color:#56636b}.studio-section{padding:32px;border-radius:18px;background:#edf1f2;margin:12px 0}.studio-section-label{font-size:1.25rem;margin:0 0 18px}.studio-site-nav{display:flex;align-items:center;justify-content:flex-end;gap:16px;flex-wrap:wrap;padding:12px 0 22px}.studio-site-nav button{border:0;background:transparent;color:#42525a;font:inherit;cursor:pointer;padding:6px 8px}.studio-site-nav button[aria-current=page]{color:#1d6f96;border-bottom:2px solid #1d6f96}.studio-shape{width:160px;height:100px;background:#b6c7ce;border-radius:8px}.studio-shape-ellipse{border-radius:50%}.studio-divider{width:100%;border:0;border-top:1px solid #cbd5d9;margin:18px 0}@media(max-width:640px){.studio-page{padding:24px 0}.studio-product{width:calc(50% - 20px);margin:5px}.studio-section{padding:22px}}"""
    styles += "\n" + "\n".join(dict.fromkeys(style for style in page_styles if style)) + "\n" + "\n".join(responsive_rules)
    main_js = """import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./styles.css";

createRoot(document.getElementById("root")).render(
  <React.StrictMode><App /></React.StrictMode>
);
"""
    package = {
        "name": re.sub(r"[^a-z0-9-]+", "-", doc["title"].lower()).strip("-")[:48] or "goks-design",
        "private": True, "version": "1.0.0", "type": "module",
        "description": str(doc["title"])[:120], "author": "Goks Design Export",
        "main": "electron-main.cjs",
        "scripts": {
            "dev": "vite", "build": "vite build", "preview": "vite preview",
            "desktop": "electron .", "desktop:dist": "npm run build && electron-builder",
        },
        "dependencies": {"react": "19.3.1", "react-dom": "19.3.1"},
        "devDependencies": {
            "@vitejs/plugin-react": "6.3.1", "vite": "8.4.5",
            "electron": "^45.8.2", "electron-builder": "^26.18.0",
        },
        "engines": {"node": ">=22.12.0"},
    }
    index_html = f'<!doctype html>\n<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1.0" /><meta name="theme-color" content="#f7f8fa" /><link rel="manifest" href="./manifest.webmanifest" /><title>{html.escape(doc["title"])}</title></head><body><div id="root"></div><script type="module" src="./src/main.jsx"></script><script>if ("serviceWorker" in navigator) window.addEventListener("load", () => navigator.serviceWorker.register("./service-worker.js", {{scope:"./"}}).catch(() => {{}}));</script></body></html>'
    vite_config = """import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({ base: "./", plugins: [react()] });
"""
    buf = io.BytesIO()
    all_nodes = _document_all_nodes(doc)
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("package.json", json.dumps(package, indent=2))
        archive.writestr("vite.config.js", vite_config)
        archive.writestr("index.html", index_html)
        archive.writestr("src/main.jsx", main_js)
        archive.writestr("src/App.jsx", app)
        archive.writestr("src/components/DesignBlocks.jsx", blocks)
        archive.writestr("src/styles.css", styles)
        _write_deployment_files(archive, vite=True)
        _write_software_packaging(archive, doc["title"], vite=True)
        archive.writestr("design.json", json.dumps(doc, indent=2))
        _write_asset_credits(archive, doc, "public/assets")
        _write_saved_page_sources(archive, pages, "../public/assets/")
        archive.writestr("README.md", (
            f"# {doc['title']}\n\n"
            f"React + Vite website with {len(pages)} page(s). Use the page navigation in the app to move between screens.\n\n"
            "Run npm install, npm run dev, then npm run build. Edit src/App.jsx, src/components/DesignBlocks.jsx and src/styles.css. "
            "Image sources and licence credits are in ASSET_CREDITS.md.\n"
        ))
    return buf.getvalue()



def _write_asset_credits(archive, doc: dict, asset_prefix: str) -> None:
    """Write attribution notes and copy local images into an export archive."""
    credits = []
    local_names = set()
    for node in doc["nodes"]:
        provider = str(node.get("provider") or "")
        attribution = str(node.get("attribution") or "")
        source_url = str(node.get("source_url") or "")
        creator_url = str(node.get("creator_url") or "")
        license_name = str(node.get("license") or "")
        license_url = str(node.get("license_url") or "")
        if provider == "unsplash":
            credits.append(
                f"- {attribution} — {source_url} (photographer: {creator_url}; hotlinked as required by the Unsplash API)."
            )
        elif provider == "openverse" or attribution:
            credit_text = attribution or (
                "Image: " + str(node.get("alt") or "Untitled") + " by " +
                str(node.get("creator") or "Creator not identified")
            )
            credits.append(
                f"- {credit_text} — {source_url} — {provider} — {license_name} ({license_url})."
            )
        src = str(node.get("src") or "")
        if src.startswith("/files/design-assets/"):
            local_names.add(Path(src).name)

    archive.writestr(
        "ASSET_CREDITS.md",
        "# Image and asset credits\n\n" +
        ("\n".join(dict.fromkeys(credits)) or "No third-party media credits recorded.")
    )
    for name in local_names:
        local = Path(os.getenv("WORKSPACE", str(WORKSPACE_DEFAULT))).expanduser() / "design-assets" / name
        if local.is_file():
            archive.write(local, asset_prefix.rstrip("/") + "/" + name)


def _deployment_files(vite: bool = True) -> dict[str, str]:
    """Starter hosting manifests; provider credentials stay outside the project."""
    publish = "dist"
    redirect_path = "public/_redirects" if vite else "_redirects"
    return {
        "netlify.toml": (
            "[build]\n"
            + "  command = \"npm run build\"\n"
            + f"  publish = \"{publish}\"\n\n"
            + "[[redirects]]\n  from = \"/*\"\n  to = \"/index.html\"\n  status = 200\n"
        ),
        "vercel.json": json.dumps({
            "buildCommand": "npm run build",
            "outputDirectory": "dist",
            "rewrites": [{"source": "/(.*)", "destination": "/index.html"}],
        }, indent=2) + "\n",
        "wrangler.toml": (
            'name = "workspacegoks-design-project"\n'
            'compatibility_date = "2026-12-24"\n'
            f'pages_build_output_dir = "./{publish}"\n'
        ),
        redirect_path: "/* /index.html 200\n",
    }


def _write_deployment_files(archive, vite: bool = True) -> None:
    for path, source in _deployment_files(vite).items():
        archive.writestr(path, source)


def _software_packaging_files(title: str, vite: bool = True) -> dict[str, str]:
    """Return web, container, PWA and desktop build files for an exported project."""
    slug = re.sub(r"[^a-z0-9-]+", "-", str(title or "goks-app").lower()).strip("-")[:42] or "goks-app"
    app_id = "com.workspacegoks." + slug.replace("-", "")
    app_title = str(title or "Goks app").replace('"', "")[:60]
    manifest = {
        "name": str(title or "Goks app")[:80],
        "short_name": str(title or "Goks")[:24],
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "background_color": "#f7f8fa",
        "theme_color": "#17232b",
        "icons": [{"src": "./icons/app.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any maskable"}],
    }
    electron_main = r"""const { app, BrowserWindow, shell } = require("electron");
const path = require("node:path");

function createWindow() {
  const window = new BrowserWindow({
    width: 1440,
    height: 920,
    minWidth: 800,
    minHeight: 600,
    backgroundColor: "#111821",
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      webSecurity: true
    }
  });

  window.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:\/\//i.test(url)) shell.openExternal(url);
    return { action: "deny" };
  });
  window.webContents.on("will-navigate", (event, url) => {
    const target = new URL(url);
    const current = new URL(window.webContents.getURL());
    if (target.origin !== current.origin) event.preventDefault();
  });

  const devUrl = process.env.GOKS_ELECTRON_DEV_URL;
  if (devUrl && process.env.NODE_ENV !== "production") {
    window.loadURL(devUrl);
  } else {
    window.loadFile(path.join(__dirname, "dist", "index.html"));
  }
}

app.whenReady().then(() => {
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});
app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
"""
    service_worker = r"""const CACHE_NAME = "workspacegoks-app-shell-v1";
const SHELL = ["./", "./index.html", "./manifest.webmanifest", "./icons/app.svg"];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(SHELL).catch(() => {})));
  self.skipWaiting();
});
self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(key => key !== CACHE_NAME).map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});
self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin) return;

  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).then(response => {
        if (response.ok) caches.open(CACHE_NAME).then(cache => cache.put("./index.html", response.clone()));
        return response;
      }).catch(async () => (await caches.match("./index.html")) || (await caches.match("./")))
    );
    return;
  }

  if (["script", "style", "image", "font"].includes(request.destination)) {
    event.respondWith(caches.match(request).then(cached => {
      const fresh = fetch(request).then(response => {
        if (response.ok) caches.open(CACHE_NAME).then(cache => cache.put(request, response.clone()));
        return response;
      });
      return cached || fresh;
    }));
  }
});
"""
    nginx = r"""server {
  listen 80;
  server_name _;
  root /usr/share/nginx/html;
  index index.html;

  location / {
    try_files $uri $uri/ /index.html;
  }

  location ~* \.(?:js|css|svg|png|jpg|jpeg|webp|woff2?)$ {
    try_files $uri =404;
    expires 7d;
    add_header Cache-Control "public";
  }

  add_header X-Content-Type-Options nosniff always;
  add_header Referrer-Policy strict-origin-when-cross-origin always;
}
"""
    dockerfile = """FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm install --no-audit --no-fund
COPY . .
RUN npm run build

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1
"""
    pages_workflow = r"""name: Deploy to GitHub Pages

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: true

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - run: npm install --no-audit --no-fund
      - run: npm run build
      - uses: actions/configure-pages@v5
      - uses: actions/upload-pages-artifact@v3
        with:
          path: dist

  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    needs: build
    steps:
      - id: deployment
        uses: actions/deploy-pages@v4
"""
    desktop_workflow = r"""name: Build desktop apps

on:
  workflow_dispatch:
  push:
    tags: ["desktop-v*"]

permissions:
  contents: read

jobs:
  package:
    strategy:
      fail-fast: false
      matrix:
        include:
          - os: windows-latest
            target: --win nsis portable
          - os: macos-latest
            target: --mac dmg zip
          - os: ubuntu-latest
            target: --linux AppImage deb
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - run: npm install --no-audit --no-fund
      - run: npm run build
      - run: npx electron-builder ${{ matrix.target }}
        env:
          CSC_LINK: ${{ secrets.CSC_LINK }}
          CSC_KEY_PASSWORD: ${{ secrets.CSC_KEY_PASSWORD }}
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
      - uses: actions/upload-artifact@v4
        with:
          name: desktop-${{ matrix.os }}
          path: release/*
          if-no-files-found: error
"""
    prepare_static = r"""import { cp, mkdir, rm } from "node:fs/promises";

const files = ["index.html", "styles.css", "script.js", "manifest.webmanifest", "service-worker.js", "_redirects"];
await rm("dist", { recursive: true, force: true });
await mkdir("dist", { recursive: true });
for (const file of files) {
  try {
    await cp(file, "dist/" + file);
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
  }
}
for (const directory of ["assets", "icons"]) {
  try {
    await cp(directory, "dist/" + directory, { recursive: true });
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
  }
}
"""
    firebase = {
        "hosting": {
            "public": "dist",
            "ignore": ["firebase.json", "**/.*", "**/node_modules/**"],
            "rewrites": [{"source": "**", "destination": "/index.html"}],
            "headers": [
                {"source": "**/*.@(js|css|svg|png|jpg|webp)", "headers": [{"key": "Cache-Control", "value": "public,max-age=604800"}]},
                {"source": "service-worker.js", "headers": [{"key": "Cache-Control", "value": "no-cache"}]},
            ],
        }
    }
    amplify = """version: 1
frontend:
  phases:
    preBuild:
      commands:
        - npm install --no-audit --no-fund
    build:
      commands:
        - npm run build
  artifacts:
    baseDirectory: dist
    files:
      - "**/*"
  cache:
    paths:
      - node_modules/**/*
"""
    builder = """appId: "__GOKS_APP_ID__"
productName: "__GOKS_PRODUCT_NAME__"
directories:
  output: release
files:
  - dist/**/*
  - electron-main.cjs
  - package.json
asar: true
npmRebuild: true
win:
  target:
    - target: nsis
      arch: [x64, arm64]
    - target: portable
      arch: [x64]
nsis:
  oneClick: false
  allowToChangeInstallationDirectory: true
  createDesktopShortcut: true
  createStartMenuShortcut: true
mac:
  target:
    - dmg
    - zip
  category: public.app-category.productivity
  hardenedRuntime: true
linux:
  target:
    - AppImage
    - deb
  category: Utility
  synopsis: "__GOKS_PRODUCT_NAME__"
"""
    builder = builder.replace("__GOKS_APP_ID__", app_id).replace("__GOKS_PRODUCT_NAME__", app_title)
    deployment_guide = """# Build and publish

## Run on your computer

Install Node.js 22 or newer, then run:

    npm install
    npm run dev
    npm run build

The website files are in dist/.

## Publish online

Create a site with Netlify, Vercel, Cloudflare Pages or Firebase and sign in with its CLI.
Keep API keys and deployment tokens out of source files. Use the matching command:

    npx netlify deploy --prod --dir=dist
    npx vercel --prod
    npx wrangler pages deploy dist --project-name your-project
    npx firebase deploy --only hosting

GitHub Pages has a ready-to-run Actions workflow. AWS Amplify has a build file for its dashboard. For Docker, run:

    docker compose up --build

The Docker site opens at http://localhost:8080.

## Build a desktop app

Build a Windows, macOS or Linux app with:

    npm run desktop
    npm run desktop:dist

Files are written to release/. GitHub Actions can build all three systems when you run the Build desktop apps workflow or push a desktop-v1.0.0 tag.

## Signing and secrets

Unsigned apps are for testing. Public releases need your own Windows signing certificate or Apple signing and notarisation details.

Do not commit certificates, private keys, API keys or provider tokens. Values that start with VITE_ are copied into browser code; never put private server keys in them.

The export sets up the project. It does not create provider accounts, sign installers or publish without your approval.
"""
    prefix = "public/" if vite else ""
    ci_workflow = """name: Validate exported app

on:
  push:
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - run: npm install --no-audit --no-fund
      - run: npm run build
"""
    files = {
        "electron-main.cjs": electron_main,
        "electron-builder.yml": builder,
        "Dockerfile": dockerfile,
        "docker-compose.yml": 'services:\n  web:\n    build: .\n    ports:\n      - "8080:80"\n    restart: unless-stopped\n',
        "nginx.conf": nginx,
        ".dockerignore": "node_modules\nrelease\ndist\n.git\n.env\n.env.*\n!.env.example\n",
        "firebase.json": json.dumps(firebase, indent=2) + "\n",
        "amplify.yml": amplify,
        ".github/workflows/deploy-pages.yml": pages_workflow,
        ".github/workflows/build-desktop.yml": desktop_workflow,
        ".github/workflows/ci.yml": ci_workflow,
        "SECURITY.md": "# Security\n\n- Keep private credentials on a trusted server. Never place secrets in browser code or VITE_ variables.\n- The desktop shell disables Node integration, enables context isolation and sandboxing, and opens external links in the system browser.\n- Review third-party packages and update them often.\n- Sign installers with certificates you control before public release.\n",
        ".env.example": "# Public settings only. Never put private keys or server credentials in VITE_ variables.\nVITE_PUBLIC_API_BASE_URL=\n",
        ".gitignore": "node_modules/\ndist/\nrelease/\n.env\n.env.*\n!.env.example\n.DS_Store\nThumbs.db\n*.log\n",
        prefix + "manifest.webmanifest": json.dumps(manifest, indent=2) + "\n",
        prefix + "service-worker.js": service_worker,
        prefix + "icons/app.svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"><rect width="128" height="128" rx="28" fill="#17232b"/><path d="M28 91 64 25l36 66H82L64 57 46 91Z" fill="#7fc7df"/><circle cx="64" cy="88" r="8" fill="#fff"/></svg>\n',
        "DEPLOYMENT.md": deployment_guide,
    }
    if not vite:
        files["scripts/prepare-static.mjs"] = prepare_static
    return files


def _write_software_packaging(archive, title: str, vite: bool = True) -> None:
    for path, source in _software_packaging_files(title, vite).items():
        archive.writestr(path, source)


def export_vue_document(data: dict) -> bytes:
    """Export a runnable Vue 3 + Vite website with all pages and assets."""
    doc = _safe_document(data)
    pages = doc.get("pages") or [{"id": uuid.uuid4().hex, "title": doc["title"], "slug": "index", "nodes": doc["nodes"]}]
    page_views = []
    page_styles = []
    responsive_rules = []
    for page in pages:
        page_doc = {**doc, "title": page["title"], "nodes": page["nodes"], "pages": [page]}
        children = _children_by_parent(page_doc)
        markup = "\n".join(_html_node(node, children, local_assets=True) for node in children.get(None, []))
        page_views.append({
            "id": page["id"],
            "title": page["title"],
            "slug": page["slug"],
            "markup": markup,
        })
        page_styles.append(_library_stylesheet(page_doc))
        for node in page["nodes"]:
            for breakpoint, query in (("tablet", "(min-width: 641px) and (max-width: 1023px)"),
                                      ("mobile", "(max-width: 640px)")):
                css = _css(node.get("responsive", {}).get(breakpoint, {}), responsive=True)
                if css:
                    selector = f'[data-goks-style-id="{node["id"]}"]' if node["type"] in {"image", "product"} else f'[data-goks-node-id="{node["id"]}"]'
                    responsive_rules.append(f"@media {query} {{{selector} {{{css}}}}}")
    package = {
        "name": re.sub(r"[^a-z0-9-]+", "-", doc["title"].lower()).strip("-")[:48] or "goks-design",
        "private": True, "version": "1.0.0", "type": "module",
        "description": str(doc["title"])[:120], "author": "Goks Design Export",
        "main": "electron-main.cjs",
        "scripts": {
            "dev": "vite", "build": "vite build", "preview": "vite preview",
            "desktop": "electron .", "desktop:dist": "npm run build && electron-builder",
        },
        "dependencies": {"vue": "^3.5.0"},
        "devDependencies": {
            "@vitejs/plugin-vue": "^6.0.0", "vite": "8.4.5",
            "electron": "^45.8.2", "electron-builder": "^26.18.0",
        },
        "engines": {"node": ">=22.12.0"},
    }
    pages_json = json.dumps(page_views, ensure_ascii=True)
    app_vue = """<script setup>
import { computed, ref } from 'vue';
const pages = __PAGES__;
const activePageId = ref(pages[0]?.id);
const activePage = computed(() => pages.find(page => page.id === activePageId.value) || pages[0]);
</script>

<template>
  <div class="goks-vue-root">
    <nav v-if="pages.length > 1" class="studio-site-nav" aria-label="Main navigation">
      <button v-for="page in pages" :key="page.id" type="button" :aria-current="page.id === activePageId ? 'page' : undefined" @click="activePageId = page.id">{{ page.title }}</button>
    </nav>
    <main class="studio-page" v-if="activePage" v-html="activePage.markup"></main>
  </div>
</template>
""".replace("__PAGES__", pages_json)
    main_js = """import { createApp } from 'vue';
import App from './App.vue';
import './styles.css';

createApp(App).mount('#app');
"""
    index_html = (
        '<!doctype html>\n<html lang="en"><head><meta charset="UTF-8" />'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0" />'
        '<meta name="theme-color" content="#f7f8fa" />'
        '<link rel="manifest" href="./manifest.webmanifest" />'
        '<title>' + html.escape(doc["title"]) + '</title></head>'
        '<body><div id="app"></div><script type="module" src="./src/main.js"></script>'
        '<script>if ("serviceWorker" in navigator) window.addEventListener("load", () => navigator.serviceWorker.register("./service-worker.js", {scope:"./"}).catch(() => {}));</script></body></html>'
    )
    vite_config = (
        'import { defineConfig } from "vite";\n'
        'import vue from "@vitejs/plugin-vue";\n\n'
        'export default defineConfig({ base: "./", plugins: [vue()] });\n'
    )
    buf = io.BytesIO()
    all_nodes = _document_all_nodes(doc)
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("package.json", json.dumps(package, indent=2))
        archive.writestr("vite.config.js", vite_config)
        archive.writestr("index.html", index_html)
        archive.writestr("src/main.js", main_js)
        archive.writestr("src/App.vue", app_vue)
        archive.writestr("src/styles.css", "/* Shared styles for every page */\n" + _website_base_stylesheet() + "\n" + "\n".join(dict.fromkeys(page_styles)) + "\n" + "\n".join(responsive_rules))
        archive.writestr("design.json", json.dumps(doc, indent=2))
        _write_asset_credits(archive, doc, "public/assets")
        _write_saved_page_sources(archive, pages, "../public/assets/")
        _write_deployment_files(archive, vite=True)
        _write_software_packaging(archive, doc["title"], vite=True)
        archive.writestr(
            "README.md",
            "# " + doc["title"] + "\n\n"
            f"Vue 3 + Vite website with {len(pages)} page(s). Use the in-app navigation to move between pages.\n\n"
            "Local development: run npm install, npm run dev, npm run build and npm run preview.\n\n"
            "Edit src/App.vue and src/styles.css. Design source data is in design.json. "
            "Local uploads are included under public/assets; third-party image sources and licence notes are in ASSET_CREDITS.md.\n"
        )
    return buf.getvalue()




def _write_saved_page_sources(archive, pages: list[dict], asset_root: str = "../assets/") -> int:
    """Include editable per-page HTML, CSS and JavaScript source snapshots."""
    written = 0
    for index, page in enumerate(pages):
        source = page.get("source") if isinstance(page.get("source"), dict) else {}
        html_source = str(source.get("html") or "")
        css_source = str(source.get("css") or "")
        js_source = str(source.get("js") or "")
        if not (html_source or css_source or js_source):
            continue
        slug = page.get("slug") or ("page-" + str(index + 1))
        root_page = index == 0
        if root_page:
            html_path, css_path, js_path = "source/index.html", "source/styles.css", "source/script.js"
            css_href, js_href = "styles.css", "script.js"
            asset_path = asset_root
        else:
            html_path = "source/pages/" + slug + ".html"
            css_path = "source/pages/styles-" + slug + ".css"
            js_path = "source/pages/script-" + slug + ".js"
            css_href, js_href = "styles-" + slug + ".css", "script-" + slug + ".js"
            asset_path = "../" + asset_root
        if html_source:
            html_source = re.sub(
                r'(<link\b[^>]*href=["\'])styles\.css(["\'])',
                lambda match: match.group(1) + css_href + match.group(2),
                html_source,
                flags=re.I,
            )
            html_source = re.sub(
                r'(<script\b[^>]*src=["\'])script\.js(["\'])',
                lambda match: match.group(1) + js_href + match.group(2),
                html_source,
                flags=re.I,
            )
            html_source = html_source.replace("/files/design-assets/", asset_path)
            archive.writestr(html_path, html_source)
            written += 1
        style_asset_path = ("../" if root_page else "../../") + asset_root.removeprefix("../")
        if css_source:
            archive.writestr(css_path, css_source.replace("/files/design-assets/", style_asset_path))
            written += 1
        if js_source:
            archive.writestr(js_path, js_source.replace("/files/design-assets/", style_asset_path))
            written += 1
    if written:
        archive.writestr(
            "source/README.md",
            "# Saved page source\n\n"
            "These are the HTML, CSS and JavaScript files saved for each Visual Studio page. "
            "The generated website in the project root is ready to preview. Open source/index.html "
            "to continue code-first editing. Additional page HTML files are in source/pages/.\n",
        )
    return written


def _document_all_nodes(doc: dict) -> list[dict]:
    pages = doc.get("pages") or []
    if pages:
        return [node for page in pages for node in page.get("nodes", [])]
    return list(doc.get("nodes", []))


def _render_export_page(doc: dict, page_record: dict, pages: list[dict], is_root: bool) -> tuple[str, str]:
    page_doc = {
        **doc, "title": page_record["title"], "nodes": page_record["nodes"],
        "pages": [page_record],
    }
    page_html, css = render_document(page_doc)
    page_html = _inject_page_navigation(page_html, pages, page_record["slug"])
    if not is_root:
        page_html = page_html.replace('href="styles.css"', 'href="../styles.css"')
        page_html = page_html.replace('src="script.js"', 'src="../script.js"')
        page_html = page_html.replace('href="manifest.webmanifest"', 'href="../manifest.webmanifest"')
        page_html = page_html.replace('src="/files/design-assets/', 'src="../assets/')
    else:
        page_html = page_html.replace('src="/files/design-assets/', 'src="assets/')
    pwa_head = '<meta name="theme-color" content="#f7f8fa"><link rel="manifest" href="' + ("../" if not is_root else "") + 'manifest.webmanifest">'
    if "</head>" in page_html and 'rel="manifest"' not in page_html:
        page_html = page_html.replace("</head>", pwa_head + "</head>", 1)
    worker_path = "../service-worker.js" if not is_root else "./service-worker.js"
    if "</body>" in page_html and "service-worker.js" not in page_html:
        pwa_script = '<script>if ("serviceWorker" in navigator) window.addEventListener("load", () => navigator.serviceWorker.register("' + worker_path + '", {scope:"/"}).catch(() => {}));</script>'
        script_path = "../script.js" if not is_root else "script.js"
        page_html = page_html.replace("</body>", '<script src="' + script_path + '" defer></script>' + pwa_script + "</body>")
    return page_html, css


def export_document(data: dict) -> bytes:
    doc = _safe_document(data)
    pages = doc.get("pages") or [{"id": uuid.uuid4().hex, "title": doc["title"], "slug": "index", "nodes": doc["nodes"]}]
    rendered_pages, stylesheets = [], []
    for index, page_record in enumerate(pages):
        page_html, css = _render_export_page(doc, page_record, pages, index == 0)
        rendered_pages.append((index, page_record, page_html))
        stylesheets.append(css)
    css = "\n".join(dict.fromkeys(stylesheets))
    all_nodes = _document_all_nodes(doc)
    local_asset_names = sorted({Path(node["src"]).name for node in all_nodes
                                if node.get("src", "").startswith("/files/design-assets/")})
    static_package = {
        "name": re.sub(r"[^a-z0-9-]+", "-", doc["title"].lower()).strip("-")[:48] or "goks-static-app",
        "version": "1.0.0", "private": True, "main": "electron-main.cjs",
        "description": str(doc["title"])[:120], "author": "Goks Design Export",
        "scripts": {
            "build": "node scripts/prepare-static.mjs",
            "desktop": "electron .",
            "desktop:dist": "npm run build && electron-builder",
        },
        "devDependencies": {"electron": "^45.8.2", "electron-builder": "^26.18.0"},
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("package.json", json.dumps(static_package, indent=2))
        for index, page_record, page_html in rendered_pages:
            target = "index.html" if index == 0 else "pages/" + page_record["slug"] + ".html"
            archive.writestr(target, page_html)
        archive.writestr("styles.css", css)
        archive.writestr("script.js", "")
        _write_saved_page_sources(archive, pages, "../assets/")
        archive.writestr("design.json", json.dumps(doc, indent=2))
        credits = []
        for node in all_nodes:
            if node.get("provider") == "unsplash":
                credits.append(f"- {node['attribution']} — {node['source_url']} (photographer: {node['creator_url']}; hotlinked as required by the Unsplash API).")
            elif node.get("provider") == "openverse" or node.get("attribution"):
                credit_text = node["attribution"] or ("Image: " + (node["alt"] or "Untitled") + " by " + (node["creator"] or "Creator not identified"))
                credits.append(f"- {credit_text} — {node['source_url']} — {node['provider']} — {node['license']} ({node['license_url']}).")
        archive.writestr("ASSET_CREDITS.md", "# Image and asset credits\n\n" + ("\n".join(dict.fromkeys(credits)) or "No third-party media credits recorded."))
        for name in local_asset_names:
            local = Path(os.getenv("WORKSPACE", str(WORKSPACE_DEFAULT))).expanduser() / "design-assets" / name
            if local.is_file():
                archive.write(local, "assets/" + name)
        _write_deployment_files(archive, vite=False)
        _write_software_packaging(archive, doc["title"], vite=False)
        page_count = len(pages)
        readme = (
            f"# {doc['title']}\n\n"
            f"This website contains {page_count} page(s). The first page is index.html; additional pages are in pages/.\n\n"
            "Edit the HTML files, styles.css and script.js in VS Code. Original design data is in design.json. "
            "Third-party image credits and licensing notes are in ASSET_CREDITS.md. See DEPLOYMENT.md for web and desktop build steps.\n"
        )
        archive.writestr("README.md", readme)
    return buf.getvalue()


def export_source_project(data: dict) -> bytes:
    """Package user-edited HTML/CSS/JavaScript as an editable, deployable static project."""
    if not isinstance(data, dict):
        raise ValueError("Source export must be an object.")
    title = str(data.get("title") or "Goks project").strip()[:120]
    page, css, js = data.get("html"), data.get("css"), data.get("js", "")
    if not isinstance(page, str) or not isinstance(css, str) or not isinstance(js, str):
        raise ValueError("HTML, CSS and JavaScript source must be text.")
    if any(len(value.encode("utf-8")) > 2_000_000 for value in (page, css, js)):
        raise ValueError("HTML, CSS and JavaScript source files must each be smaller than 2 MB.")
    if not re.search(r"<html(?:\s|>)", page, re.I) or not re.search(r"<body(?:\s|>)", page, re.I):
        raise ValueError("HTML must contain a complete html and body document.")
    if js.strip() and not re.search(r"<script[^>]+src=['\"](?:\./)?script\.js['\"]", page, re.I):
        page = re.sub(r"</body\s*>", '  <script src="script.js" defer></script>\n</body>', page, flags=re.I)
    if "</head>" in page and 'rel="manifest"' not in page:
        page = page.replace("</head>", '<meta name="theme-color" content="#f7f8fa"><link rel="manifest" href="manifest.webmanifest"></head>', 1)
    if "</body>" in page and "service-worker.js" not in page:
        page = page.replace("</body>", '<script>if ("serviceWorker" in navigator) window.addEventListener("load", () => navigator.serviceWorker.register("./service-worker.js", {scope:"./"}).catch(() => {}));</script></body>', 1)
    local_asset_names = sorted(set(re.findall(r'src="/files/design-assets/([^"]+)"', page)))
    page = page.replace('src="/files/design-assets/', 'src="assets/')
    static_package = {
        "name": re.sub(r"[^a-z0-9-]+", "-", title.lower()).strip("-")[:48] or "goks-static-app",
        "version": "1.0.0", "private": True, "main": "electron-main.cjs",
        "description": title, "author": "Goks Design Export",
        "scripts": {
            "build": "node scripts/prepare-static.mjs",
            "desktop": "electron .",
            "desktop:dist": "npm run build && electron-builder",
        },
        "devDependencies": {"electron": "^45.8.2", "electron-builder": "^26.18.0"},
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("package.json", json.dumps(static_package, indent=2))
        archive.writestr("index.html", page)
        archive.writestr("styles.css", css)
        archive.writestr("script.js", js)
        archive.writestr("README.md", (
            f"# {title}\n\n"
            "Editable HTML, CSS and JavaScript project exported from Goks.\n\n"
            "Open index.html in a browser, or open this folder in VS Code. "
            "Edit index.html, styles.css and script.js; local media is stored in assets/.\n\n"
            "See DEPLOYMENT.md for Netlify, Vercel and Cloudflare Pages hosting instructions.\n"
        ))
        for name in local_asset_names:
            if Path(name).name != name:
                continue
            local = Path(os.getenv("WORKSPACE", str(WORKSPACE_DEFAULT))).expanduser() / "design-assets" / name
            if local.is_file():
                archive.write(local, "assets/" + name)
        _write_deployment_files(archive, vite=False)
        _write_software_packaging(archive, title, vite=False)
    return buf.getvalue()
