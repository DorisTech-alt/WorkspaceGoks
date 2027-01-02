"""Local media adapter using Goks' built-in Pillow graphic renderer and fpdf2.

This adapter produces real image and PDF files without any external AI service.
It is always available as a fallback when no external endpoint is configured.
"""
from __future__ import annotations

from typing import Optional

import media_creator

from app.media.adapter_base import MediaAdapter, MediaResult


class LocalMediaAdapter(MediaAdapter):
    """Built-in local media creation (Pillow graphics + fpdf2 PDF)."""

    name = "local"

    def __init__(self, workspace_root: str = "images"):
        self.workspace_root = workspace_root

    def generate(self, prompt: str, fmt: str = "png", **kwargs) -> MediaResult:
        """Render a designed image from the prompt using media_creator.

        Returns image bytes and format. The caller is responsible for saving
        to disk and emitting the appropriate chat event.
        """
        try:
            data, extension = media_creator.render_image_bytes(prompt, fmt)
            return MediaResult(
                success=True,
                data=data,
                content_type="image/jpeg" if extension == "jpg" else "image/png",
            )
        except ValueError as exc:
            return MediaResult(success=False, error=str(exc))
        except RuntimeError as exc:
            return MediaResult(success=False, error=str(exc))

    def create_pdf(self, title: str, content: str) -> MediaResult:
        """Create a formatted PDF document using media_creator.pdf_bytes."""
        try:
            data = media_creator.pdf_bytes(title, content)
            return MediaResult(
                success=True,
                data=data,
                content_type="application/pdf",
            )
        except ValueError as exc:
            return MediaResult(success=False, error=str(exc))
        except RuntimeError as exc:
            return MediaResult(success=False, error=str(exc))

    def is_available(self) -> bool:
        try:
            import media_creator  # noqa: F401
            return True
        except ImportError:
            return False
