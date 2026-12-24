"""Isolated Python execution for Learning Academy (Docker required; no host fallback)."""
import json
import os
import shutil
import subprocess
import time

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
    if event.startswith(("socket.", "subprocess.", "os.system", "os.spawn", "os.fork", "os.exec", "os.posix_spawn", "os.kill", "pty.spawn", "ctypes.")):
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
    command = [
        binary, "run", "--rm", "-i", "--network", "none", "--read-only",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--pids-limit", "32", "--memory", "768m", "--memory-swap", "768m",
        "--cpus", "1", "--user", "65534:65534",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
        "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "PYTHONUNBUFFERED=1", "--env", "MPLBACKEND=Agg", "--env", "MPLCONFIGDIR=/tmp/matplotlib", "--env", "XDG_CACHE_HOME=/tmp/cache", "--env", "HOME=/tmp", "--env", "OPENBLAS_NUM_THREADS=1", "--env", "OMP_NUM_THREADS=1", "--env", "MKL_NUM_THREADS=1", image,
        "python", "-I", "-S", "-c", _WRAPPER
    ]
    started = time.monotonic()
    try:
        result = subprocess.run(command, input=source, capture_output=True, text=True,
                                timeout=MAX_SECONDS, check=False)
    except subprocess.TimeoutExpired:
        raise TimeoutError("Your code exceeded the 8-second safety limit. Check for a loop that never ends.")
    except OSError:
        raise RuntimeError("Docker could not start the isolated Python environment.")
    stdout = (result.stdout or "")[:MAX_OUTPUT]
    stderr = (result.stderr or "")[:MAX_OUTPUT]
    return {
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": result.returncode,
        "duration_ms": round((time.monotonic() - started) * 1000),
        "truncated": len(result.stdout or "") > MAX_OUTPUT or len(result.stderr or "") > MAX_OUTPUT,
    }
