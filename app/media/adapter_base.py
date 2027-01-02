"""Abstract base class and result type for media generation adapters.

All media adapters (local Pillow renderer, external HTTP endpoint,
Cloudflare Workers AI, ComfyUI, Pollinations) implement this interface so
the server can swap providers without knowing implementation details.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional


class MediaResult:
    """Outcome of a media generation attempt."""

    def __init__(
        self,
        success: bool,
        data: Optional[bytes] = None,
        content_type: Optional[str] = None,
        error: Optional[str] = None,
        detail: Optional[str] = None,
    ):
        self.success = success
        self.data = data
        self.content_type = content_type
        self.error = error
        self.detail = detail


class MediaAdapter(ABC):
    """Abstract base for image/video generation providers."""

    name: str = "base"

    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> MediaResult:
        """Generate media from a prompt. Returns a MediaResult."""
        raise NotImplementedError

    def is_available(self) -> bool:
        """Return True if the adapter is configured and reachable."""
        return True
