"""Post-change validation and narrowly scoped, approval-gated recovery for Goks.

Automatic checks are static and bounded. Project-defined test commands are only
listed as pending until the user explicitly approves the selected commands.
"""
from __future__ import annotations

import ast
import hashlib
import html.parser
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

import governance
from paths import DATA, NOWIN

ROOT = DATA / "governance" / "validation"
RUNS = ROOT / "runs"
ROOT.mkdir(parents=True, exist_ok=True)
RUNS.mkdir(parents=True, exist_ok=True)
SKIP_DIRS = {".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".dart_tool", "build", "dist", "coverage", ".next", ".nuxt", "target", "vendor", ".idea", ".vscode"}
SECRET_NAMES = {".env", ".env.local", ".env.production", ".netrc", ".pgpass", ".git-credentials", "credentials.json", "secrets.json", "id_rsa", "id_ed25519", ".npmrc", ".pypirc", "login data", "cookies", "web data", "local state", "key4.db", "logins.json"}
TEXT_EXTENSIONS = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".json", ".html", ".htm", ".css", ".scss", ".md", ".toml", ".yaml", ".yml", ".xml", ".sh", ".bat", ".ps1", ".dart", ".go", ".rs", ".java", ".cs", ".php", ".rb"}
TOKEN_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{40,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{30,}\b"),
]


def _now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _safe_id(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "-", str(value or "")).strip("-")[:80] or "validation"


def _write_record(record: dict) -> None:
    target = RUNS / f"{_safe_id(record['id'])}.json"
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", "utf-8")
    tmp.replace(target)


def _read_record(run_id: str) -> dict | None:
    try:
        return json.loads((RUNS / f"{_safe_id(run_id)}.json").read_text("utf-8"))
    except (OSError, ValueError):
        return None


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def project_root_for_file(file_path: Path, workspace: Path | None = None) -> Path:
    """Find a bounded project root, preferring the active workspace and VCS root."""
    file_path = file_path.expanduser().resolve()
    start = file_path if file_path.is_dir() else file_path.parent
    if workspace:
        ws = workspace.expanduser().resolve()
        if _is_within(start, ws):
            return ws
    markers = {"pyproject.toml", "package.json", "pubspec.yaml", "go.mod", "cargo.toml", "project.godot", "composer.json", "pom.xml", "build.gradle", "build.gradle.kts", "*.sln"}
    for parent in (start, *start.parents):
        if (parent / ".git").exists() or any((parent / m).is_file() for m in markers if not m.startswith("*")) or any(parent.glob("*.sln")):
            return parent
        if parent == parent.parent:
            break
    return start


def _relative_file(project: Path, file_path: Path) -> str:
    project = project.resolve()
    file_path = file_path.resolve()
    if not _is_within(file_path, project) or file_path == project:
        raise ValueError("The changed file must be inside its project folder.")
    rel = file_path.relative_to(project).as_posix()
    p = PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts or any(part.lower() in SECRET_NAMES or part.lower().startswith(".env") or part.lower() in {".ssh", ".aws", ".gnupg", ".kube", ".docker", ".azure"} for part in p.parts):
        raise ValueError("This file is protected and cannot be included in an edit checkpoint.")
    if file_path.suffix.lower() in {".pem", ".key", ".p12", ".pfx", ".jks", ".keystore"}:
        raise ValueError("This file is protected and cannot be included in an edit checkpoint.")
    return rel


def prepare_change(project: Path, file_path: Path) -> str:
    """Create the pre-edit snapshot before the first write in this change session."""
    project = project.expanduser().resolve()
    file_path = file_path.expanduser().resolve()
    if not project.is_dir():
        raise ValueError("The project folder does not exist; the edit was stopped before changing a file.")
    rel = _relative_file(project, file_path)
    existed = file_path.is_file()
    # A single open session preserves the original pre-edit state across related edits.
    candidates = []
    for p in RUNS.glob("*.json"):
        try:
            r = json.loads(p.read_text("utf-8"))
        except (OSError, ValueError):
            continue
        if Path(r.get("project", "")).resolve() == project and r.get("session_state") == "open":
            if time.time() - float(r.get("updated_epoch", 0)) < 6 * 60 * 60:
                candidates.append(r)
    record = max(candidates, key=lambda x: x.get("updated_epoch", 0)) if candidates else None
    if record is None:
        checkpoint = governance.create_checkpoint(project)
        included = set(checkpoint.get("included_files", []))
        if existed and rel not in included:
            raise ValueError("A safe pre-edit backup could not include this existing file. The edit was blocked to protect the original.")
        rid = "validation-" + time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
        record = {
            "id": rid, "project": str(project), "created": _now(), "updated": _now(), "updated_epoch": time.time(),
            "session_state": "open", "status": "collecting_changes", "pre_change_checkpoint": checkpoint["id"],
            "changes": {}, "reports": [], "latest_report": None,
            "rollback_available": True,
            "note": "A pre-edit ZIP checkpoint was created before the first tracked file change."
        }
        governance.audit("automatic pre-edit checkpoint created", 3, "success", {"validation_id": rid, "checkpoint": checkpoint["id"], "project": str(project)})
    if rel not in record["changes"]:
        record["changes"][rel] = {"path": rel, "existed_before": existed}
    record["updated"] = _now(); record["updated_epoch"] = time.time(); record["status"] = "collecting_changes"
    _write_record(record)
    return record["id"]


def session_for_file(file_path: Path, workspace: Path | None = None) -> str | None:
    project = project_root_for_file(file_path, workspace)
    rows = []
    for p in RUNS.glob("*.json"):
        try:
            r = json.loads(p.read_text("utf-8"))
        except (OSError, ValueError):
            continue
        if Path(r.get("project", "")).resolve() == project and r.get("session_state") == "open":
            rows.append(r)
    return max(rows, key=lambda x: x.get("updated_epoch", 0))["id"] if rows else None



def _snapshot_project_files(project: Path) -> dict[str, str]:
    """Hash checkpoint-eligible files without retaining their contents."""
    skip = {".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".dart_tool", "build", "dist", "coverage", ".next", ".nuxt", "target", "vendor", ".idea", ".vscode", ".ssh", ".aws", ".gnupg", ".kube", ".docker", ".azure"}
    secret_pattern = re.compile(rb"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|(?i:api[_-]?key|password|secret|token)\s*[:=]\s*[\"'][^\"']{8,})")
    result: dict[str, str] = {}
    count = 0
    for base, dirs, files in os.walk(project, followlinks=False):
        dirs[:] = [d for d in dirs if d.lower() not in skip and not (Path(base) / d).is_symlink()]
        for name in files:
            f = Path(base) / name
            parts = [part.lower() for part in f.relative_to(project).parts]
            if f.is_symlink() or any(x in skip or x in SECRET_NAMES or x.startswith('.env') or x.endswith(('.pem', '.key', '.p12', '.pfx', '.jks', '.keystore')) for x in parts):
                continue
            try:
                if f.stat().st_size > 25_000_000:
                    continue
                data = f.read_bytes()
                if secret_pattern.search(data):
                    continue
                result[f.relative_to(project).as_posix()] = hashlib.sha256(data).hexdigest()
                count += 1
                if count >= 5000:
                    return result
            except OSError:
                continue
    return result


def begin_command_change(project: Path) -> dict:
    """Create a recovery point and baseline before an approved shell command."""
    project = project.expanduser().resolve()
    if not project.is_dir():
        raise ValueError("The project folder does not exist; the command was stopped before it ran.")
    checkpoint = governance.create_checkpoint(project)
    before = _snapshot_project_files(project)
    return {"project": str(project), "checkpoint": checkpoint, "before": before, "started": _now()}


def finish_command_change(context: dict, command_label: str = "approved shell command") -> str | None:
    """Record files changed by an approved command so validation and rollback can cover them."""
    project = Path(context["project"]).resolve()
    before = context.get("before") or {}
    after = _snapshot_project_files(project)
    changed = sorted(rel for rel in set(before) | set(after) if before.get(rel) != after.get(rel))
    if not changed:
        return None
    checkpoint = context["checkpoint"]
    included = set(checkpoint.get("included_files", []))
    changes = {rel: {"path": rel, "existed_before": rel in before} for rel in changed}
    unsafe_existing = [rel for rel in changed if rel in before and rel not in included]
    rid = "validation-" + time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
    record = {
        "id": rid, "project": str(project), "created": context.get("started", _now()), "updated": _now(), "updated_epoch": time.time(),
        "session_state": "open", "status": "collecting_changes", "pre_change_checkpoint": checkpoint["id"],
        "changes": changes, "reports": [], "latest_report": None,
        "rollback_available": not bool(unsafe_existing), "external_command": True,
        "external_command_label": governance.redact_text(command_label)[:240],
        "tracking_warnings": (["Some changed existing files were excluded from the safe checkpoint (for example because they may contain credentials or exceed backup limits). Automatic rollback is disabled for this session."] if unsafe_existing else []),
        "note": "Changes made by an approved shell command were detected from before/after file fingerprints. Only checkpoint-eligible files inside the selected project are tracked."
    }
    _write_record(record)
    governance.audit("shell command project changes detected", 3, "success" if not unsafe_existing else "warning",
                     {"validation_id": rid, "project": str(project), "changed_files": len(changed), "rollback_available": record["rollback_available"]})
    return rid


def record_external_tool_operation(project: Path, server: str, tool: str) -> str:
    """Record a mutating remote tool call; local checkpoints cannot undo remote side effects."""
    project = project.expanduser().resolve()
    rid = "validation-" + time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
    label = f"{server}.{tool}"
    report = {"id": uuid.uuid4().hex[:12], "created": _now(), "status": "external_change_review_required",
              "checks": [], "tests": [], "approved_test_runs": [],
              "warnings": ["A connected external tool performed an operation classified as potentially mutating. Its remote effects are not covered by local file checkpoints; inspect the remote result and provider audit history before declaring completion."],
              "summary": f"External operation recorded: {governance.redact_text(label)}. Remote changes require provider-side verification; local rollback is unavailable.",
              "can_declare_validated": False, "can_declare_fully_tested": False, "external_operation": True}
    record = {"id": rid, "project": str(project), "created": _now(), "updated": _now(), "updated_epoch": time.time(),
              "session_state": "closed", "status": report["status"], "pre_change_checkpoint": None, "changes": {},
              "reports": [report], "latest_report": report, "rollback_available": False,
              "external_operation": {"server": governance.redact_text(server)[:100], "tool": governance.redact_text(tool)[:120], "remote_rollback_supported": False}}
    _write_record(record)
    governance.audit("external tool mutation recorded", 4, "warning", {"validation_id": rid, "server": server, "tool": tool})
    return rid

def _iter_project_files(project: Path, extensions: set[str] | None = None, max_files: int = 3000):
    count = 0
    for base, dirs, files in os.walk(project, followlinks=False):
        dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS and not (Path(base) / d).is_symlink()]
        for name in files:
            f = Path(base) / name
            if f.is_symlink() or name.lower().startswith(".env") or name.lower() in SECRET_NAMES or f.suffix.lower() in {".pem", ".key", ".p12", ".pfx", ".jks", ".keystore"}:
                continue
            if extensions is not None and f.suffix.lower() not in extensions:
                continue
            yield f
            count += 1
            if count >= max_files:
                return


def _check(name: str, category: str, status: str, summary: str, details: str = "", duration: float = 0.0) -> dict:
    return {"name": name, "category": category, "status": status, "summary": summary,
            "details": governance.redact_text(details)[:6000], "duration_seconds": round(duration, 2)}


class _LenientHTMLParser(html.parser.HTMLParser):
    """Tolerant parser with basic semantics checks; not a replacement for a browser audit."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.label_for = set()
        self.label_depth = 0
        self.issues = []
        self.pending_fields = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        line, column = self.getpos()
        element_id = values.get("id")
        if element_id:
            if element_id in self.ids:
                self.issues.append(f"Line {line}: duplicate id '{element_id}'.")
            self.ids.add(element_id)
        if tag == "label":
            self.label_depth += 1
            if values.get("for"): self.label_for.add(values["for"])
        if tag == "img" and "alt" not in values:
            self.issues.append(f"Line {line}: image element is missing alt text.")
        if tag in {"input", "select", "textarea"} and not (tag == "input" and values.get("type", "").lower() == "hidden"):
            named = any(values.get(k) for k in ("aria-label", "aria-labelledby", "title"))
            wrapped = self.label_depth > 0
            if not named and not wrapped and not element_id:
                self.issues.append(f"Line {line}: {tag} control has no accessible name or label.")
            elif not named and not wrapped and element_id:
                self.pending_fields.append((line, tag, element_id))

    def handle_endtag(self, tag):
        if tag == "label" and self.label_depth:
            self.label_depth -= 1

    def finish_issues(self):
        # Label associations can appear before or after their controls.
        for line, tag, element_id in self.pending_fields:
            if element_id not in self.label_for:
                self.issues.append(f"Line {line}: {tag} control id '{element_id}' has no associated label or accessible name.")
        return list(self.issues)


def _safe_checks(project: Path) -> tuple[list[dict], list[dict], list[str]]:
    checks: list[dict] = []
    warnings: list[str] = []
    started = time.monotonic()
    py_files = list(_iter_project_files(project, {".py"}, 1200))
    if py_files:
        errors = []
        for f in py_files:
            try:
                source = f.read_text("utf-8", errors="replace")
                ast.parse(source, filename=str(f))
            except (OSError, SyntaxError, ValueError) as exc:
                errors.append(f"{f.relative_to(project)}: {getattr(exc, 'lineno', '?')}:{getattr(exc, 'offset', '?')} {str(exc)[:220]}")
        checks.append(_check("Python syntax", "static", "failed" if errors else "passed",
                             f"{len(errors)} Python syntax error(s) across {len(py_files)} file(s)." if errors else f"Parsed {len(py_files)} Python file(s) successfully.", "\n".join(errors), time.monotonic() - started))
    else:
        checks.append(_check("Python syntax", "static", "not_applicable", "No Python files found."))

    json_start = time.monotonic(); json_files = list(_iter_project_files(project, {".json"}, 1200)); json_errors = []
    for f in json_files:
        try:
            json.loads(f.read_text("utf-8"))
        except (OSError, ValueError) as exc:
            json_errors.append(f"{f.relative_to(project)}: {str(exc)[:220]}")
    checks.append(_check("JSON validity", "static", "failed" if json_errors else ("passed" if json_files else "not_applicable"),
                         f"{len(json_errors)} invalid JSON file(s) across {len(json_files)} file(s)." if json_errors else (f"Parsed {len(json_files)} JSON file(s) successfully." if json_files else "No JSON files found."),
                         "\n".join(json_errors), time.monotonic() - json_start))

    js_files = list(_iter_project_files(project, {".js", ".mjs", ".cjs"}, 400))
    inline_scripts = []
    script_pattern = re.compile(r"<script\b([^>]*)>([\s\S]*?)</script\s*>", re.I)
    for html_file in _iter_project_files(project, {".html", ".htm"}, 300):
        try: html_text = html_file.read_text("utf-8", errors="replace")
        except OSError: continue
        for index, match in enumerate(script_pattern.finditer(html_text), 1):
            attrs, source = match.group(1), match.group(2)
            if not source.strip() or re.search(r"(?i)\bsrc\s*=", attrs): continue
            script_type = re.search(r"(?i)\btype\s*=\s*['\"]([^'\"]+)", attrs)
            mime = script_type.group(1).lower() if script_type else "text/javascript"
            if mime not in {"text/javascript", "application/javascript", "module"}: continue
            inline_scripts.append((html_file, index, source, mime == "module"))
    node = shutil.which("node")
    if (js_files or inline_scripts) and node:
        js_errors = []; js_start = time.monotonic()
        for f in js_files:
            try:
                p = subprocess.run([node, "--check", str(f)], cwd=project, capture_output=True, text=True,
                                   errors="replace", timeout=12, creationflags=NOWIN)
                if p.returncode:
                    js_errors.append(f"{f.relative_to(project)}: {(p.stderr or p.stdout).strip()[:400]}")
            except subprocess.TimeoutExpired:
                js_errors.append(f"{f.relative_to(project)}: syntax check timed out after 12 seconds")
        for html_file, index, source, is_module in inline_scripts:
            args = [node, "--check"] + (["--input-type=module"] if is_module else []) + ["-"]
            try:
                p = subprocess.run(args, cwd=project, input=source, capture_output=True, text=True,
                                   errors="replace", timeout=12, creationflags=NOWIN)
                if p.returncode:
                    js_errors.append(f"{html_file.relative_to(project)} inline script {index}: {(p.stderr or p.stdout).strip()[:400]}")
            except subprocess.TimeoutExpired:
                js_errors.append(f"{html_file.relative_to(project)} inline script {index}: syntax check timed out after 12 seconds")
        total_js = len(js_files) + len(inline_scripts)
        checks.append(_check("JavaScript syntax", "static", "failed" if js_errors else "passed",
                             f"{len(js_errors)} JavaScript syntax error(s) across {total_js} source block(s)." if js_errors else f"Checked {len(js_files)} JavaScript file(s) and {len(inline_scripts)} inline script(s) with Node.js.",
                             "\n".join(js_errors), time.monotonic() - js_start))
    elif js_files or inline_scripts:
        checks.append(_check("JavaScript syntax", "static", "skipped", f"Found {len(js_files)} JavaScript file(s) and {len(inline_scripts)} inline script(s), but Node.js is not installed."))
        warnings.append("JavaScript syntax could not be checked because Node.js is missing.")
    else:
        checks.append(_check("JavaScript syntax", "static", "not_applicable", "No JavaScript files or inline script blocks found."))

    html_files = list(_iter_project_files(project, {".html", ".htm"}, 300)); html_errors=[]; html_start=time.monotonic()
    for f in html_files:
        try:
            parser = _LenientHTMLParser(); parser.feed(f.read_text("utf-8", errors="replace")); parser.close()
            html_errors.extend(f"{f.relative_to(project)}: {issue}" for issue in parser.finish_issues())
        except Exception as exc:
            html_errors.append(f"{f.relative_to(project)}: {str(exc)[:220]}")
    checks.append(_check("HTML accessibility semantics", "accessibility", "failed" if html_errors else ("passed" if html_files else "not_applicable"),
                         f"Found {len(html_errors)} basic HTML accessibility or markup issue(s) across {len(html_files)} file(s)." if html_errors else (f"Checked {len(html_files)} HTML file(s) for duplicate IDs, image alt text and labelled form controls; this is not a full browser or screen-reader test." if html_files else "No HTML files found."),
                         "\n".join(html_errors), time.monotonic() - html_start))

    secret_start = time.monotonic(); secret_hits=[]; scanned=0
    for f in _iter_project_files(project, TEXT_EXTENSIONS, 1800):
        try:
            if f.stat().st_size > 1_500_000: continue
            body=f.read_text("utf-8", errors="replace")
            for pattern in TOKEN_PATTERNS:
                match=pattern.search(body)
                if match:
                    secret_hits.append(f"{f.relative_to(project)}: credential-like material detected ({pattern.pattern[:45]}…)")
                    break
            scanned += 1
        except OSError:
            continue
    checks.append(_check("Credential exposure scan", "security", "failed" if secret_hits else "passed",
                         f"Potential credential material found in {len(secret_hits)} file(s)." if secret_hits else f"Scanned {scanned} text file(s); no high-confidence token patterns found.",
                         "\n".join(secret_hits), time.monotonic() - secret_start))
    if secret_hits:
        warnings.append("Potential credentials were found in project source. Review the affected files; values are not shown in this report.")
    return checks, _test_suggestions(project), warnings


def _test_suggestions(project: Path) -> list[dict]:
    """Discover existing project tests without executing project-defined code."""
    items: list[dict] = []
    def add(key: str, label: str, command: list[str], why: str, timeout: int = 180):
        items.append({"id": key, "label": label, "command": command, "display_command": " ".join(command),
                      "reason": why, "requires_approval": True, "timeout_seconds": timeout, "status": "pending_approval"})

    python_tests = any(project.glob("test_*.py")) or any(project.glob("*_test.py")) or (project / "tests").is_dir()
    if python_tests:
        if importlib.util.find_spec("pytest"):
            add("python-pytest", "Python test suite", [sys.executable, "-m", "pytest", "-q"], "Runs the project's pytest tests.")
        else:
            add("python-unittest", "Python unittest discovery", [sys.executable, "-m", "unittest", "discover", "-v"], "Runs standard-library unittest discovery.")

    package = project / "package.json"
    if package.is_file():
        try:
            pkg = json.loads(package.read_text("utf-8")); scripts = pkg.get("scripts") or {}
            pm = "pnpm" if (project / "pnpm-lock.yaml").exists() else "yarn" if (project / "yarn.lock").exists() else "npm"
            if "test" in scripts and shutil.which(pm):
                add("javascript-test", "JavaScript / TypeScript test script", [pm, "test"], "Runs the test script defined in package.json.")
            for script in ("typecheck", "lint", "build"):
                if script in scripts and shutil.which(pm):
                    add("javascript-" + script, "JavaScript project " + script, [pm, "run", script], f"Runs the project's {script} script.")
        except (OSError, ValueError):
            pass

    if (project / "pubspec.yaml").is_file() and (project / "test").is_dir() and shutil.which("flutter"):
        add("flutter-test", "Flutter test suite", [shutil.which("flutter"), "test"], "Runs the project's Flutter tests.", 300)
    has_go_tests = any(f.name.endswith("_test.go") for f in _iter_project_files(project, {".go"}, 1200))
    if (project / "go.mod").is_file() and shutil.which("go") and has_go_tests:
        add("go-test", "Go test suite", [shutil.which("go"), "test", "./..."], "Builds and runs Go tests; project build steps may execute.", 300)
    if (project / "Cargo.toml").is_file() and shutil.which("cargo") and (project / "tests").exists():
        add("rust-test", "Rust test suite", [shutil.which("cargo"), "test", "--locked"], "Builds and runs Rust tests and may execute build scripts.", 300)
    if any(project.glob("*.sln")) and shutil.which("dotnet"):
        add("dotnet-test", ".NET test suite", [shutil.which("dotnet"), "test", "--no-restore"], "Builds and runs .NET tests using already-restored dependencies.", 300)
    return items


def create_manual_validation(project: Path, change_source: str = "manual validation") -> str:
    project = project.expanduser().resolve()
    if not project.is_dir():
        raise ValueError("Project folder does not exist.")
    rid = "validation-" + time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
    record = {"id": rid, "project": str(project), "created": _now(), "updated": _now(), "updated_epoch": time.time(),
              "session_state": "closed", "status": "queued", "pre_change_checkpoint": None, "changes": {},
              "reports": [], "latest_report": None, "rollback_available": False,
              "change_source": str(change_source or "manual validation")[:120],
              "note": "Manual validation requested. Recovery, when available, is provided by the monitored-file snapshot system; this validation record itself has no pre-edit checkpoint."}
    _write_record(record)
    return rid

def run_validation(run_id: str) -> dict:
    record = _read_record(run_id)
    if not record:
        raise ValueError("Validation record not found.")
    project = Path(record["project"]).resolve()
    if not project.is_dir():
        raise ValueError("The project folder no longer exists.")
    checks, tests, warnings = _safe_checks(project)
    failures = [c for c in checks if c["status"] == "failed"]
    if failures:
        status = "failed"
    elif record.get("external_operation"):
        status = "external_change_review_required"
        warnings.append("Local static checks do not verify or reverse the remote operation. Confirm its outcome in the connected service and review its audit history.")
    elif tests:
        status = "awaiting_test_approval"
        warnings.append("Project-defined test and build commands were found. They have not been run; approve the commands you want Goks to execute.")
    else:
        status = "passed_with_limits"
        warnings.append("Static checks passed, but no recognized project test suite was detected. This does not prove application behavior.")
    warnings.extend(record.get("tracking_warnings") or [])
    report = {"id": uuid.uuid4().hex[:12], "created": _now(), "status": status, "checks": checks,
              "tests": tests, "warnings": warnings,
              "summary": _summary(status, checks, tests),
              "can_declare_validated": status == "passed_with_limits" and not record.get("external_operation"),
              "can_declare_fully_tested": False,
              "change_source": record.get("change_source") or ("approved shell command" if record.get("external_command") else "Goks file edit" if record.get("changes") else "manual validation"),
              "limitations": ["Automatic checks are syntax, structure and high-confidence credential-pattern checks; they are not a full security audit.",
                              "Project-defined test commands are not run without explicit user approval.",
                              "No real browser, mobile-device, accessibility screen-reader or platform build test is implied unless separately recorded."]}
    record["latest_report"] = report
    record.setdefault("reports", []).append(report)
    record["updated"] = _now(); record["updated_epoch"] = time.time()
    record["status"] = status
    if status in {"passed", "passed_with_limits"}:
        # Keep history for rollback discovery, but a later edit begins a new session.
        record["session_state"] = "closed"
    else:
        record["session_state"] = "open" if record.get("rollback_available") else "closed"
    _write_record(record)
    governance.audit("automatic project validation", 2, status, {"validation_id": run_id, "project": str(project), "checks": len(checks), "failures": len(failures), "test_commands": len(tests)})
    return {**record, "latest_report": report}


def _summary(status: str, checks: list[dict], tests: list[dict]) -> str:
    passed = sum(c["status"] == "passed" for c in checks)
    failed = sum(c["status"] == "failed" for c in checks)
    skipped = sum(c["status"] in {"skipped", "not_applicable"} for c in checks)
    if status == "failed": return f"Validation failed: {failed} check(s) need attention; {passed} check(s) passed. Do not declare the change complete."
    if status == "awaiting_test_approval": return f"Static checks passed ({passed}); {len(tests)} project test/build command(s) await your approval. Do not claim those tests passed yet."
    return f"Available automatic checks passed ({passed}); {skipped} checks were skipped or not applicable. No recognized test suite was found, so functional behavior remains unverified."


def run_approved_tests(run_id: str, command_ids: list[str]) -> dict:
    record = _read_record(run_id)
    if not record or not record.get("latest_report"):
        raise ValueError("Run validation before requesting project tests.")
    if not isinstance(command_ids, list) or not command_ids:
        raise ValueError("Select at least one test command to run.")
    report = record["latest_report"]
    tests = report.get("tests", [])
    selected = [t for t in tests if t["id"] in set(command_ids)]
    if len(selected) != len(set(command_ids)):
        raise ValueError("One or more selected test commands are not part of this validation report.")
    project = Path(record["project"]).resolve()
    if not project.is_dir(): raise ValueError("The project folder no longer exists.")

    env = os.environ.copy()
    secret_markers = ("TOKEN", "API_KEY", "SECRET", "PASSWORD", "CREDENTIAL", "AUTH", "AWS_", "AZURE_", "GOOGLE_", "GCP_", "OPENAI_", "ANTHROPIC_", "GITHUB_", "GITLAB_", "HF_", "HUGGINGFACE_", "SUPABASE_")
    for key in list(env):
        upper = key.upper()
        if any(mark in upper for mark in secret_markers): env.pop(key, None)
    results=[]
    for item in selected:
        argv = item.get("command") or []
        if not argv or any(not isinstance(x, str) or "\0" in x for x in argv):
            raise ValueError("The stored test command is invalid.")
        started = time.monotonic()
        try:
            proc = subprocess.run(argv, cwd=project, capture_output=True, text=True, errors="replace",
                                  timeout=min(max(int(item.get("timeout_seconds", 180)), 5), 360),
                                  creationflags=NOWIN, env=env, shell=False)
            ok = proc.returncode == 0
            output = governance.redact_text((proc.stdout or "") + (proc.stderr or ""))[-5000:]
            results.append({"id": item["id"], "label": item["label"], "status": "passed" if ok else "failed",
                            "exit_code": proc.returncode, "duration_seconds": round(time.monotonic()-started, 2),
                            "output": output})
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout or ""; err = exc.stderr or ""
            if isinstance(out, bytes): out = out.decode("utf-8", errors="replace")
            if isinstance(err, bytes): err = err.decode("utf-8", errors="replace")
            output = governance.redact_text(out + err)[-3000:]
            results.append({"id": item["id"], "label": item["label"], "status": "timed_out", "exit_code": None,
                            "duration_seconds": round(time.monotonic()-started, 2), "output": output})
        except OSError as exc:
            results.append({"id": item["id"], "label": item["label"], "status": "not_run", "exit_code": None,
                            "duration_seconds": round(time.monotonic()-started, 2), "output": governance.redact_text(str(exc))[:1000]})
    report.setdefault("approved_test_runs", []).extend(results)
    latest_by_id = {}
    for item in report["approved_test_runs"]:
        latest_by_id[item["id"]] = item
    pending = [t for t in tests if t["id"] not in latest_by_id]
    any_fail = any(x["status"] != "passed" for x in latest_by_id.values())
    if any_fail:
        report["status"] = "failed"
    elif pending:
        report["status"] = "awaiting_test_approval"
    else:
        report["status"] = "passed"
    report["summary"] = (f"Project test commands passed ({len(latest_by_id)})." if report["status"] == "passed" else
                         f"Project tests failed or did not finish: {sum(x['status'] != 'passed' for x in latest_by_id.values())} command(s) require attention." if any_fail else
                         f"Selected tests passed. {len(pending)} detected command(s) remain unapproved.")
    report["can_declare_validated"] = report["status"] == "passed"
    record["status"] = report["status"]; record["updated"] = _now(); record["updated_epoch"] = time.time()
    if record["status"] == "passed":
        record["session_state"] = "closed"
        report["can_declare_fully_tested"] = True
        report["can_declare_validated"] = True
    else:
        record["session_state"] = "open" if record.get("rollback_available") else "closed"
    _write_record(record)
    governance.audit("approved project tests", 2, report["status"], {"validation_id": run_id, "commands": [x["id"] for x in results]})
    return {**record, "latest_report": report}


def rollback(run_id: str, confirmed: bool = False) -> dict:
    if not confirmed:
        raise ValueError("Explicit rollback confirmation is required.")
    record = _read_record(run_id)
    if not record or not record.get("rollback_available") or not record.get("pre_change_checkpoint"):
        raise ValueError("No safe pre-edit checkpoint is available for this validation session.")
    project = Path(record["project"]).resolve()
    checkpoint_id = record["pre_change_checkpoint"]
    meta = next((x for x in governance.list_checkpoints() if x and x.get("id") == checkpoint_id), None)
    if not meta:
        raise ValueError("The original pre-edit checkpoint metadata is missing. No files were changed.")
    archive = Path(meta.get("path", "")).resolve()
    if not archive.is_file():
        raise ValueError("The original pre-edit checkpoint archive is missing. No files were changed.")
    # A full safety copy of the present state is made before restoring any changed file.
    safety = governance.create_checkpoint(project)
    restored = 0; removed = 0; failures = []
    with zipfile.ZipFile(archive, "r") as z:
        names = set(z.namelist())
        for rel, state in (record.get("changes") or {}).items():
            pp = PurePosixPath(rel)
            if pp.is_absolute() or ".." in pp.parts or not pp.parts:
                failures.append(f"Skipped unsafe path: {rel}"); continue
            target = (project / Path(*pp.parts)).resolve()
            if not _is_within(target, project) or target == project:
                failures.append(f"Skipped path outside the project: {rel}"); continue
            if any(part.lower() in SECRET_NAMES or part.lower().startswith(".env") for part in pp.parts) or target.suffix.lower() in {".pem", ".key", ".p12", ".pfx", ".jks", ".keystore"}:
                failures.append(f"Skipped protected path: {rel}"); continue
            if state.get("existed_before"):
                if rel not in names:
                    failures.append(f"Could not restore {rel}: it was not present in the safe checkpoint."); continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(rel)); restored += 1
            else:
                if target.is_file() and not target.is_symlink():
                    target.unlink(); removed += 1
                elif target.exists():
                    failures.append(f"Could not remove {rel}: it is no longer a regular file.")
    record["rollback"] = {"time": _now(), "safety_checkpoint": safety["id"], "restored_files": restored,
                           "removed_new_files": removed, "failures": failures}
    record["status"] = "rolled_back" if not failures else "rollback_incomplete"
    record["session_state"] = "closed"; record["rollback_available"] = False
    record["updated"] = _now(); record["updated_epoch"] = time.time()
    _write_record(record)
    result = {"id": run_id, "status": record["status"], "restored_files": restored, "removed_new_files": removed,
              "safety_checkpoint": safety["id"], "failures": failures,
              "message": ("The tracked changes were rolled back. A safety checkpoint of the previous current state was also created." if not failures else "Rollback was only partially completed. Review the listed files before continuing.")}
    governance.audit("project change rollback", 5, record["status"], result)
    return result


def get_validation(run_id: str) -> dict | None:
    return _read_record(run_id)


def list_validations(project: str | None = None, limit: int = 20) -> list[dict]:
    rows=[]; target=Path(project).resolve() if project else None
    for p in sorted(RUNS.glob("*.json"), reverse=True):
        try: row=json.loads(p.read_text("utf-8"))
        except (OSError, ValueError): continue
        if target and Path(row.get("project", "")).resolve() != target: continue
        summary = (row.get("rollback") or {}).get("message") if row.get("status") == "rolled_back" else (row.get("latest_report") or {}).get("summary")
        rows.append({"id": row.get("id"), "project": row.get("project"), "created": row.get("created"),
                     "updated": row.get("updated"), "status": row.get("status"), "changes": list((row.get("changes") or {}).keys()),
                     "summary": summary, "rollback_available": row.get("rollback_available", False)})
        if len(rows) >= max(1, min(int(limit), 100)): break
    return rows


def validate_after_edits(run_id: str) -> dict:
    return run_validation(run_id)


def latest_validation(project: Path) -> dict | None:
    target = project.resolve(); rows = []
    for p in RUNS.glob("*.json"):
        try: r = json.loads(p.read_text("utf-8"))
        except (OSError, ValueError): continue
        if Path(r.get("project", "")).resolve() == target: rows.append(r)
    return max(rows, key=lambda x: x.get("updated_epoch", 0)) if rows else None


def latest_open_validation(project: Path) -> dict | None:
    target=project.resolve(); rows=[]
    for p in RUNS.glob("*.json"):
        try: r=json.loads(p.read_text("utf-8"))
        except (OSError, ValueError): continue
        if Path(r.get("project", "")).resolve()==target and r.get("session_state")=="open": rows.append(r)
    return max(rows, key=lambda x: x.get("updated_epoch", 0)) if rows else None
