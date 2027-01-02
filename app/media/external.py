"""External HTTP media generation adapter.

Wraps the generic HTTP media endpoint pattern used by Goks: POST a JSON body
with a ``prompt`` field, accept binary/base64/URL responses, and support
async job polling via same-origin status URLs.
"""
from __future__ import annotations

from typing import Optional

import httpx

from app.media.adapter_base import MediaAdapter, MediaResult


class ExternalMediaAdapter(MediaAdapter):
    """Generic external image/video generation endpoint adapter."""

    name = "external"

    def __init__(self, endpoint: str, api_key: str, kind: str = "image"):
        self.endpoint = endpoint.rstrip("/")
        self.api_key = api_key
        self.kind = kind  # "image" or "video"

    @classmethod
    def from_settings(cls, endpoint: str, api_key: str, kind: str = "image") -> Optional["ExternalMediaAdapter"]:
        if not endpoint:
            return None
        return cls(endpoint, api_key, kind)

    def generate(self, prompt: str, duration: int = 6, aspect_ratio: str = "16:9", **kwargs) -> MediaResult:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        body = {"prompt": prompt}
        if self.kind == "video":
            body.update({"duration": max(2, min(int(duration), 60)), "aspect_ratio": aspect_ratio})

        try:
            response = httpx.post(
                self.endpoint, json=body, headers=headers,
                timeout=900 if self.kind == "video" else 300,
            )
        except httpx.TimeoutException as exc:
            return MediaResult(
                success=False,
                error=f"{self.kind.capitalize()} generation took too long.",
                detail=str(exc),
            )
        except httpx.HTTPError as exc:
            return MediaResult(
                success=False,
                error=f"{self.kind.capitalize()} service could not be reached.",
                detail=str(exc),
            )

        if response.status_code >= 400:
            detail = ""
            try:
                payload = response.json()
                if isinstance(payload, dict):
                    detail = str(
                        payload.get("error")
                        or payload.get("message")
                        or payload.get("detail")
                        or ""
                    )[:240]
            except (ValueError, TypeError):
                detail = response.text[:240]
            return MediaResult(
                success=False,
                error=f"{self.kind.capitalize()} generation failed (HTTP {response.status_code}).",
                detail=detail,
            )

        content_type = response.headers.get("content-type", "").lower()
        is_media = (
            (self.kind == "image" and content_type.startswith("image/"))
            or (self.kind == "video" and content_type.startswith("video/"))
        )
        if is_media:
            return MediaResult(
                success=True,
                data=response.content,
                content_type=content_type,
            )

        try:
            payload = response.json()
        except (ValueError, TypeError):
            return MediaResult(
                success=False,
                error=f"{self.kind.capitalize()} service returned an unreadable response.",
            )

        # Check for failure status
        status = ""
        for item in self._candidates(payload):
            value = item.get("status") or item.get("state")
            if isinstance(value, str) and value.strip():
                status = value.strip().lower().replace("-", "_").replace(" ", "_")
                break

        failure_states = {"failed", "error", "cancelled", "canceled", "rejected"}
        if status in failure_states:
            detail = ""
            for item in self._candidates(payload):
                err = item.get("error")
                msg = item.get("detail") or item.get("message")
                if isinstance(err, dict):
                    msg = msg or err.get("message") or err.get("detail")
                elif isinstance(err, str):
                    msg = msg or err
                if isinstance(msg, str) and msg.strip():
                    detail = msg.strip()[:240]
                    break
            return MediaResult(
                success=False,
                error=f"{self.kind.capitalize()} generation failed.",
                detail=detail,
            )

        # Try to extract media data or URL from response
        data, output_url = self._extract_media(payload)
        if data:
            return MediaResult(success=True, data=data, content_type=content_type)
        if output_url:
            return MediaResult(success=True, data=None, content_type=content_type, error=output_url)

        # Try async polling
        polling_url = self._find_polling_url(payload, self.endpoint)
        if polling_url:
            return MediaResult(
                success=False,
                error="async_poll_required",
                detail=polling_url,
            )

        return MediaResult(
            success=False,
            error=f"{self.kind.capitalize()} service returned no media file or URL.",
        )

    # -- internal helpers -------------------------------------------------

    @staticmethod
    def _candidates(payload):
        if not isinstance(payload, dict):
            return []
        yield payload
        for key in ("data", "images", "videos", "output", "result", "image", "video", "artifact", "job", "task"):
            value = payload.get(key)
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        yield item
            elif isinstance(value, dict):
                yield value

    @staticmethod
    def _extract_media(payload):
        base64_keys = ("image_base64", "video_base64", "b64_json", "base64")
        url_keys = ("url", "image_url", "video_url", "output_url", "result_url", "download_url")
        for item in ExternalMediaAdapter._candidates(payload):
            for key in base64_keys:
                encoded = item.get(key)
                if isinstance(encoded, str) and encoded.strip():
                    import base64

                    try:
                        return base64.b64decode(encoded, validate=True), None
                    except (ValueError, TypeError):
                        pass
            for key in url_keys:
                value = item.get(key)
                if isinstance(value, str) and value.strip():
                    return None, value.strip()
        return None, None

    @staticmethod
    def _find_polling_url(payload, endpoint: str) -> Optional[str]:
        from urllib.parse import urljoin, urlsplit

        if not isinstance(payload, dict):
            return None
        for item in ExternalMediaAdapter._candidates(payload):
            candidates = [
                item.get("status_url"),
                item.get("poll_url"),
                item.get("polling_url"),
                item.get("task_url"),
                item.get("operation_url"),
            ]
            for container_key in ("urls", "links"):
                links = item.get(container_key)
                if isinstance(links, dict):
                    candidates.extend(links.get(key) for key in ("status", "poll", "get"))
            for raw in candidates:
                if not isinstance(raw, str) or not raw.strip():
                    continue
                try:
                    target = urlsplit(urljoin(endpoint, raw.strip()))
                    origin = urlsplit(endpoint)
                    same_origin = (
                        target.scheme == origin.scheme
                        and target.hostname == origin.hostname
                        and target.port == origin.port
                        and bool(target.netloc)
                        and not target.username
                        and not target.password
                        and not target.fragment
                    )
                except ValueError:
                    same_origin = False
                if same_origin:
                    return target.geturl()
        return None
