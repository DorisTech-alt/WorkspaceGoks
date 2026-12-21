"""Workbench: a local AI assistant backend (FastAPI + Ollama), built for a low-RAM Windows laptop."""
import asyncio
import base64
import difflib
import fnmatch
import json
import os
import re
import subprocess
import threading
import time
import uuid
from collections import deque
from pathlib import Path

import httpx
import psutil
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

import brain
import design_lib
from mcp_client import McpManager
from paths import BUNDLE, DATA, NOWIN, WORKSPACE_DEFAULT

try:
    from ddgs import DDGS
except ImportError:
    try:
        from duckduckgo_search import DDGS
    except ImportError:
        DDGS = None

# ---------- config (override with environment variables) ----------
OLLAMA = os.getenv("OLLAMA_URL", "http://localhost:11434")
VISION_MODEL = os.getenv("VISION_MODEL", "moondream")
CODER_MODEL = os.getenv("CODER_MODEL", "qwen2.5-coder:1.5b")   # used by the ask_coder tool
IMAGE_API_URL = os.getenv("IMAGE_API_URL", "")                  # your hosted GPU endpoint
IMAGE_API_KEY = os.getenv("IMAGE_API_KEY", "")
PORT = int(os.getenv("PORT", "8000"))
ROOT = DATA          # user data folder (next to the code when run from source)
WORKSPACE = Path(os.getenv("WORKSPACE", WORKSPACE_DEFAULT)).resolve()
HIST = ROOT / "history"
(WORKSPACE / "images").mkdir(parents=True, exist_ok=True)
HIST.mkdir(exist_ok=True)

NUM_CTX = 4096        # small context = less RAM
MAX_ROUNDS = 6        # max tool-calling rounds per message
KEEP_MESSAGES = 20    # messages sent to the model (the full chat is still saved)
NEEDS_APPROVAL = {"write_file", "run_command", "start_server", "create_skill"}
SETTINGS_FILE = ROOT / "settings.json"
SETTINGS = {"scope": "workspace", "keep_vision": False, "disabled_tools": []}   # scope always starts at workspace
try:
    SETTINGS.update({k: v for k, v in json.loads(SETTINGS_FILE.read_text("utf-8")).items() if k != "scope"})
except (OSError, ValueError):
    pass
MCP = McpManager(ROOT / "mcp.json")


def save_settings() -> None:
    SETTINGS_FILE.write_text(json.dumps({k: SETTINGS[k] for k in ("keep_vision", "disabled_tools")}), "utf-8")


IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
DENY_PARTS = {".ssh", ".aws", ".gnupg", ".kube", ".docker"}
DENY_NAMES = {"login data", "cookies", "web data", "key4.db", "logins.json"}

SYSTEM = (
    "You are a local assistant on a low-memory Windows laptop. Be concise. "
    "Use tools when they help. Relative paths are inside the workspace folder; "
    "absolute paths like C:\\Users\\me\\file.txt work when the file access level allows it. "
    "To inspect a file use read_file; to locate one use find_files. "
    "For larger coding tasks, delegate to the coding model with ask_coder. "
    "Use search_web for current information. After a tool runs, explain the result briefly. "
    "Before writing any user interface, call design_search and reuse the approved components and tokens. "
    "Never invent colours; use the design tokens."
)

ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
app = FastAPI()


@app.middleware("http")
async def guard(request: Request, call_next):
    # Blocks other websites (and DNS rebinding) from driving your shell tools.
    if request.headers.get("host") not in ALLOWED_HOSTS:
        return JSONResponse({"error": "bad host"}, status_code=403)
    origin = request.headers.get("origin")
    if request.method != "GET" and origin and re.sub(r"^https?://", "", origin) not in ALLOWED_HOSTS:
        return JSONResponse({"error": "bad origin"}, status_code=403)
    return await call_next(request)


# ---------- file access ----------
def clip(s: str, n: int = 6000) -> str:
    return s if len(s) <= n else s[:n] + f"\n...[cut {len(s) - n} chars]"


def blocked(p: Path) -> bool:
    return any(x.lower() in DENY_PARTS for x in p.parts) or p.name.lower() in DENY_NAMES


def resolve(p: str) -> Path:
    """Relative paths live in the workspace. Absolute paths depend on the access level."""
    raw = os.path.expanduser(p or ".")
    full = (Path(raw) if os.path.isabs(raw) else WORKSPACE / raw).resolve()
    scope = SETTINGS["scope"]
    if scope == "full":
        return full
    roots = [WORKSPACE, brain.SKILLS, brain.KNOW] + ([Path.home().resolve()] if scope == "home" else [])
    if not any(full == r or r in full.parents for r in roots):
        raise ValueError(f"'{p}' is outside the allowed area (access level: {scope}). "
                         "The user can raise the file access level in the sidebar.")
    if scope == "home" and blocked(full):
        raise ValueError("Blocked: that path holds credentials or browser data.")
    return full


# ---------- tools ----------
def search_web(query: str) -> str:
    if DDGS is None:
        return "Search package missing. Run: pip install ddgs"
    with DDGS() as d:
        rows = list(d.text(query, max_results=5))
    if not rows:
        return "No results."
    return "\n\n".join(f"{r.get('title')}\n{r.get('href')}\n{(r.get('body') or '')[:250]}" for r in rows)


def list_dir(path: str = ".") -> str:
    d = resolve(path)
    items = sorted(d.iterdir(), key=lambda x: (x.is_file(), x.name.lower()))
    return "\n".join(i.name + ("/" if i.is_dir() else "") for i in items) or "(empty)"


def find_files(pattern: str, path: str = ".") -> str:
    base = resolve(path)
    if not any(c in pattern for c in "*?["):
        pattern = f"*{pattern}*"
    skip = {"node_modules", ".git", "__pycache__", ".venv"}
    out = []
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in skip and not (SETTINGS["scope"] != "full" and d.lower() in DENY_PARTS)]
        for f in files:
            if fnmatch.fnmatch(f.lower(), pattern.lower()):
                out.append(str(Path(root) / f))
                if len(out) >= 50:
                    return "\n".join(out) + "\n...(first 50 matches)"
    return "\n".join(out) or "No matches."


def read_file(path: str, start: int = 0) -> str:
    f = resolve(path)
    ext = f.suffix.lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        text = "\n".join((p.extract_text() or "") for p in PdfReader(str(f)).pages[:40])
    elif ext == ".docx":
        import docx
        text = "\n".join(p.text for p in docx.Document(str(f)).paragraphs)
    elif ext in IMG_EXT:
        return "That is an image. Use describe_image instead."
    else:
        data = f.read_bytes()[:400_000]
        if b"\0" in data[:2000]:
            return "That looks like a binary file, so it can't be read as text."
        text = data.decode("utf-8", errors="replace")
    start, size = max(int(start), 0), 6000
    chunk = text[start:start + size]
    if start + size < len(text):
        chunk += f"\n...[showing characters {start}-{start + size} of {len(text)}; call read_file again with start={start + size} for more]"
    return chunk or "(empty file)"


def write_file(path: str, content: str) -> str:
    f = resolve(path)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content, encoding="utf-8")
    return f"Wrote {len(content)} characters to {f}"


def make_diff(path: str, content: str) -> str:
    f = resolve(path)
    old = f.read_text("utf-8", errors="replace").splitlines() if f.exists() else []
    d = list(difflib.unified_diff(old, content.splitlines(), "before", "after", lineterm="", n=2))
    return clip("\n".join(d), 6000) if d else "(no changes)"


def run_command(command: str) -> str:
    try:
        p = subprocess.run(command, shell=True, cwd=WORKSPACE, capture_output=True,
                           text=True, errors="replace", timeout=60, creationflags=NOWIN)
    except subprocess.TimeoutExpired:
        return "Timed out after 60 seconds. For long-running programs use start_server."
    return clip(f"exit code {p.returncode}\n{p.stdout}{p.stderr}", 4000)


SERVERS: dict = {}


def start_server(name: str, command: str) -> str:
    if name in SERVERS and SERVERS[name]["proc"].poll() is None:
        return f"'{name}' is already running"
    flags = (subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0) | NOWIN
    proc = subprocess.Popen(command, shell=True, cwd=WORKSPACE, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace", creationflags=flags)
    logs: deque = deque(maxlen=200)

    def pump():
        for line in proc.stdout:
            logs.append(line.rstrip())

    threading.Thread(target=pump, daemon=True).start()
    SERVERS[name] = {"proc": proc, "logs": logs}
    time.sleep(2)
    return f"Started '{name}' (pid {proc.pid}). Output so far:\n" + "\n".join(list(logs)[-15:])


def server_logs(name: str) -> str:
    s = SERVERS.get(name)
    if not s:
        return f"No server named '{name}'. Running: {', '.join(SERVERS) or 'none'}"
    state = "running" if s["proc"].poll() is None else f"exited ({s['proc'].returncode})"
    return f"{name} is {state}\n" + clip("\n".join(list(s["logs"])[-40:]), 3000)


def _kill(proc) -> None:
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, creationflags=NOWIN)
    else:
        proc.terminate()


def stop_server(name: str) -> str:
    s = SERVERS.pop(name, None)
    if not s:
        return f"No server named '{name}'"
    _kill(s["proc"])
    return f"Stopped '{name}'"


@app.on_event("shutdown")
def _cleanup() -> None:
    for s in SERVERS.values():
        _kill(s["proc"])
    MCP.stop_all()


def vision(b64: str, question: str) -> str:
    payload = {"model": VISION_MODEL, "stream": False,
               "keep_alive": "5m" if SETTINGS["keep_vision"] else 0,   # 0 = unload right after use
               "options": {"num_ctx": 2048},
               "messages": [{"role": "user", "content": question, "images": [b64]}]}
    r = httpx.post(f"{OLLAMA}/api/chat", json=payload, timeout=600)
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def describe_image(path: str, question: str = "Describe this image in detail.") -> str:
    return vision(base64.b64encode(resolve(path).read_bytes()).decode(), question)


def ask_coder(task: str) -> str:
    """Second model: hand a coding task to the coder model."""
    payload = {"model": CODER_MODEL, "stream": False, "keep_alive": "2m", "options": {"num_ctx": NUM_CTX},
               "messages": [{"role": "system", "content": "You are an expert programmer. Reply with working code and brief notes."},
                            {"role": "user", "content": task}]}
    r = httpx.post(f"{OLLAMA}/api/chat", json=payload, timeout=900)
    r.raise_for_status()
    return clip(r.json()["message"]["content"].strip(), 6000)


def generate_image(prompt: str) -> str:
    if not IMAGE_API_URL:
        return "Image generation is not configured. Set IMAGE_API_URL to your hosted GPU endpoint."
    headers = {"Authorization": f"Bearer {IMAGE_API_KEY}"} if IMAGE_API_KEY else {}
    r = httpx.post(IMAGE_API_URL, json={"prompt": prompt}, headers=headers, timeout=300)
    r.raise_for_status()
    if r.headers.get("content-type", "").startswith("image/"):
        data = r.content
    else:  # adapt this branch to whatever your endpoint returns
        data = base64.b64decode(r.json()["image_base64"])
    name = f"images/{int(time.time())}.png"
    (WORKSPACE / name).write_bytes(data)
    return f"Saved {name}"


def use_skill(name: str) -> str:
    text = brain.get_skill(name)
    if text is None:
        return f"No enabled skill named '{name}'. Available: " + ", ".join(x["name"] for x in brain.list_skills() if x["enabled"])
    return clip(text, 6000)


def create_skill(name: str, description: str, instructions: str) -> str:
    return f"Saved skill '{brain.save_skill(name, description, instructions)}'."


def remember(kind: str, text: str) -> str:
    return brain.remember(kind, text)


def recall(query: str) -> str:
    hits = brain.search(query, 6)
    return "\n".join(f"({h['kind']}) {h['text']}" for h in hits) or "Nothing relevant stored."


def mcp_tools(server: str, query: str = "") -> str:
    q, rows = (query or "").lower(), []
    for t in MCP.get(server).list_tools():
        schema = t.get("inputSchema") or {}
        req = set(schema.get("required", []))
        args = ", ".join(k + ("*" if k in req else "") for k in (schema.get("properties") or {}))
        desc = ((t.get("description") or "").strip().split("\n") or [""])[0][:110]
        line = f"{t['name']}({args}) - {desc}"
        if not q or q in line.lower():
            rows.append(line)
    return clip("\n".join(rows) or "No matching tools.", 5000) + "\n(* = required argument)"


def mcp_call(server: str, tool: str, arguments=None) -> str:
    if isinstance(arguments, str):
        arguments = json.loads(arguments or "{}")
    return clip(MCP.get(server).call_tool(tool, arguments or {}), 6000)


def design_search(query: str) -> str:
    rows = design_lib.search(query, 6)
    if not rows:
        return "No matching components."
    return "\n".join(f"{c['name']} ({c['category']}): {c['purpose'][:120]}" for c in rows) + \
        "\nRead one with design_get. Read the colour, spacing and type tokens with design_get tokens."


def design_get(name: str) -> str:
    key = (name or "").strip().lower()
    if key in ("tokens", "design-tokens"):
        t = design_lib.load_tokens()
        return clip(json.dumps({"color": t["color"], "textRem": t["type"]["scale"], "spacePx": t["space"], "radiusPx": t["radius"]})
                    + "\nUse CSS variables: var(--gk-color-accent), var(--gk-space-4), var(--gk-text-md), var(--gk-radius-md).", 4000)
    c = design_lib.get_component(key)
    if not c:
        return "No such component. Try design_search."
    return clip("\n".join([
        f"{c['title']} v{c['version']}: {c['purpose']}", "Usage: " + c.get("usage", ""),
        "Accessibility: " + "; ".join(c.get("accessibility", [])), "Avoid: " + "; ".join(c.get("avoid", [])),
        "HTML:\n" + c["html"], "CSS:\n" + c["css"]]), 5000)


def _issue_text(issues: list) -> str:
    return "\n".join(f"{i['level'].upper()} {i['where']}: {i['message']}" for i in issues)


def design_check(html: str, css: str = "") -> str:
    issues = design_lib.check_all(html, css)
    return (_issue_text(issues) if issues else "No problems found.") + \
        "\nThese checks do not replace testing with a keyboard and a screen reader."


def design_propose(name: str, title: str, category: str, purpose: str, html: str, css: str = "",
                   usage: str = "", accessibility: str = "", reason: str = "") -> str:
    data = {"name": name, "title": title, "category": category or "Controls", "purpose": purpose, "html": html, "css": css,
            "usage": usage, "accessibility": [x.strip() for x in re.split(r"[\n;]", accessibility or "") if x.strip()]}
    r = design_lib.propose(data, reason)
    if not r["saved"]:
        return "Not saved. Fix these first:\n" + _issue_text(r["issues"])
    note = ("\nWarnings:\n" + _issue_text(r["issues"])) if r["issues"] else ""
    return "Saved as a proposal. The user must approve it in the Design library before it becomes part of the library." + note


LEVEL_LABELS = {1: "Read only", 2: "Safe development command", 3: "File edit", 4: "Packages or network", 5: "Deploy, delete or system change"}
_RISKY = re.compile(r"\b(rm|del|erase|rmdir|rd|format|shutdown|reg|deploy|publish|drop\s+table)\b|git\s+push|git\s+reset\s+--hard|db\s+push", re.I)
_NETWORK = re.compile(r"\b(npm|pnpm|yarn|pip3?|winget|choco|cargo|apt|brew)\s+(install|add|i)\b|pub\s+add|\b(curl|wget)\b|git\s+(clone|pull|fetch)", re.I)


def describe_action(name: str, args: dict):
    """Plain-language summary and permission level for an approval card."""
    args = args or {}
    if name == "write_file":
        return 3, f"Create or replace the file {args.get('path', '')}"
    if name == "create_skill":
        return 3, f"Save a new skill called {args.get('name', '')}"
    if name == "run_command":
        cmd = str(args.get("command", ""))
        if _RISKY.search(cmd):
            return 5, f"Run a command that can delete, publish or change the system: {cmd}"
        if _NETWORK.search(cmd):
            return 4, f"Run a command that installs packages or uses the network: {cmd}"
        return 2, f"Run the command: {cmd}"
    if name == "start_server":
        return 2, f"Start a background program called {args.get('name', '')}"
    if name == "mcp_call":
        return 4, f"Ask the {args.get('server', '')} connection to run {args.get('tool', '')}"
    return 1, f"Use {name}"


TOOL_FUNCS = {f.__name__: f for f in (
    search_web, list_dir, find_files, read_file, write_file, run_command, start_server,
    server_logs, stop_server, describe_image, ask_coder, generate_image,
    use_skill, create_skill, remember, recall, mcp_tools, mcp_call,
    design_search, design_get, design_check, design_propose)}


def spec(name, desc, props=None, required=None):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props or {}, "required": required or []}}}


S = {"type": "string"}
TOOLS = [
    spec("search_web", "Search the web for current information.", {"query": S}, ["query"]),
    spec("list_dir", "List files in a folder.", {"path": S}),
    spec("find_files", "Find files by name or wildcard, e.g. *.py or invoice.", {"pattern": S, "path": S}, ["pattern"]),
    spec("read_file", "Read a text, code, PDF or Word file.", {"path": S, "start": {"type": "integer"}}, ["path"]),
    spec("write_file", "Create or overwrite a file.", {"path": S, "content": S}, ["path", "content"]),
    spec("run_command", "Run a shell command and return its output.", {"command": S}, ["command"]),
    spec("start_server", "Start a long-running local server in the background.", {"name": S, "command": S}, ["name", "command"]),
    spec("server_logs", "Show recent output of a background server.", {"name": S}, ["name"]),
    spec("stop_server", "Stop a background server.", {"name": S}, ["name"]),
    spec("describe_image", "Look at an image file and answer a question about it.", {"path": S, "question": S}, ["path"]),
    spec("ask_coder", "Delegate a coding task to the specialist coding model.", {"task": S}, ["task"]),
    spec("generate_image", "Generate an image from a text prompt using the hosted GPU.", {"prompt": S}, ["prompt"]),
    spec("use_skill", "Load the full instructions of a skill listed in your system prompt.", {"name": S}, ["name"]),
    spec("create_skill", "Save a new reusable skill: a name, a one-line description and markdown instructions.",
         {"name": S, "description": S, "instructions": S}, ["name", "description", "instructions"]),
    spec("remember", "Save to the knowledge base. kind is lesson (a mistake and its fix), fact, project or preference.",
         {"kind": S, "text": S}, ["kind", "text"]),
    spec("recall", "Search the knowledge base.", {"query": S}, ["query"]),
    spec("mcp_tools", "List the tools of a connected MCP server, optionally filtered by a keyword.", {"server": S, "query": S}, ["server"]),
    spec("mcp_call", "Call a tool on a connected MCP server.", {"server": S, "tool": S, "arguments": {"type": "object"}}, ["server", "tool"]),
    spec("design_search", "Search the approved design library for interface components.", {"query": S}, ["query"]),
    spec("design_get", "Read one design component (HTML, CSS, usage, accessibility) or the design tokens (name: tokens).", {"name": S}, ["name"]),
    spec("design_check", "Check HTML and CSS for accessibility and design token problems.", {"html": S, "css": S}, ["html"]),
    spec("design_propose", "Propose a new or improved component for the design library. The user approves it later.",
         {"name": S, "title": S, "category": S, "purpose": S, "html": S, "css": S, "usage": S, "accessibility": S, "reason": S},
         ["name", "title", "purpose", "html"]),
]


def active_tools() -> list:
    off = set(SETTINGS["disabled_tools"])
    has_mcp = bool(MCP.names())
    has_skills = any(x["enabled"] for x in brain.list_skills())
    out = []
    for t in TOOLS:
        n = t["function"]["name"]
        if n in off or (n == "generate_image" and not IMAGE_API_URL) or (n.startswith("mcp_") and not has_mcp) \
                or (n == "use_skill" and not has_skills):
            continue
        out.append(t)
    return out


def needs_approval(name: str, args: dict) -> bool:
    if name in NEEDS_APPROVAL:
        return True
    if name == "mcp_call":
        return not MCP.auto_approved(str(args.get("server", "")), str(args.get("tool", "")))
    return False

# ---------- sessions + history on disk ----------
sessions: dict = {}
pending: dict = {}


def chat_file(sid: str) -> Path:
    return HIST / (re.sub(r"[^\w\-]", "", sid) + ".json")


def get_session(sid: str) -> list:
    if sid not in sessions:
        f = chat_file(sid)
        sessions[sid] = (json.loads(f.read_text("utf-8"))["messages"] if f.exists()
                         else [{"role": "system", "content": SYSTEM}])
    return sessions[sid]


def save_session(sid: str) -> None:
    h = sessions.get(sid)
    if not h or len(h) < 2:
        return
    first = next((m["content"] for m in h if m["role"] == "user"), "Chat")
    title = first.split("\n\n[Attached")[0].strip()[:50] or "Chat"
    chat_file(sid).write_text(json.dumps({"id": sid, "title": title, "updated": time.time(), "messages": h}), "utf-8")


def context(history: list) -> list:
    rest = history[1:][-KEEP_MESSAGES:]
    while rest and rest[0]["role"] != "user":
        rest.pop(0)
    head = [{"role": "system", "content": brain.build_system(SYSTEM, MCP.names())}]
    last_user = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
    notes = brain.notes_for(last_user)
    if notes:
        head.append({"role": "system", "content": notes})
    return head + rest


# ---------- chat loop ----------
def ev(kind: str, **kw) -> str:
    return f"data: {json.dumps({'type': kind, **kw})}\n\n"


async def ollama_stream(model: str, messages: list, tools):
    payload = {"model": model, "messages": messages, "stream": True, "keep_alive": "2m",
               "options": {"num_ctx": NUM_CTX}}
    if tools:
        payload["tools"] = tools
    async with httpx.AsyncClient(timeout=None) as c:
        async with c.stream("POST", f"{OLLAMA}/api/chat", json=payload) as r:
            if r.status_code != 200:
                raise RuntimeError((await r.aread()).decode(errors="replace"))
            async for line in r.aiter_lines():
                if line:
                    yield json.loads(line)


async def run_chat(sid: str, text: str, model: str, images: list):
    history = get_session(sid)
    try:
        for i, b64 in enumerate(images):
            yield ev("status", text="Reading image...")
            try:
                desc = await asyncio.to_thread(vision, b64, text or "Describe this image in detail.")
            except Exception as e:
                yield ev("error", text=f"Vision model failed ({VISION_MODEL}): {e}")
                return
            text += f"\n\n[Attached image {i + 1}, described by the vision model: {desc}]"
        history.append({"role": "user", "content": text})

        use_tools = True
        for _ in range(MAX_ROUNDS):
            content, calls = "", []
            try:
                async for chunk in ollama_stream(model, context(history), active_tools() if use_tools else None):
                    msg = chunk.get("message", {})
                    if msg.get("content"):
                        content += msg["content"]
                        yield ev("token", text=msg["content"])
                    calls += msg.get("tool_calls") or []
            except RuntimeError as e:
                if use_tools and "tool" in str(e).lower():
                    use_tools = False
                    yield ev("notice", text=f"{model} does not support tools, so it will answer without them.")
                    continue
                yield ev("error", text=str(e))
                return
            except httpx.HTTPError as e:
                yield ev("error", text=f"Can't reach Ollama at {OLLAMA}. Is it running? ({e})")
                return

            assistant = {"role": "assistant", "content": content}
            if calls:
                assistant["tool_calls"] = calls
            history.append(assistant)
            if not calls:
                break

            for call in calls:
                fn = call.get("function", {})
                name, args = fn.get("name", ""), fn.get("arguments") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except ValueError:
                        args = {}
                cid = uuid.uuid4().hex[:8]
                gated = needs_approval(name, args)
                diff = None
                if name == "write_file":
                    try:
                        diff = make_diff(args.get("path", ""), args.get("content", ""))
                    except Exception as e:
                        diff = f"(can't preview: {e})"
                level, headline = describe_action(name, args)
                yield ev("tool_call", id=cid, name=name, args=args, needs_approval=gated, diff=diff,
                         level=level, level_label=LEVEL_LABELS[level], headline=headline)

                approved = True
                if gated:
                    fut = asyncio.get_running_loop().create_future()
                    pending[cid] = fut
                    try:
                        approved = await asyncio.wait_for(fut, 300)
                    except asyncio.TimeoutError:
                        approved = False
                    finally:
                        pending.pop(cid, None)

                if not approved:
                    result = "The user declined to run this."
                else:
                    try:
                        result = str(await asyncio.to_thread(TOOL_FUNCS[name], **args))
                    except KeyError:
                        result = f"Unknown tool '{name}'."
                    except Exception as e:
                        result = f"Error: {e}"
                yield ev("tool_result", id=cid, result=clip(result, 4000), declined=not approved)
                if name == "generate_image":
                    m = re.search(r"Saved (images/[\w.\-]+)", result)
                    if m:
                        yield ev("image", url="/files/" + m.group(1))
                history.append({"role": "tool", "tool_name": name, "content": clip(result, 4000)})
        yield ev("done")
    finally:
        save_session(sid)


# ---------- routes ----------
@app.get("/")
def index():
    return FileResponse(BUNDLE / "static" / "index.html")


@app.get("/api/models")
async def models():
    try:
        async with httpx.AsyncClient(timeout=3) as c:
            r = await c.get(f"{OLLAMA}/api/tags")
        names = [m["name"] for m in r.json().get("models", []) if VISION_MODEL not in m["name"]]
        return {"models": names}
    except Exception:
        return {"models": [], "error": f"Can't reach Ollama at {OLLAMA}"}


@app.get("/api/status")
async def status():
    vm = psutil.virtual_memory()
    loaded = []
    try:
        async with httpx.AsyncClient(timeout=2) as c:
            r = await c.get(f"{OLLAMA}/api/ps")
        loaded = [m["name"] for m in r.json().get("models", [])]
    except Exception:
        pass
    return {"used_gb": round((vm.total - vm.available) / 2**30, 1),
            "total_gb": round(vm.total / 2**30, 1), "percent": vm.percent,
            "loaded": loaded, "workspace": str(WORKSPACE), "settings": SETTINGS}


@app.post("/api/settings")
async def settings(request: Request):
    b = await request.json()
    if b.get("scope") in ("workspace", "home", "full"):
        SETTINGS["scope"] = b["scope"]
    if "keep_vision" in b:
        SETTINGS["keep_vision"] = bool(b["keep_vision"])
    if isinstance(b.get("disabled_tools"), list):
        SETTINGS["disabled_tools"] = [str(x) for x in b["disabled_tools"]]
    save_settings()
    return SETTINGS


@app.post("/api/chat")
async def chat(request: Request):
    b = await request.json()
    return StreamingResponse(
        run_chat(b["session"], b.get("text", ""), b["model"], b.get("images", [])),
        media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.post("/api/approve")
async def approve(request: Request):
    b = await request.json()
    fut = pending.get(b.get("id"))
    if fut and not fut.done():
        fut.set_result(bool(b.get("approved")))
    return {"ok": True}


@app.post("/api/upload")
async def upload(request: Request):
    b = await request.json()
    name = Path(b.get("name", "file")).name or "file"
    data = base64.b64decode(b.get("b64", ""))
    if len(data) > 25 * 2**20:
        return JSONResponse({"error": "File is over 25 MB"}, status_code=413)
    (WORKSPACE / "uploads").mkdir(exist_ok=True)
    (WORKSPACE / "uploads" / name).write_bytes(data)
    return {"path": f"uploads/{name}"}


@app.get("/api/chats")
def list_chats():
    items = []
    for f in HIST.glob("*.json"):
        try:
            d = json.loads(f.read_text("utf-8"))
            items.append({"id": d["id"], "title": d["title"], "updated": d["updated"]})
        except Exception:
            pass
    return sorted(items, key=lambda x: -x["updated"])[:40]


@app.get("/api/chats/{cid}")
def get_chat(cid: str):
    f = chat_file(cid)
    if not f.exists():
        return []
    msgs = json.loads(f.read_text("utf-8"))["messages"]
    for m in msgs:                       # let the UI show the same plain-language summaries for old tool calls
        for c in m.get("tool_calls") or []:
            fn = c.get("function", {})
            args = fn.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except ValueError:
                    args = {}
            lvl, head = describe_action(fn.get("name", ""), args)
            c["view"] = {"level": lvl, "level_label": LEVEL_LABELS[lvl], "headline": head}
    return msgs


@app.delete("/api/chats/{cid}")
def delete_chat(cid: str):
    sessions.pop(cid, None)
    chat_file(cid).unlink(missing_ok=True)
    return {"ok": True}


@app.get("/api/tools")
def tools_list():
    off = set(SETTINGS["disabled_tools"])
    return [{"name": t["function"]["name"], "description": t["function"]["description"],
             "enabled": t["function"]["name"] not in off} for t in TOOLS]


@app.get("/api/personality")
def personality_get():
    return brain.get_personality()


@app.post("/api/personality")
async def personality_set(request: Request):
    return brain.set_personality(await request.json())


@app.get("/api/skills")
def skills_list():
    return brain.list_skills()


@app.post("/api/skills")
async def skills_save(request: Request):
    b = await request.json()
    try:
        return {"name": brain.save_skill(b.get("name", ""), b.get("description", ""), b.get("body", ""), b.get("enabled", True))}
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


@app.delete("/api/skills/{name}")
def skills_delete(name: str):
    brain.delete_skill(name)
    return {"ok": True}


@app.get("/api/knowledge")
def knowledge_list():
    return brain.entries()


@app.post("/api/knowledge")
async def knowledge_add(request: Request):
    b = await request.json()
    try:
        return {"result": brain.remember(b.get("kind", "facts"), b.get("text", ""))}
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


@app.post("/api/knowledge/delete")
async def knowledge_delete(request: Request):
    b = await request.json()
    brain.forget(b.get("kind", ""), b.get("text", ""))
    return {"ok": True}


@app.get("/api/mcp")
def mcp_get():
    try:
        raw = (ROOT / "mcp.json").read_text("utf-8")
    except OSError:
        raw = '{"mcpServers": {}}'
    return {"config": raw, "status": MCP.status()}


@app.get("/api/mcp/example")
def mcp_example():
    return {"config": (BUNDLE / "mcp.example.json").read_text("utf-8")}


@app.post("/api/mcp")
async def mcp_save(request: Request):
    b = await request.json()
    try:
        data = json.loads(b.get("config", ""))
        if not isinstance(data.get("mcpServers"), dict):
            raise ValueError('Top level must be {"mcpServers": {...}}')
    except ValueError as e:
        return JSONResponse({"error": f"Invalid config: {e}"}, status_code=400)
    (ROOT / "mcp.json").write_text(json.dumps(data, indent=2), "utf-8")
    return {"status": MCP.status()}


@app.post("/api/mcp/stop")
async def mcp_stop(request: Request):
    MCP.stop((await request.json()).get("name", ""))
    return {"status": MCP.status()}


@app.post("/api/pull")
async def pull_model(request: Request):
    name = (await request.json()).get("name", "").strip()

    async def gen():
        try:
            async with httpx.AsyncClient(timeout=None) as c:
                async with c.stream("POST", f"{OLLAMA}/api/pull", json={"model": name, "stream": True}) as r:
                    async for line in r.aiter_lines():
                        if line:
                            yield f"data: {line}\n\n"
        except httpx.HTTPError as e:
            yield ev("error", text=f"Can't reach Ollama: {e}")

    return StreamingResponse(gen(), media_type="text/event-stream")


@app.post("/api/models/import")
async def import_model(request: Request):
    b = await request.json()
    name = re.sub(r"[^\w.\-:]", "", b.get("name", ""))
    path = b.get("path", "").strip().strip('"')
    if not name or not Path(path).is_file() or '"' in path:
        return JSONResponse({"error": "Give a model name and the full path of an existing .gguf file."}, status_code=400)
    modelfile = f'FROM "{path}"\n'
    if b.get("system"):
        modelfile += 'SYSTEM """' + b["system"].replace('"""', '"') + '"""\n'
    mf = ROOT / "Modelfile.tmp"
    mf.write_text(modelfile, "utf-8")
    try:
        p = await asyncio.to_thread(subprocess.run, ["ollama", "create", name, "-f", str(mf)],
                                    capture_output=True, text=True, timeout=1800, creationflags=NOWIN)
    except (OSError, subprocess.TimeoutExpired) as e:
        return JSONResponse({"error": f"ollama create failed: {e}"}, status_code=500)
    finally:
        mf.unlink(missing_ok=True)
    return {"ok": p.returncode == 0, "output": clip(p.stdout + p.stderr, 2000)}


@app.get("/api/design/tokens")
def design_tokens():
    t = design_lib.load_tokens()
    return {"tokens": t, "css": design_lib.tokens_css(t), "dart": design_lib.theme_dart(t),
            "contrast": design_lib.contrast_report(t)}


@app.get("/api/design/components")
def design_components():
    return design_lib.list_components()


@app.get("/api/design/components/{name}")
def design_component(name: str):
    c = design_lib.get_component(name)
    if not c:
        return JSONResponse({"error": "Not found"}, status_code=404)
    return {**c, "history": design_lib.version_history(name)}


@app.post("/api/design/components")
async def design_save(request: Request):
    b = await request.json()
    try:
        res = design_lib.save_component(b)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    return {**res, "issues": design_lib.check_all(b.get("html", ""), b.get("css", ""))}


@app.get("/api/design/preview/{name}")
def design_preview(name: str, theme: str = "light"):
    page = design_lib.preview_html(name, theme)
    if page is None:
        return JSONResponse({"error": "Not found"}, status_code=404)
    return HTMLResponse(page, headers={"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:"})


@app.post("/api/design/check")
async def design_check_route(request: Request):
    b = await request.json()
    return {"issues": design_lib.check_all(b.get("html", ""), b.get("css", ""))}


@app.get("/api/design/proposals")
def design_proposals():
    return design_lib.list_proposals()


@app.post("/api/design/proposals/{pid}")
async def design_decide(pid: str, request: Request):
    b = await request.json()
    try:
        return {"result": design_lib.decide(pid, bool(b.get("approve")))}
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


@app.post("/api/design/export")
def design_export():
    data, fname = design_lib.build_export()
    out = WORKSPACE / "exports"
    out.mkdir(exist_ok=True)
    (out / fname).write_bytes(data)
    return {"path": str(out / fname), "url": f"/files/exports/{fname}", "size": len(data)}


app.mount("/files", StaticFiles(directory=WORKSPACE), name="files")
