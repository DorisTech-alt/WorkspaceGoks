"""Minimal MCP client (stdio transport). Servers start lazily, the first time a tool needs them."""
import fnmatch
import itertools
import json
import os
import queue
import re
import subprocess
import threading
import time
from collections import deque
from pathlib import Path

from paths import NOWIN


def _redact(value: str) -> str:
    value = re.sub(r"(?i)(api[_-]?key|access[_-]?token|refresh[_-]?token|password|secret)\s*([=:]\s*)[\"']?[^\s\"']+", r"\1\2[REDACTED]", value or "")
    value = re.sub(r"(?i)(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})", "[REDACTED_TOKEN]", value)
    return value


def _subst(v) -> str:
    """Lets mcp.json say "${GITHUB_TOKEN}" so secrets stay in environment variables, not in the file."""
    return re.sub(r"\$\{(\w+)\}", lambda m: os.environ.get(m.group(1), ""), str(v))


class McpServer:
    def __init__(self, name: str, cfg: dict):
        self.name, self.cfg = name, cfg
        self.proc = None
        self.tools = None
        self._ids = itertools.count(1)
        self._wlock = threading.Lock()
        self._waiters: dict = {}
        self._err: deque = deque(maxlen=20)

    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def _tail(self) -> str:
        return "Server said: " + " | ".join(self._err) if self._err else ""

    def start(self) -> None:
        if self.running():
            return
        cmd = [self.cfg["command"], *map(str, self.cfg.get("args", []))]
        if os.name == "nt":
            cmd = ["cmd", "/c", *cmd]   # lets npx, .cmd and .bat launchers work on Windows
        env_values = self.cfg.get("env", {})
        for key, value in env_values.items():
            if re.search(r"(?i)key|token|password|secret|credential", str(key)) and isinstance(value, str) and value and not (value.startswith("${") and value.endswith("}")):
                raise ValueError(f"The {key} value must use an environment variable reference such as ${'{'}NAME{'}'}; raw credentials in mcp.json are blocked.")
        env = {**os.environ, **{k: _subst(v) for k, v in env_values.items()}}
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, encoding="utf-8", errors="replace", env=env, creationflags=NOWIN)
        threading.Thread(target=self._pump_out, args=(self.proc,), daemon=True).start()
        threading.Thread(target=self._pump_err, args=(self.proc,), daemon=True).start()
        try:
            self.request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                        "clientInfo": {"name": "workbench", "version": "1.0"}}, timeout=90)
            self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except Exception:
            self.stop()
            raise

    def _send(self, obj: dict) -> None:
        with self._wlock:
            self.proc.stdin.write(json.dumps(obj) + "\n")
            self.proc.stdin.flush()

    def _pump_out(self, proc) -> None:
        for line in proc.stdout:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if "method" in msg and "id" in msg:            # a request from the server
                reply = {"result": {}} if msg["method"] == "ping" else {"error": {"code": -32601, "message": "Not supported"}}
                try:
                    self._send({"jsonrpc": "2.0", "id": msg["id"], **reply})
                except Exception:
                    pass
            elif "id" in msg and msg["id"] in self._waiters:
                self._waiters[msg["id"]].put(msg)

    def _pump_err(self, proc) -> None:
        for line in proc.stderr:
            if line.strip():
                self._err.append(_redact(line.strip())[:200])

    def request(self, method: str, params: dict = None, timeout: int = 60) -> dict:
        rid = next(self._ids)
        q: queue.Queue = queue.Queue()
        self._waiters[rid] = q
        try:
            self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}})
            end = time.time() + timeout
            while True:
                try:
                    msg = q.get(timeout=1)
                    break
                except queue.Empty:
                    if not self.running():
                        raise RuntimeError(f"{self.name} stopped unexpectedly. {self._tail()}")
                    if time.time() > end:
                        raise TimeoutError(f"{self.name} did not answer {method} within {timeout}s. {self._tail()}")
        finally:
            self._waiters.pop(rid, None)
        if "error" in msg:
            err = msg["error"]
            raise RuntimeError(f"{self.name}: {err.get('message', err) if isinstance(err, dict) else err}")
        return msg.get("result") or {}

    def list_tools(self) -> list:
        if self.tools is None:
            self.start()
            tools, cursor = [], None
            while True:
                r = self.request("tools/list", {"cursor": cursor} if cursor else {})
                tools += r.get("tools", [])
                cursor = r.get("nextCursor")
                if not cursor:
                    break
            self.tools = tools
        return self.tools

    def call_tool(self, tool: str, args: dict) -> str:
        self.start()
        r = self.request("tools/call", {"name": tool, "arguments": args}, timeout=180)
        parts = [c.get("text", "") if c.get("type") == "text" else f"[{c.get('type', 'content')}]" for c in r.get("content", [])]
        out = "\n".join(parts) or json.dumps(r.get("structuredContent", r))[:2000]
        return ("Tool error: " if r.get("isError") else "") + out

    def stop(self) -> None:
        p, self.proc, self.tools = self.proc, None, None
        if p and p.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=NOWIN)
            else:
                p.terminate()


class McpManager:
    def __init__(self, path):
        self.path = Path(path)
        self.servers: dict = {}

    def config(self) -> dict:
        try:
            return json.loads(self.path.read_text("utf-8")).get("mcpServers", {})
        except (OSError, ValueError, AttributeError):
            return {}

    def names(self) -> list:
        return [n for n, c in self.config().items() if isinstance(c, dict) and not c.get("disabled")]

    def get(self, name: str) -> McpServer:
        cfg = self.config().get(name)
        if not isinstance(cfg, dict) or cfg.get("disabled"):
            raise KeyError(f"No MCP server named '{name}'. Available: {', '.join(self.names()) or 'none'}")
        s = self.servers.get(name)
        if s and s.cfg != cfg:      # config was edited: restart with the new settings
            s.stop()
            s = None
        if not s:
            s = self.servers[name] = McpServer(name, cfg)
        return s

    def auto_approved(self, server: str, tool: str) -> bool:
        cfg = self.config().get(server, {})
        return isinstance(cfg, dict) and any(fnmatch.fnmatch(tool, p) for p in cfg.get("autoApprove", []))

    def status(self) -> list:
        return [{"name": n, "running": n in self.servers and self.servers[n].running(),
                 "command": str(c.get("command", "")) if isinstance(c, dict) else ""}
                for n, c in self.config().items()]

    def stop(self, name: str) -> None:
        if name in self.servers:
            self.servers[name].stop()

    def stop_all(self) -> None:
        for s in self.servers.values():
            s.stop()
