"""Secure local configuration and tool-capable online model providers."""
import base64
import copy
import json
import os
import re
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import model_tuning
from paths import DATA

FILE = DATA / "online_providers.json"
_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{1,39}$")
API_MODES = {"chat_completions", "responses"}
_DPAPI_PREFIX = "dpapi:v1:"


def _is_windows():
    return os.name == "nt"


def _dpapi_transform(value: bytes, protect: bool) -> bytes:
    """Encrypt/decrypt bytes with Windows DPAPI for the current Windows user."""
    if not _is_windows():
        raise RuntimeError("Windows DPAPI is available only on Windows.")
    import ctypes
    from ctypes import wintypes

    class DataBlob(ctypes.Structure):
        _fields_ = [
            ("cbData", wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_byte)),
        ]

    input_buffer = ctypes.create_string_buffer(value, len(value))
    input_blob = DataBlob(len(value), ctypes.cast(input_buffer, ctypes.POINTER(ctypes.c_byte)))
    output_blob = DataBlob()
    crypt32 = ctypes.WinDLL("Crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("Kernel32", use_last_error=True)
    local_free = kernel32.LocalFree
    local_free.argtypes = [ctypes.c_void_p]
    local_free.restype = ctypes.c_void_p
    description = wintypes.LPWSTR()

    if protect:
        transform = crypt32.CryptProtectData
        transform.argtypes = [
            ctypes.POINTER(DataBlob), wintypes.LPCWSTR, ctypes.POINTER(DataBlob),
            ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(DataBlob),
        ]
        ok = transform(
            ctypes.byref(input_blob), "WorkspaceGoks online provider API key",
            None, None, None, 0x1, ctypes.byref(output_blob),
        )
    else:
        transform = crypt32.CryptUnprotectData
        transform.argtypes = [
            ctypes.POINTER(DataBlob), ctypes.POINTER(wintypes.LPWSTR), ctypes.POINTER(DataBlob),
            ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(DataBlob),
        ]
        ok = transform(
            ctypes.byref(input_blob), ctypes.byref(description),
            None, None, None, 0x1, ctypes.byref(output_blob),
        )

    if not ok:
        error = ctypes.get_last_error()
        if description:
            local_free(ctypes.cast(description, ctypes.c_void_p))
        raise OSError(error, "Windows could not protect or unlock the provider credential.")
    try:
        return ctypes.string_at(output_blob.pbData, output_blob.cbData)
    finally:
        if output_blob.pbData:
            local_free(ctypes.cast(output_blob.pbData, ctypes.c_void_p))
        if description:
            local_free(ctypes.cast(description, ctypes.c_void_p))


def _protect_api_key(value: str) -> str:
    if not _is_windows() or not value:
        return value
    if value.startswith(_DPAPI_PREFIX):
        return value
    encrypted = _dpapi_transform(value.encode("utf-8"), True)
    return _DPAPI_PREFIX + base64.b64encode(encrypted).decode("ascii")


def _unprotect_api_key(value: str) -> str:
    if not value.startswith(_DPAPI_PREFIX):
        return value
    if not _is_windows():
        raise RuntimeError("This provider key is protected for its original Windows user account.")
    payload = base64.b64decode(value[len(_DPAPI_PREFIX):], validate=True)
    return _dpapi_transform(payload, False).decode("utf-8")


def _provider_error_text(value) -> str:
    """Extract human-readable text from nested provider JSON error objects."""
    if isinstance(value, str):
        return " ".join(value.split())[:900]
    if isinstance(value, list):
        parts = [_provider_error_text(item) for item in value]
        return "; ".join(part for part in parts if part)[:900]
    if isinstance(value, dict):
        for key in ("message", "detail", "error_description", "description", "reason", "error", "errors"):
            if key in value:
                result = _provider_error_text(value.get(key))
                if result:
                    return result
        code = value.get("code") or value.get("type")
        return ("Provider error code: " + str(code))[:300] if isinstance(code, str) and code else ""
    return ""


def _provider_http_error_message(status_code, detail, api_key="", operation="request"):
    """Return actionable provider diagnostics without dumping raw JSON or credentials."""
    raw = str(detail or "")[:1600]
    try:
        payload = json.loads(raw)
    except (TypeError, ValueError):
        safe = " ".join(raw.split())[:900]
    else:
        safe = _provider_error_text(payload) or "The provider returned a structured error response."
    if api_key:
        safe = safe.replace(str(api_key), "[REDACTED]")
    safe = re.sub(
        r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{8,}",
        "Bearer [REDACTED]",
        safe,
    )
    safe = re.sub(
        r"(?i)(\"?(?:api[_-]?key|access[_-]?token|refresh[_-]?token|password|secret)\"?\s*[:=]\s*)\"?[^,\s}\"']+",
        r"\1[REDACTED]",
        safe,
    )
    lower = safe.lower()
    if status_code == 401:
        summary = "Provider authentication failed (HTTP 401). Check that the API key is active and belongs to this provider."
    elif status_code == 403 and "client_not_allowed" in lower:
        summary = "The provider blocked this app through its client allowlist. Ask the provider to allow this application."
    elif status_code == 403:
        summary = "The provider denied access (HTTP 403). Check account access, model permissions, IP restrictions and endpoint settings."
    elif status_code == 429:
        summary = "The provider rate limit or quota was reached (HTTP 429). Check request limits, daily quota, credits and billing."
    elif status_code == 400 and ("extra_content" in lower or "unsupported field" in lower):
        summary = "The provider rejected a request field it does not support (HTTP 400). Check the selected API protocol and whether this model supports tool calls."
    elif status_code == 400:
        summary = "The provider rejected the request (HTTP 400). Check the model ID, context limits, API protocol and tool-call support."
    elif status_code >= 500:
        summary = f"The provider service returned HTTP {status_code}. Retry later or check the provider status page."
    else:
        summary = f"The provider {operation} failed with HTTP {status_code}."
    if safe.strip():
        summary += " Provider detail: " + safe[:900]
    return summary


def _read():
    try:
        value = json.loads(FILE.read_text("utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(value, dict):
        return {}
    migrate = False
    for item in value.values():
        if not isinstance(item, dict):
            continue
        key = item.get("api_key")
        if not isinstance(key, str) or not key:
            continue
        if key.startswith(_DPAPI_PREFIX):
            item["api_key"] = _unprotect_api_key(key)
        elif _is_windows():
            migrate = True
    if migrate:
        _write(value)
    return value


def _write(value):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    persisted = copy.deepcopy(value)
    if _is_windows():
        for item in persisted.values():
            if isinstance(item, dict) and isinstance(item.get("api_key"), str):
                item["api_key"] = _protect_api_key(item["api_key"])
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(persisted, indent=2), "utf-8")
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
    if parsed.path.endswith(("/chat/completions", "/responses")):
        raise ValueError("Enter the API base URL, not the full endpoint path.")
    return value


def list_providers():
    out = []
    for key, item in sorted(_read().items()):
        out.append({
            "id": key, "name": item.get("name", key),
            "base_url": item.get("base_url", ""),
            "api_mode": item.get("api_mode", "chat_completions"),
            "models": item.get("models", []),
            "has_api_key": bool(item.get("api_key")),
        })
    return out


def save_provider(provider_id, name, base_url, api_key, models, api_mode="chat_completions"):
    provider_id = str(provider_id or "").strip().lower()
    if not _ID.fullmatch(provider_id):
        raise ValueError("Provider ID must be 2–40 letters, numbers, underscores or hyphens.")
    name = " ".join(str(name or "").split())[:60]
    if not name:
        raise ValueError("Enter a provider name.")
    base_url = _base_url(base_url)
    api_mode = str(api_mode or "chat_completions").strip().lower()
    if api_mode not in API_MODES:
        raise ValueError("Choose Chat Completions or Responses API.")
    model_list = []
    for model in str(models or "").replace(",", "\n").splitlines():
        model = model.strip()
        if model and model not in model_list:
            if len(model) > 160 or any(ord(ch) < 32 for ch in model):
                raise ValueError("Model IDs must be plain text and at most 160 characters.")
            model_list.append(model)
    if not model_list or len(model_list) > 500:
        raise ValueError("Add between 1 and 500 model IDs, one per line.")
    data = _read()
    prior = data.get(provider_id, {})
    key = str(api_key or "").strip() or prior.get("api_key", "")
    if not key:
        raise ValueError("Enter an API key for this provider.")
    if len(key) > 1000 or "\n" in key or "\r" in key:
        raise ValueError("The API key format is invalid.")
    data[provider_id] = {
        "name": name, "base_url": base_url, "api_key": key,
        "api_mode": api_mode, "models": model_list,
    }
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
    item = dict(item)
    item.setdefault("api_mode", "chat_completions")
    if item["api_mode"] not in API_MODES:
        raise ValueError("The provider API protocol is not supported.")
    return item, model_id


def model_options():
    return [
        {"id": f"online::{p['id']}::{model}", "label": f"{p['name']} · {model}", "provider": p["id"]}
        for p in list_providers() for model in p["models"]
    ]


def _args_object(value):
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except ValueError:
            return {}
    return {}


def _tool_call_id(call):
    fn = call.get("function") or {}
    return str(call.get("id") or call.get("call_id") or ("call_" + uuid.uuid4().hex)), fn


def _normalise_chat_messages(messages, preserve_extra_content=False):
    """Build provider-safe history, retaining Gemini signatures only for Gemini endpoints."""
    conversation, system_parts, pending = [], [], {}
    for message in messages:
        role, content = message.get("role"), message.get("content")
        if role == "system":
            if isinstance(content, str) and content.strip():
                system_parts.append(content)
            continue
        if role == "user":
            if isinstance(content, str) and content.strip():
                conversation.append({"role": "user", "content": content})
        elif role == "assistant":
            raw, calls = message.get("provider_message"), message.get("tool_calls") or []
            if isinstance(raw, dict) and calls:
                # Some OpenAI-compatible gateways reject Gemini's extra_content extension.
                # Keep it only when the destination is a Gemini-compatible endpoint.
                replay = copy.deepcopy(raw)
                if not preserve_extra_content:
                    for raw_call in replay.get("tool_calls") or []:
                        if isinstance(raw_call, dict):
                            raw_call.pop("extra_content", None)
                conversation.append(replay)
                for call in calls:
                    call_id, fn = _tool_call_id(call)
                    name = str(fn.get("name") or "")
                    if name:
                        pending.setdefault(name, []).append(call_id)
                continue
            item = {"role": "assistant", "content": content if isinstance(content, str) else ""}
            normalised_calls = []
            for call in calls:
                call_id, fn = _tool_call_id(call)
                name = str(fn.get("name") or "")
                if not name:
                    continue
                pending.setdefault(name, []).append(call_id)
                call_item, fn_item = copy.deepcopy(call), copy.deepcopy(fn)
                if not preserve_extra_content:
                    call_item.pop("extra_content", None)
                call_item.update({"id": call_id, "type": "function"})
                fn_item["arguments"] = json.dumps(_args_object(fn.get("arguments")), ensure_ascii=False)
                call_item["function"] = fn_item
                normalised_calls.append(call_item)
            if normalised_calls:
                item["tool_calls"] = normalised_calls
            if item["content"] or normalised_calls:
                conversation.append(item)
        elif role == "tool":
            name, call_id = str(message.get("tool_name") or ""), message.get("tool_call_id")
            if not call_id and pending.get(name):
                call_id = pending[name].pop(0)
            if call_id:
                conversation.append({"role": "tool", "tool_call_id": str(call_id), "content": str(content or "")})
    result = ([{"role": "system", "content": "\n\n".join(system_parts)}] if system_parts else []) + conversation
    if not result:
        raise ValueError("There is no text conversation to send to the online model.")
    return result


def _responses_input(messages):
    """Convert Goks history to Responses API input items and instructions."""
    instructions = []
    items = []
    pending = {}
    for message in messages:
        role = message.get("role")
        content = message.get("content")
        if role == "system":
            if isinstance(content, str) and content.strip():
                instructions.append(content)
        elif role == "user":
            if isinstance(content, str) and content.strip():
                items.append({"role": "user", "content": content})
        elif role == "assistant":
            provider_items = message.get("provider_items")
            if isinstance(provider_items, list) and provider_items:
                # Responses API reasoning, message, and function-call items can
                # carry opaque state (e.g. encrypted reasoning) required later.
                items.extend(copy.deepcopy(provider_items))
                for item in provider_items:
                    if isinstance(item, dict) and item.get("type") == "function_call":
                        call_id = item.get("call_id") or item.get("id")
                        name = str(item.get("name") or "")
                        if call_id and name:
                            pending.setdefault(name, []).append(str(call_id))
                continue
            if isinstance(content, str) and content.strip():
                items.append({"role": "assistant", "content": content})
            for call in message.get("tool_calls") or []:
                call_id, fn = _tool_call_id(call)
                name = str(fn.get("name") or "")
                if not name:
                    continue
                pending.setdefault(name, []).append(call_id)
                items.append({
                    "type": "function_call", "call_id": call_id, "name": name,
                    "arguments": json.dumps(_args_object(fn.get("arguments")), ensure_ascii=False),
                })
        elif role == "tool":
            name = str(message.get("tool_name") or "")
            call_id = message.get("tool_call_id")
            if not call_id and pending.get(name):
                call_id = pending[name].pop(0)
            if call_id:
                items.append({
                    "type": "function_call_output", "call_id": str(call_id),
                    "output": str(content or ""),
                })
    if not items:
        raise ValueError("There is no user message to send to the online model.")
    return "\n\n".join(instructions), items


def _responses_tools(tools):
    result = []
    for item in tools or []:
        if item.get("type") != "function":
            continue
        fn = item.get("function") or {}
        if not fn.get("name"):
            continue
        result.append({
            "type": "function", "name": fn["name"],
            "description": fn.get("description", ""),
            "parameters": fn.get("parameters") or {"type": "object", "properties": {}},
            "strict": False,
        })
    return result


def _content_text(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "".join(
            str(part.get("text") or "")
            for part in value if isinstance(part, dict) and part.get("type") in {"text", "output_text", "refusal"}
        )
    return ""


def _chat_response_message(data):
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("The provider returned no response choices.")
    message = choices[0].get("message") or {}
    calls = []
    for call in message.get("tool_calls") or []:
        fn = call.get("function") or {}
        if not fn.get("name"):
            continue
        # Retain provider extensions such as Gemini extra_content / signatures.
        preserved_call, preserved_fn = copy.deepcopy(call), copy.deepcopy(fn)
        preserved_fn["arguments"] = _args_object(fn.get("arguments"))
        preserved_call.update({
            "id": str(call.get("id") or ("call_" + uuid.uuid4().hex)),
            "type": call.get("type") or "function", "function": preserved_fn,
        })
        calls.append(preserved_call)
    legacy = message.get("function_call")
    if legacy and legacy.get("name"):
        calls.append({"id": "call_" + uuid.uuid4().hex, "type": "function",
                      "function": {"name": legacy["name"], "arguments": _args_object(legacy.get("arguments"))}})
    result = {"content": _content_text(message.get("content")), "tool_calls": calls}
    if calls:
        result["provider_message"] = copy.deepcopy(message)
    return result


def _responses_response_message(data):
    content = _content_text(data.get("output_text"))
    has_top_level_text = bool(content)
    calls = []
    for item in data.get("output") or []:
        if item.get("type") == "message" and not has_top_level_text:
            content += _content_text(item.get("content"))
        elif item.get("type") == "function_call" and item.get("name"):
            calls.append({
                "id": str(item.get("call_id") or item.get("id") or ("call_" + uuid.uuid4().hex)),
                "type": "function",
                "function": {
                    "name": item["name"],
                    "arguments": _args_object(item.get("arguments")),
                },
            })
    result = {"content": content, "tool_calls": calls}
    if isinstance(data.get("output"), list) and data["output"]:
        result["provider_items"] = copy.deepcopy(data["output"])
    return result


async def _post_provider(provider, endpoint, payload):
    url = provider["base_url"].rstrip("/") + endpoint
    headers = {"Authorization": "Bearer " + provider["api_key"], "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=httpx.Timeout(connect=20, read=240, write=60, pool=30)) as client:
        response = await client.post(url, headers=headers, json=payload)
    if response.status_code != 200:
        detail = response.text[:1600]
        raise RuntimeError(_provider_http_error_message(
            response.status_code, detail, provider.get("api_key", "")
        ))
    try:
        return response.json()
    except ValueError as exc:
        raise RuntimeError("The online provider returned an invalid JSON response.") from exc


def _preserve_gemini_tool_metadata(provider):
    """Return true only when the configured destination is Gemini's API."""
    host = (urlsplit(str(provider.get("base_url") or "")).hostname or "").lower()
    name = str(provider.get("name") or "").lower()
    return host.endswith("googleapis.com") or "gemini" in host or "gemini" in name


_TUNING_PARAMETER_NAMES = ("temperature", "top_p", "max_tokens", "max_output_tokens")
_REJECTION_TOKENS = (
    "unsupported", "not supported", "unknown parameter", "unrecognized",
    "unexpected field", "extra field", "additional properties", "invalid parameter",
    "not allowed", "not permitted", "does not support", "cannot be used",
)


def _parallel_tool_parameter_rejected(error: Exception) -> bool:
    detail = str(error).lower()
    if "parallel_tool_calls" not in detail:
        return False
    return any(token in detail for token in _REJECTION_TOKENS)


def _tuning_parameter_rejected(error: Exception) -> bool:
    detail = str(error).lower()
    if not any(name in detail for name in _TUNING_PARAMETER_NAMES):
        return False
    return any(token in detail for token in _REJECTION_TOKENS)


def _has_tuning_parameters(payload: dict) -> bool:
    return any(name in payload for name in _TUNING_PARAMETER_NAMES)


def _payload_without_rejected_options(payload: dict, error: Exception):
    """Return a copy without one rejected optional field group, or None."""
    if payload.get("parallel_tool_calls") and _parallel_tool_parameter_rejected(error):
        # Some OpenAI-compatible gateways implement function calling but
        # reject this optional parallelism hint. Keep the full tool schema.
        compatible = copy.deepcopy(payload)
        compatible.pop("parallel_tool_calls", None)
        return compatible
    if _has_tuning_parameters(payload) and _tuning_parameter_rejected(error):
        # Task auto-tuning is optional; a strict provider or reasoning model
        # may reject temperature/top_p/output budgets. Keep messages and tools.
        compatible = copy.deepcopy(payload)
        for name in _TUNING_PARAMETER_NAMES:
            compatible.pop(name, None)
        return compatible
    return None


async def _post_with_compatibility_retry(provider, endpoint, payload):
    try:
        return await _post_provider(provider, endpoint, payload)
    except RuntimeError as exc:
        retry_payload = _payload_without_rejected_options(payload, exc)
        if retry_payload is None:
            raise
    try:
        return await _post_provider(provider, endpoint, retry_payload)
    except RuntimeError as exc:
        retry_again = _payload_without_rejected_options(retry_payload, exc)
        if retry_again is None:
            raise
    return await _post_provider(provider, endpoint, retry_again)


async def stream_chat(model_ref, messages, tools=None, auto_tune=True):
    """Call the selected protocol and emit one Ollama-shaped content/tool-call result."""
    provider, model = resolve_model(model_ref)
    tools = tools or []
    parameters = model_tuning.online_parameters(
        messages, api_mode=provider["api_mode"], tools=bool(tools), enabled=bool(auto_tune)
    )
    if provider["api_mode"] == "responses":
        instructions, input_items = _responses_input(messages)
        payload = {"model": model, "input": input_items}
        if instructions:
            payload["instructions"] = instructions
        api_tools = _responses_tools(tools)
        if api_tools:
            payload["tools"] = api_tools
            payload["tool_choice"] = "auto"
        payload.update(parameters)
        data = await _post_with_compatibility_retry(provider, "/responses", payload)
        message = _responses_response_message(data)
    else:
        payload = {
            "model": model, "messages": _normalise_chat_messages(messages, preserve_extra_content=_preserve_gemini_tool_metadata(provider)),
            "stream": False,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
            payload["parallel_tool_calls"] = True
        payload.update(parameters)
        data = await _post_with_compatibility_retry(provider, "/chat/completions", payload)
        message = _chat_response_message(data)
    yield {"message": message}


async def test_provider(provider_id):
    item = _read().get(str(provider_id or ""))
    if not item:
        raise ValueError("Save the provider before testing it.")
    item = dict(item)
    item.setdefault("api_mode", "chat_completions")
    model = (item.get("models") or [None])[0]
    if not model:
        raise ValueError("Add at least one model ID.")
    if item["api_mode"] == "responses":
        payload = {
            "model": model,
            "input": [{"role": "user", "content": [{"type": "input_text", "text": "Reply with the single word: connected"}]}],
            "max_output_tokens": 12,
        }
        data = await _post_provider(item, "/responses", payload)
        message = _responses_response_message(data)
        answer = message["content"]
    else:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": "Reply with the single word: connected"}],
            "max_tokens": 12,
        }
        data = await _post_provider(item, "/chat/completions", payload)
        answer = _chat_response_message(data)["content"]
    return {
        "ok": True, "provider": item.get("name", provider_id),
        "model": model, "api_mode": item["api_mode"], "message": str(answer)[:300],
    }


def sync_chat(model_ref, messages, tools=None, auto_tune=True):
    """Synchronous one-turn adapter used by specialist workers for either provider protocol."""
    provider, model = resolve_model(model_ref)
    tools = tools or []
    parameters = model_tuning.online_parameters(
        messages, api_mode=provider["api_mode"], tools=bool(tools), enabled=bool(auto_tune)
    )
    if provider["api_mode"] == "responses":
        instructions, input_items = _responses_input(messages)
        payload = {"model": model, "input": input_items}
        if instructions:
            payload["instructions"] = instructions
        api_tools = _responses_tools(tools)
        if api_tools:
            payload["tools"] = api_tools
            payload["tool_choice"] = "auto"
        endpoint = "/responses"
        convert = _responses_response_message
    else:
        payload = {"model": model, "messages": _normalise_chat_messages(messages, preserve_extra_content=_preserve_gemini_tool_metadata(provider)), "stream": False}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
            payload["parallel_tool_calls"] = True
        endpoint = "/chat/completions"
        convert = _chat_response_message
    payload.update(parameters)
    url = provider["base_url"].rstrip("/") + endpoint
    headers = {"Authorization": "Bearer " + provider["api_key"], "Content-Type": "application/json"}

    def send(client, body):
        response = client.post(url, headers=headers, json=body)
        if response.status_code != 200:
            detail = response.text[:1600]
            raise RuntimeError(_provider_http_error_message(
                response.status_code, detail, provider.get("api_key", "")
            ))
        return response

    with httpx.Client(timeout=httpx.Timeout(connect=20, read=240, write=60, pool=30)) as client:
        try:
            response = send(client, payload)
        except RuntimeError as exc:
            retry_payload = _payload_without_rejected_options(payload, exc)
            if retry_payload is None:
                raise
            try:
                response = send(client, retry_payload)
            except RuntimeError as retry_error:
                retry_again = _payload_without_rejected_options(retry_payload, retry_error)
                if retry_again is None:
                    raise
                response = send(client, retry_again)
    try:
        return convert(response.json())
    except ValueError as exc:
        raise RuntimeError("The online provider returned invalid JSON.") from exc


def fetch_provider_models(provider_id):
    """Discover model IDs through a provider's OpenAI-compatible GET /models endpoint."""
    item = _read().get(str(provider_id or ""))
    if not item:
        raise ValueError("Save the provider before discovering its models.")
    url = item["base_url"].rstrip("/") + "/models"
    headers = {"Authorization": "Bearer " + item["api_key"], "Content-Type": "application/json"}
    try:
        with httpx.Client(timeout=httpx.Timeout(connect=15, read=45, write=20, pool=20)) as client:
            response = client.get(url, headers=headers)
        response.raise_for_status()
        payload = response.json()
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(_provider_http_error_message(
            exc.response.status_code, exc.response.text, item.get("api_key", ""), operation="model discovery"
        )) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError(f"Could not retrieve the provider model catalogue: {exc}") from exc
    rows = payload.get("data", payload.get("models", [])) if isinstance(payload, dict) else payload
    if not isinstance(rows, list):
        raise RuntimeError("Provider model catalogue did not contain a model list.")
    models = []
    for row in rows:
        if isinstance(row, dict):
            capabilities = row.get("capabilities") or {}
            if isinstance(capabilities, dict) and capabilities.get("completion_chat") is False:
                continue
            model_id = str(row.get("id") or row.get("name") or "").strip()
            if model_id and model_id not in models:
                models.append(model_id)
    if not models:
        raise RuntimeError("The provider returned no discoverable model IDs. Enter model IDs manually.")
    return models[:500]
