"""Secure local configuration and OpenAI-compatible online model providers."""
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from paths import DATA

FILE = DATA / "online_providers.json"
_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{1,39}$")


def _read():
    try:
        value = json.loads(FILE.read_text("utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(value):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2), "utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(FILE)
    try:
        os.chmod(FILE, 0o600)
    except OSError:
        pass


def _base_url(value):
    value = str(value or "").strip().rstrip("/")
    parsed = urlsplit(value)
    local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    if parsed.scheme != "https" and not (parsed.scheme == "http" and local):
        raise ValueError("Use an HTTPS API URL. HTTP is allowed only for localhost endpoints.")
    if not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Enter a valid API base URL without credentials, query strings or fragments.")
    return value


def list_providers():
    out = []
    for key, item in sorted(_read().items()):
        out.append({
            "id": key, "name": item.get("name", key),
            "base_url": item.get("base_url", ""),
            "models": item.get("models", []),
            "has_api_key": bool(item.get("api_key")),
        })
    return out


def save_provider(provider_id, name, base_url, api_key, models):
    provider_id = str(provider_id or "").strip().lower()
    if not _ID.fullmatch(provider_id):
        raise ValueError("Provider ID must be 2–40 letters, numbers, underscores or hyphens.")
    name = " ".join(str(name or "").split())[:60]
    if not name:
        raise ValueError("Enter a provider name.")
    base_url = _base_url(base_url)
    model_list = []
    for model in str(models or "").replace(",", "\n").splitlines():
        model = model.strip()
        if model and model not in model_list:
            if len(model) > 160 or any(ord(ch) < 32 for ch in model):
                raise ValueError("Model IDs must be plain text and at most 160 characters.")
            model_list.append(model)
    if not model_list or len(model_list) > 30:
        raise ValueError("Add between 1 and 30 model IDs, one per line.")
    data = _read()
    prior = data.get(provider_id, {})
    key = str(api_key or "").strip() or prior.get("api_key", "")
    if not key:
        raise ValueError("Enter an API key for this provider.")
    if len(key) > 1000 or "\n" in key or "\r" in key:
        raise ValueError("The API key format is invalid.")
    data[provider_id] = {"name": name, "base_url": base_url, "api_key": key, "models": model_list}
    _write(data)
    return next(x for x in list_providers() if x["id"] == provider_id)


def delete_provider(provider_id):
    data = _read()
    if provider_id not in data:
        raise KeyError("Provider not found.")
    del data[provider_id]
    _write(data)
    return {"ok": True}


def resolve_model(model_ref):
    parts = str(model_ref or "").split("::", 2)
    if len(parts) != 3 or parts[0] != "online":
        raise ValueError("Invalid online model selection.")
    provider_id, model_id = parts[1], parts[2]
    item = _read().get(provider_id)
    if not item or model_id not in item.get("models", []):
        raise ValueError("The selected online provider or model is no longer configured.")
    return item, model_id


def model_options():
    return [
        {"id": f"online::{p['id']}::{model}", "label": f"{p['name']} · {model}", "provider": p["id"]}
        for p in list_providers() for model in p["models"]
    ]


async def stream_chat(model_ref, messages):
    provider, model = resolve_model(model_ref)
    url = provider["base_url"].rstrip("/") + "/chat/completions"
    headers = {"Authorization": "Bearer " + provider["api_key"], "Content-Type": "application/json"}
    safe_messages = []
    for message in messages:
        role = message.get("role")
        content = message.get("content")
        if role in {"system", "user", "assistant"} and isinstance(content, str) and content.strip():
            safe_messages.append({"role": role, "content": content})
    if not safe_messages:
        raise ValueError("There is no text conversation to send to the online model.")
    payload = {"model": model, "messages": safe_messages, "stream": True}
    async with httpx.AsyncClient(timeout=httpx.Timeout(connect=20, read=180, write=30, pool=30)) as client:
        async with client.stream("POST", url, headers=headers, json=payload) as response:
            if response.status_code != 200:
                detail = (await response.aread()).decode("utf-8", errors="replace")[:1200]
                raise RuntimeError(f"Online provider returned HTTP {response.status_code}: {detail}")
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                raw = line[5:].strip()
                if not raw or raw == "[DONE]":
                    continue
                try:
                    event = json.loads(raw)
                except ValueError:
                    continue
                choices = event.get("choices") or []
                if not choices:
                    continue
                delta = choices[0].get("delta") or {}
                content = delta.get("content")
                if isinstance(content, str) and content:
                    yield {"message": {"content": content}}


async def test_provider(provider_id):
    item = _read().get(str(provider_id or ""))
    if not item:
        raise ValueError("Save the provider before testing it.")
    model = (item.get("models") or [None])[0]
    if not model:
        raise ValueError("Add at least one model ID.")
    url = item["base_url"].rstrip("/") + "/chat/completions"
    headers = {"Authorization": "Bearer " + item["api_key"], "Content-Type": "application/json"}
    payload = {"model": model, "messages": [{"role": "user", "content": "Reply with the single word: connected"}], "max_tokens": 12}
    async with httpx.AsyncClient(timeout=httpx.Timeout(connect=20, read=60, write=20, pool=20)) as client:
        response = await client.post(url, headers=headers, json=payload)
    if response.status_code != 200:
        raise RuntimeError(f"Provider test returned HTTP {response.status_code}: {response.text[:800]}")
    data = response.json()
    answer = (((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "")
    return {"ok": True, "provider": item.get("name", provider_id), "model": model, "message": str(answer)[:300]}
