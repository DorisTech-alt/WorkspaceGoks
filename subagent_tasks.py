"""Persistent local task board for specialist sub-agent runs."""
from __future__ import annotations

import copy
import json
import os
import re
import threading
import time
import uuid
from paths import DATA
import subagents


_SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----[\s\S]*?-----END (?:RSA |OPENSSH |EC )?PRIVATE KEY-----", re.I),
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|refresh[_-]?token|password|secret)(\s*[=:]\s*)[\"']?[^\s\"']+"),
    re.compile(r"(?i)Bearer\s+[A-Za-z0-9._~+/=-]{12,}"),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{20,}|AIza[0-9A-Za-z_-]{30,})\b"),
)


def _redact_saved_value(value):
    if isinstance(value, str):
        cleaned = value
        for index, pattern in enumerate(_SECRET_PATTERNS):
            if index == 1:
                cleaned = pattern.sub(r"\1\2[REDACTED]", cleaned)
            elif index == 2:
                cleaned = pattern.sub("Bearer [REDACTED]", cleaned)
            elif index == 3:
                cleaned = pattern.sub("[REDACTED_TOKEN]", cleaned)
            else:
                cleaned = pattern.sub("[REDACTED PRIVATE KEY]", cleaned)
        return cleaned
    if isinstance(value, list):
        return [_redact_saved_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _redact_saved_value(item) for key, item in value.items()}
    return value


TASK_FILE = DATA / "subagent_tasks.json"
MAX_TASKS = 40
MAX_PENDING_TASKS = 8
_LOCK = threading.RLock()
_WORKER_SLOT = threading.BoundedSemaphore(1)


def _write_items_unlocked(items) -> None:
    TASK_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp = TASK_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(list(items), ensure_ascii=False, indent=2), "utf-8")
    try:
        os.chmod(temp, 0o600)
    except OSError:
        pass
    temp.replace(TASK_FILE)
    try:
        os.chmod(TASK_FILE, 0o600)
    except OSError:
        pass


def _write_unlocked() -> None:
    _write_items_unlocked(_TASKS.values())


def _load_unlocked() -> dict[str, dict]:
    try:
        loaded = json.loads(TASK_FILE.read_text("utf-8"))
    except (OSError, ValueError, TypeError):
        return {}
    if not isinstance(loaded, list):
        return {}
    result = {}
    changed = False
    for item in loaded[-MAX_TASKS:]:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        item = dict(item)
        if item.get("status") in {"queued", "running"}:
            item["status"] = "interrupted"
            item["message"] = "Workbench restarted before this specialist run completed. Retry the task to run it again."
            for specialist in item.get("results") or []:
                if specialist.get("status") in {"queued", "running"}:
                    specialist["status"] = "interrupted"
            item["updated_at"] = time.time()
            changed = True
        result[item["id"]] = item
    if changed:
        # Persist interrupted statuses before the task store is assigned globally.
        _write_items_unlocked(result.values())
    return result


_TASKS: dict[str, dict] = _load_unlocked()


def _validate_selection(task: str, roles=None, model_ref: str = "") -> tuple[str, list[str], str]:
    clean_task = subagents._validate_task(task)
    selected = subagents._roles(roles)
    chosen = str(model_ref or "").strip()
    if chosen and (len(chosen) > 240 or any(ord(ch) < 32 for ch in chosen)):
        raise ValueError("The selected specialist model reference is invalid.")
    if chosen.startswith("online::"):
        import online_models
        online_models.resolve_model(chosen)
    elif chosen and "::" in chosen:
        raise ValueError("Choose a valid local or configured online model.")
    return clean_task, selected, chosen


def _prune_unlocked() -> None:
    if len(_TASKS) <= MAX_TASKS:
        return
    ordered = sorted(_TASKS.values(), key=lambda item: float(item.get("created_at") or 0), reverse=True)
    keep = {item["id"] for item in ordered if item.get("status") in {"queued", "running"}}
    for item in ordered:
        if len(keep) >= MAX_TASKS:
            break
        keep.add(item["id"])
    for task_id in list(_TASKS):
        if task_id not in keep:
            _TASKS.pop(task_id, None)


def _update(task_id: str, updater) -> None:
    with _LOCK:
        task = _TASKS.get(task_id)
        if task is None:
            return
        updater(task)
        task["updated_at"] = time.time()
        finished = sum(1 for item in task.get("results", []) if item.get("status") in {"completed", "error", "interrupted"})
        task["progress"] = {"finished": finished, "total": len(task.get("results", []))}
        _prune_unlocked()
        _write_unlocked()


def _start_worker(task_id: str, tool_funcs, tool_specs) -> None:
    """Run one task on a daemon thread so application shutdown is never held open."""
    def execute():
        with _WORKER_SLOT:
            _run_task(task_id, tool_funcs, tool_specs)

    worker = threading.Thread(
        target=execute,
        name="goks-agent-task-" + task_id[:8],
        daemon=True,
    )
    worker.start()


def _run_task(task_id: str, tool_funcs, tool_specs) -> None:
    with _LOCK:
        task = _TASKS.get(task_id)
        if task is None:
            return
        task["status"] = "running"
        task["started_at"] = time.time()
        task["updated_at"] = task["started_at"]
        task["message"] = "Specialists are starting."
        _write_unlocked()
        task_text = task["task"]
        roles = list(task["roles_requested"])
        model_ref = task["model_ref"]

    def on_progress(event: dict) -> None:
        role = event.get("role")

        def apply(current):
            for specialist in current.get("results", []):
                if specialist.get("role") != role:
                    continue
                if event.get("event") == "role_started":
                    specialist["status"] = "running"
                    specialist["model"] = event.get("model", specialist.get("model", ""))
                elif event.get("event") == "role_finished":
                    result = _redact_saved_value(event.get("result") or {})
                    specialist.update(result)
                break
            current["message"] = "Specialist progress updated."
        _update(task_id, apply)

    try:
        result = _redact_saved_value(subagents.run_subagents(
            task_text, roles, model_ref, tool_funcs, tool_specs,
            progress_callback=on_progress,
        ))
        def finish(current):
            current.update(result)
            current["status"] = result.get("status", "failed")
            current["finished_at"] = time.time()
            current["message"] = {
                "completed": "All selected specialists completed.",
                "partial": "Some specialists could not complete. Review the results or retry.",
                "failed": "No specialist completed successfully. Review the errors or retry.",
            }.get(current["status"], "Specialist run finished.")
        _update(task_id, finish)
    except Exception as exc:
        def fail(current):
            current["status"] = "failed"
            current["finished_at"] = time.time()
            current["message"] = _redact_saved_value(str(exc).replace("\\n", " ")[:500])
        _update(task_id, fail)


def create_task(task: str, roles=None, model_ref: str = "", tool_funcs=None, tool_specs=None) -> dict:
    """Queue a persistent specialist run and return immediately with its task ID."""
    clean_task, selected, chosen_model = _validate_selection(task, roles, model_ref)
    now = time.time()
    task_id = uuid.uuid4().hex
    initial = {
        "id": task_id,
        "task": clean_task,
        "roles_requested": selected,
        "model_ref": chosen_model,
        "model_selection": chosen_model or "role-specific local defaults",
        "status": "queued",
        "created_at": now,
        "updated_at": now,
        "completed": 0,
        "failed": 0,
        "progress": {"finished": 0, "total": len(selected)},
        "message": "Waiting for the specialist worker.",
        "parallel_limit": min(subagents.MAX_PARALLEL, len(selected)),
        "elapsed_seconds": 0,
        "results": [
            {
                "role": role,
                "title": subagents.ROLES[role]["title"],
                "model": chosen_model or subagents.model_for(role),
                "status": "queued",
            }
            for role in selected
        ],
        "execution_boundary": (
            "Specialists can inspect project files and use enabled read-only research/design tools. "
            "They cannot write/delete files, run shell commands, deploy, publish, or mutate connected services. "
            "The parent Workbench agent reviews their findings and carries out changes through the normal approval and validation flow."
        ),
    }
    with _LOCK:
        pending = sum(1 for item in _TASKS.values() if item.get("status") in {"queued", "running"})
        if pending >= MAX_PENDING_TASKS:
            raise ValueError("The specialist task queue is full. Wait for a task to finish before adding another.")
        _TASKS[task_id] = initial
        _prune_unlocked()
        _write_unlocked()
    try:
        _start_worker(task_id, tool_funcs or {}, tool_specs or [])
    except Exception as exc:
        _update(task_id, lambda current: current.update({
            "status": "failed", "message": _redact_saved_value("Could not queue specialist task: " + str(exc)[:300])
        }))
    return get_task(task_id)


def get_task(task_id: str) -> dict | None:
    with _LOCK:
        task = _TASKS.get(str(task_id or ""))
        return copy.deepcopy(task) if task else None


def list_tasks(limit: int = 25) -> list[dict]:
    limit = max(1, min(int(limit), 40))
    with _LOCK:
        tasks = sorted(_TASKS.values(), key=lambda item: float(item.get("updated_at") or 0), reverse=True)[:limit]
        return [
            {
                "id": item["id"], "task": item["task"][:180],
                "status": item["status"], "roles_requested": list(item.get("roles_requested", [])),
                "completed": int(item.get("completed", 0)), "failed": int(item.get("failed", 0)),
                "progress": copy.deepcopy(item.get("progress", {})),
                "message": item.get("message", ""),
                "created_at": item.get("created_at"), "updated_at": item.get("updated_at"),
            }
            for item in tasks
        ]


def retry_task(task_id: str, tool_funcs=None, tool_specs=None) -> dict:
    previous = get_task(task_id)
    if previous is None:
        raise KeyError("Specialist task was not found.")
    if previous.get("status") not in {"partial", "failed", "interrupted"}:
        raise ValueError("Only partial, failed or interrupted specialist tasks can be retried.")
    return create_task(
        previous.get("task", ""),
        previous.get("roles_requested"),
        previous.get("model_ref", ""),
        tool_funcs,
        tool_specs,
    )
