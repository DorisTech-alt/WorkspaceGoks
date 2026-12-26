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


def choose_companion_port(port: int) -> int:
    """Choose a separate HTTPS listener port for the Android companion."""
    candidate = port + 1
    if candidate < 65536 and port_free(candidate):
        return candidate
    with socket.socket() as server_socket:
        server_socket.bind(("0.0.0.0", 0))
        selected = server_socket.getsockname()[1]
    if selected == port:
        raise RuntimeError("Could not choose a separate companion HTTPS port.")
    return selected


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
    os.environ["PORT"] = str(port)
    remote_port = choose_companion_port(port)
    os.environ["REMOTE_PORT"] = str(remote_port)
    url = f"http://127.0.0.1:{port}"
    uv = None
    remote_uv = None
    if not attach:
        ensure_ollama()
        import uvicorn
        import server
        import remote_tls

        certificate_path, _encrypted_key_path = remote_tls.ensure_certificate()
        runtime_key_path = remote_tls.create_runtime_key_file()
        try:
            desktop_config = uvicorn.Config(
                server.app, host="127.0.0.1", port=port,
                log_level="warning", log_config=None,
            )
            tls_config = uvicorn.Config(
                server.app, host="0.0.0.0", port=remote_port,
                log_level="warning", log_config=None,
                ssl_certfile=certificate_path, ssl_keyfile=runtime_key_path,
                lifespan="off",
            )
            # Load the TLS context while the temporary plaintext key exists,
            # then remove that file. The persisted Windows key is DPAPI-protected.
            tls_config.load()
        finally:
            try:
                Path(runtime_key_path).unlink(missing_ok=True)
            except OSError:
                pass

        startup_errors = {"desktop": None, "companion": None}

        def run_listener(listener, label):
            try:
                listener.run()
            except BaseException as exc:
                startup_errors[label] = f"{type(exc).__name__}: {exc}"
                print(f"{label.capitalize()} listener failed: {startup_errors[label]}", flush=True)

        uv = uvicorn.Server(desktop_config)
        remote_uv = uvicorn.Server(tls_config)
        desktop_thread = threading.Thread(
            target=run_listener, args=(uv, "desktop"),
            daemon=True, name="workbench-local-http",
        )
        companion_thread = threading.Thread(
            target=run_listener, args=(remote_uv, "companion"),
            daemon=True, name="workbench-companion-https",
        )
        desktop_thread.start()
        companion_thread.start()

        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if uv.started and remote_uv.started:
                break
            if startup_errors["desktop"] or not desktop_thread.is_alive():
                break
            if startup_errors["companion"] or not companion_thread.is_alive():
                break
            time.sleep(0.1)

        if not uv.started:
            uv.should_exit = True
            remote_uv.should_exit = True
            desktop_detail = startup_errors["desktop"] or (
                "listener thread exited before reporting ready"
                if not desktop_thread.is_alive()
                else "listener did not become ready within 15 seconds"
            )
            companion_detail = startup_errors["companion"] or (
                "listener thread exited before reporting ready"
                if not companion_thread.is_alive()
                else "listener did not become ready within 15 seconds"
            )
            raise RuntimeError(
                "Workbench desktop listener failed to start. "
                f"Desktop: {desktop_detail}. Companion: {companion_detail}. "
                "See workbench.log for the full startup details."
            )

        if not remote_uv.started:
            remote_uv.should_exit = True
            companion_detail = startup_errors["companion"] or (
                "listener thread exited before reporting ready"
                if not companion_thread.is_alive()
                else "listener did not become ready within 15 seconds"
            )
            print(
                "Companion listener is unavailable; the desktop app will continue. "
                f"Reason: {companion_detail}. See workbench.log for details.",
                flush=True,
            )
            remote_uv = None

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
        uv.should_exit = True
    if remote_uv:
        remote_uv.should_exit = True
    if uv or remote_uv:
        time.sleep(1.5)


if __name__ == "__main__":
    main()
