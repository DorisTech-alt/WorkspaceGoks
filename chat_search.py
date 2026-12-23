"""Small, bounded helpers for searching locally saved conversations."""
from __future__ import annotations

import json
from typing import Any


def _message_search_text(message: dict[str, Any]) -> str:
    parts = [str(message.get("content") or "")]
    for call in message.get("tool_calls") or []:
        function = call.get("function") or {}
        parts.append(str(function.get("name") or ""))
        arguments = function.get("arguments")
        if isinstance(arguments, str):
            parts.append(arguments)
        elif arguments is not None:
            try:
                parts.append(json.dumps(arguments, ensure_ascii=False))
            except (TypeError, ValueError):
                pass
    return "\n".join(parts)


def find_chat_match(chat: dict[str, Any], query: str, context: int = 72) -> str | None:
    """Return a short matching excerpt, or None when the chat does not match."""
    term = str(query or "").strip()
    if not term:
        return None
    messages = chat.get("messages") or []
    chunks = [str(chat.get("title") or "")]
    chunks.extend(_message_search_text(message) for message in messages if isinstance(message, dict))
    for chunk in chunks:
        start = chunk.lower().find(term.lower())
        if start < 0:
            continue
        left = max(0, start - context)
        right = min(len(chunk), start + len(term) + context)
        excerpt = " ".join(chunk[left:right].split())
        if left:
            excerpt = "…" + excerpt
        if right < len(chunk):
            excerpt += "…"
        return excerpt[:220]
    return None
