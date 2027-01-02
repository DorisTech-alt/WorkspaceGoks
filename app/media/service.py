"""Media service factory and adapter selection.

Selects the appropriate image/video generation adapter based on configuration
priority:

1. Environment variables (IMAGE_API_URL / LOCAL_IMAGE_API_URL / VIDEO_API_URL / LOCAL_VIDEO_API_URL)
2. Saved media service settings (media_services.json)
3. Built-in local adapter (always available fallback)

For image generation, if no external endpoint is configured, the built-in
local Pillow renderer is used. For video, an external endpoint is required.
"""
from __future__ import annotations

import os
from typing import Optional, Tuple

from app.media.adapter_base import MediaAdapter, MediaResult
from app.media.local import LocalMediaAdapter
from app.media.external import ExternalMediaAdapter
from app.media.adapters.cloudflare import CloudflareWorkersAIAdapter


def _env_var(name: str) -> str:
    return os.getenv(name, "").strip()


def image_adapter() -> Optional[MediaAdapter]:
    """Select the image generation adapter.

    Priority:
    1. IMAGE_API_URL (hosted) or LOCAL_IMAGE_API_URL (local)
    2. Saved media service settings for 'image'
    3. Cloudflare Workers AI (if CLOUDFLARE_API_TOKEN configured)
    4. Built-in local Pillow renderer (always available)
    """
    hosted = _env_var("IMAGE_API_URL")
    local = _env_var("LOCAL_IMAGE_API_URL")
    key = _env_var("IMAGE_API_KEY") or _env_var("LOCAL_IMAGE_API_KEY")

    endpoint = hosted or local
    if endpoint:
        return ExternalMediaAdapter(endpoint, key, kind="image")

    # Check saved settings via media_services module
    try:
        import media_services  # existing module
        saved = media_services.get_service("image")
        url = saved.get("url", "") if saved else ""
        saved_key = saved.get("api_key", "") if saved else ""
        if url:
            return ExternalMediaAdapter(url, saved_key, kind="image")
    except Exception:
        pass

    # Cloudflare Workers AI free tier
    cfa = CloudflareWorkersAIAdapter.from_env()
    if cfa is not None:
        return cfa

    # Always-available local fallback
    return LocalMediaAdapter()


def video_adapter() -> Optional[MediaAdapter]:
    """Select the video generation adapter.

    Video requires an external endpoint; there is no local fallback.
    """
    hosted = _env_var("VIDEO_API_URL")
    local = _env_var("LOCAL_VIDEO_API_URL")
    key = _env_var("VIDEO_API_KEY") or _env_var("LOCAL_VIDEO_API_KEY")

    endpoint = hosted or local
    if endpoint:
        return ExternalMediaAdapter(endpoint, key, kind="video")

    try:
        import media_services
        saved = media_services.get_service("video")
        url = saved.get("url", "") if saved else ""
        saved_key = saved.get("api_key", "") if saved else ""
        if url:
            return ExternalMediaAdapter(url, saved_key, kind="video")
    except Exception:
        pass

    return None


def generate_image(prompt: str, fmt: str = "png") -> MediaResult:
    """Generate an image using the selected adapter.

    Falls back to the local renderer if the selected adapter is unavailable
    or returns an error.
    """
    adapter = image_adapter()
    if adapter is None:
        adapter = LocalMediaAdapter()

    result = adapter.generate(prompt, fmt=fmt)

    # If an external adapter failed, fall back to local renderer
    if not result.success and adapter.name != "local":
        local = LocalMediaAdapter()
        fallback = local.generate(prompt, fmt=fmt)
        if fallback.success:
            fallback.error = (
                f"{adapter.name} adapter failed: {result.error}. "
                f"Fell back to local renderer."
            )
            return fallback
        return result

    return result


def generate_video(prompt: str, duration: int = 6, aspect_ratio: str = "16:9") -> Optional[MediaResult]:
    """Generate a video using the selected adapter.

    Returns None if no video endpoint is configured.
    """
    adapter = video_adapter()
    if adapter is None:
        return None
    return adapter.generate(prompt, duration=duration, aspect_ratio=aspect_ratio)
