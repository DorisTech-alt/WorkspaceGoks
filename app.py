"""Workbench desktop launcher: starts the local server and shows it in its own window.

Run from source with:  python app.py   (add --no-window to run the server only)
"""
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

import paths

if paths.FROZEN:   # a windowed exe has no console, so send all output to a log file
    sys.stdout = sys.stderr = open(paths.DATA / "workbench.log", "a", buffering=1, encoding="utf-8")

DEFAULT_PORT = 8765
OLLAMA = os.getenv("OLLAMA_URL", "http://localhost:11434")


def get(url: str, timeout: float = 1.5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.read()
    except Exception:
        return None


def port_free(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) != 0


def choose_port():
    """Returns (port, already_running). Reuses a running Workbench instead of starting a second server."""
    if port_free(DEFAULT_PORT):
        return DEFAULT_PORT, False
    body = get(f"http://127.0.0.1:{DEFAULT_PORT}/api/status")
    if body and b'"workspace"' in body:
        return DEFAULT_PORT, True
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1], False


def ensure_ollama() -> None:
    """If Ollama is installed but not running, start it. Two models can stay loaded at once."""
    if get(f"{OLLAMA}/api/tags"):
        return
    exe = shutil.which("ollama")
    if not exe:
        guess = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
        exe = str(guess) if guess.exists() else None
    if not exe:
        return
    os.environ.setdefault("OLLAMA_MAX_LOADED_MODELS", "2")
    subprocess.Popen([exe, "serve"], creationflags=paths.NOWIN, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        if get(f"{OLLAMA}/api/tags"):
            return
        time.sleep(0.25)


def show_window(url: str) -> None:
    try:
        import webview
        webview.create_window("Workbench", url, width=1280, height=820, min_size=(900, 600))
        try:   # keep saved preferences between launches
            webview.start(private_mode=False, storage_path=str(paths.DATA / "webview"))
        except TypeError:
            webview.start()
        return
    except Exception as e:
        print("Native window unavailable, using the browser instead:", e)
    webbrowser.open(url)
    try:
        import tkinter as tk
        root = tk.Tk()
        root.title("Workbench")
        root.geometry("340x130")
        tk.Label(root, text="Workbench is open in your browser.\nClose this window to quit.", pady=18).pack()
        tk.Button(root, text="Quit", command=root.destroy).pack()
        root.mainloop()
    except Exception:
        while True:
            time.sleep(3600)


def main() -> None:
    port, attach = choose_port()
    os.environ["PORT"] = str(port)          # the server's host check reads this
    url = f"http://127.0.0.1:{port}"
    uv = None
    if not attach:
        ensure_ollama()
        import uvicorn
        import server
        uv = uvicorn.Server(uvicorn.Config(server.app, host="127.0.0.1", port=port, log_level="warning", log_config=None))
        threading.Thread(target=uv.run, daemon=True).start()
        for _ in range(100):
            if uv.started:
                break
            time.sleep(0.1)
    if "--no-window" in sys.argv:
        print(url, flush=True)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
    else:
        show_window(url)
    if uv:
        uv.should_exit = True   # lets the server stop MCP servers and background processes cleanly
        time.sleep(1.5)


if __name__ == "__main__":
    main()
