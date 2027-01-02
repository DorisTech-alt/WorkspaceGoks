"""Cloudflare Workers AI image generation adapter.

Uses the free daily quota of 10,000 Neurons per account (resets at 00:00 UTC).
At current rates, roughly 170 FLUX.1 schnell images per day at 1024x1024.

Requires:
- CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN environment variables, or
  saved media service settings with image endpoint pointing at Cloudflare.

Endpoint pattern:
  https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/
  @cf/black-forest-labs/flux-1-schnell

Reference: https://developers.cloudflare.com/workers-ai/platform/pricing/
"""
from __future__ import annotations

import os
from typing import Optional

import httpx

from app.media.adapter_base import MediaAdapter, MediaResult


class CloudflareWorkersAIAdapter(MediaAdapter):
    """Image generation via Cloudflare Workers AI (free daily quota)."""

    name = "cloudflare"

    def __init__(self, endpoint: str, api_key: str):
        self.endpoint = endpoint.rstrip("/")
        self.api_key = api_key

    @classmethod
    def from_env(cls) -> Optional["CloudflareWorkersAIAdapter"]:
        account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
        token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
        if not account_id or not token:
            return None
        endpoint = (
            f"https://api.cloudflare.com/client/v4/accounts/{account_id}"
            f"/ai/run/@cf/black-forest-labs/flux-1-schnell"
        )
        return cls(endpoint, token)

    @classmethod
    def from_settings(cls, endpoint: str, api_key: str) -> Optional["CloudflareWorkersAIAdapter"]:
        if not endpoint or not api_key:
            return None
        if "cloudflare.com" not in endpoint:
            return None
        return cls(endpoint, api_key)

    def generate(self, prompt: str, **kwargs) -> MediaResult:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "prompt": prompt,
            # Cloudflare FLUX.1 schnell defaults
            "width": kwargs.get("width", 1024),
            "height": kwargs.get("height", 1024),
            "num_steps": kwargs.get("num_steps", 4),
        }
        try:
            response = httpx.post(
                self.endpoint, headers=headers, json=body, timeout=300
            )
        except httpx.TimeoutException as exc:
            return MediaResult(
                success=False,
                error="Cloudflare Workers AI image generation timed out.",
                detail=str(exc),
            )
        except httpx.HTTPError as exc:
            return MediaResult(
                success=False,
                error="Cloudflare Workers AI service could not be reached.",
                detail=str(exc),
            )

        if response.status_code >= 400:
            detail = ""
            try:
                payload = response.json()
                errors = payload.get("errors", [])
                if errors:
                    detail = str(errors[0].get("message", ""))[:240]
            except (ValueError, TypeError):
                detail = response.text[:240]
            return MediaResult(
                success=False,
                error=f"Cloudflare Workers AI failed (HTTP {response.status_code}).",
                detail=detail,
            )

        content_type = response.headers.get("content-type", "").lower()
        if content_type.startswith("image/"):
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
                error="Cloudflare Workers AI returned an unreadable response.",
            )

        # Cloudflare wraps results in {"result": {"image": base64}}
        result = payload.get("result", {})
        image_b64 = result.get("image") or result.get("base64")
        if image_b64:
            import base64

            try:
                image_data = base64.b64decode(image_b64, validate=True)
                return MediaResult(
                    success=True,
                    data=image_data,
                    content_type="image/png",
                )
            except (ValueError, TypeError):
                pass

        return MediaResult(
            success=False,
            error="Cloudflare Workers AI did not return a usable image.",
        )
