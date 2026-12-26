"""Isolated Python execution for Learning Academy (Docker required; no host fallback)."""
import json
import os
import shutil
import subprocess
import threading
import time
import uuid

MAX_SOURCE = 4000
MAX_OUTPUT = 12000
MAX_SECONDS = 20
DEFAULT_IMAGE = "workspacegoks-academy-python:3.12"

_WRAPPER = r"""
import sys, resource, signal, socket, subprocess, os
class LimitedWriter:
    def __init__(self, limit=12000):
        self.limit = limit
        self.parts = []
        self.size = 0
    def write(self, value):
        remaining = self.limit - self.size
        if remaining > 0:
            piece = value[:remaining]
            self.parts.append(piece)
            self.size += len(piece)
        return len(value)
    def flush(self):
        pass
    def isatty(self):
        return False
out = LimitedWriter()
err = LimitedWriter()
sys.stdout = out
sys.stderr = err
resource.setrlimit(resource.RLIMIT_CPU, (12, 12))
resource.setrlimit(resource.RLIMIT_FSIZE, (1048576, 1048576))
resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
resource.setrlimit(resource.RLIMIT_AS, (805306368, 805306368))
def stop(*args):
    raise TimeoutError("Your code ran for too long.")
signal.signal(signal.SIGALRM, stop)
signal.alarm(15)
def audit(event, args):
    if event.startswith(("socket.", "subprocess.", "os.system", "os.spawn", "os.fork", "os.exec", "os.posix_spawn", "os.kill", "pty.spawn")):
        raise PermissionError("Network and operating-system access are disabled in this exercise.")
sys.addaudithook(audit)
source = sys.stdin.read(4001)
if len(source) > 4000:
    raise ValueError("Code is too long (maximum 4,000 characters).")
try:
    exec(compile(source, "<academy-exercise>", "exec"), {"__name__": "__main__"})
finally:
    sys.__stdout__.write("".join(out.parts))
    sys.__stderr__.write("".join(err.parts))
"""

def _docker_binary():
    configured = os.getenv("ACADEMY_DOCKER", "docker")
    return shutil.which(configured)


def _capture_stream(stream, limit, parts, output_limited):
    """Drain a Docker pipe while retaining no more than the configured limit."""
    captured = 0
    try:
        while True:
            chunk = stream.read(4096)
            if not chunk:
                return
            remaining = limit - captured
            if len(chunk) > remaining:
                if remaining > 0:
                    parts.append(chunk[:remaining])
                output_limited.set()
                return
            parts.append(chunk)
            captured += len(chunk)
    except (OSError, ValueError):
        return


def _remove_container(binary, container_name):
    """Best-effort cleanup, including after the Docker CLI itself is killed."""
    try:
        subprocess.run(
            [binary, "rm", "--force", container_name],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        pass


def runner_status():
    binary = _docker_binary()
    if not binary:
        return {"available": False, "message": "Python practice needs Docker Desktop or Docker Engine. No code is run on your computer directly."}
    image = os.getenv("ACADEMY_PYTHON_IMAGE", DEFAULT_IMAGE)
    try:
        check = subprocess.run([binary, "image", "inspect", image], capture_output=True,
                               text=True, timeout=3, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return {"available": False, "message": "Docker could not be checked. Start Docker and try again."}
    if check.returncode != 0:
        return {"available": False, "message": "The isolated Python lesson image is not installed. Ask an administrator to install the approved Academy image."}
    return {"available": True, "message": "Isolated Python practice is ready."}


def run_student_code(source):
    if not isinstance(source, str) or not source.strip():
        raise ValueError("Write some Python code first.")
    if len(source) > MAX_SOURCE:
        raise ValueError("Code is too long (maximum 4,000 characters).")
    binary = _docker_binary()
    if not binary:
        raise RuntimeError("Docker is required for safe Python practice. Install and start Docker; the app will not run student code directly.")
    image = os.getenv("ACADEMY_PYTHON_IMAGE", DEFAULT_IMAGE)
    status = runner_status()
    if not status["available"]:
        raise RuntimeError(status["message"])

    container_name = "goks-academy-" + uuid.uuid4().hex
    command = [
        binary, "run", "--rm", "--name", container_name, "-i",
        "--network", "none", "--read-only",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--pids-limit", "32", "--memory", "768m", "--memory-swap", "768m",
        "--cpus", "1", "--user", "65534:65534",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
        "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "PYTHONUNBUFFERED=1",
        "--env", "MPLBACKEND=Agg", "--env", "MPLCONFIGDIR=/tmp/matplotlib",
        "--env", "XDG_CACHE_HOME=/tmp/cache", "--env", "HOME=/tmp",
        "--env", "OPENBLAS_NUM_THREADS=1", "--env", "OMP_NUM_THREADS=1",
        "--env", "MKL_NUM_THREADS=1", image,
        "python", "-I", "-c", _WRAPPER
    ]

    started = time.monotonic()
    process = None
    stdout_parts = []
    stderr_parts = []
    output_limited = threading.Event()
    stdout_reader = None
    stderr_reader = None
    timed_out = False

    try:
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        stdout_reader = threading.Thread(
            target=_capture_stream,
            args=(process.stdout, MAX_OUTPUT, stdout_parts, output_limited),
            daemon=True,
        )
        stderr_reader = threading.Thread(
            target=_capture_stream,
            args=(process.stderr, MAX_OUTPUT, stderr_parts, output_limited),
            daemon=True,
        )
        stdout_reader.start()
        stderr_reader.start()

        try:
            process.stdin.write(source)
            process.stdin.close()
        except (BrokenPipeError, OSError, ValueError):
            pass

        deadline = time.monotonic() + MAX_SECONDS
        while process.poll() is None:
            if output_limited.is_set():
                break
            if time.monotonic() >= deadline:
                timed_out = True
                break
            time.sleep(0.05)

        if (timed_out or output_limited.is_set()) and process.poll() is None:
            process.kill()

        try:
            exit_code = process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            exit_code = process.wait(timeout=2)

        stdout_reader.join(timeout=2)
        stderr_reader.join(timeout=2)

        if timed_out:
            raise TimeoutError("Your code exceeded the 20-second execution limit. Check for a loop that never ends.")

        return {
            "stdout": "".join(stdout_parts),
            "stderr": "".join(stderr_parts),
            "exit_code": exit_code,
            "duration_ms": round((time.monotonic() - started) * 1000),
            "truncated": output_limited.is_set(),
        }
    except TimeoutError:
        raise
    except OSError:
        raise RuntimeError("Docker could not start the isolated Python environment.")
    finally:
        if process is not None and process.poll() is None:
            try:
                process.kill()
                process.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                pass
        for stream in (
            process.stdin if process is not None else None,
            process.stdout if process is not None else None,
            process.stderr if process is not None else None,
        ):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
        for reader in (stdout_reader, stderr_reader):
            if reader is not None:
                reader.join(timeout=1)
        _remove_container(binary, container_name)
