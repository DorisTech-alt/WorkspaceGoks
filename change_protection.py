"""Registered-folder change monitoring with retained pre-change file versions.

This is a bounded polling fallback: it watches only explicitly registered roots,
never follows symlinks, and excludes credential-like or oversized files.
"""
from __future__ import annotations
import hashlib, json, os, re, shutil, threading, time, uuid
from pathlib import Path, PurePosixPath
from typing import Any
import governance
from paths import DATA

ROOT = DATA / "change_protection"
ROOTS = ROOT / "roots.json"
BLOBS = ROOT / "blobs"
EVENTS = ROOT / "events"
for p in (ROOT, BLOBS, EVENTS): p.mkdir(parents=True, exist_ok=True)
LOCK = threading.RLock()
SKIP = {".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".dart_tool", "build", "dist", "coverage", ".next", ".nuxt", "target", "vendor", ".idea", ".vscode", ".ssh", ".aws", ".gnupg", ".kube", ".docker", ".azure"}
SECRET = {".env", ".env.local", ".env.production", ".netrc", ".pgpass", ".git-credentials", "credentials.json", "secrets.json", "id_rsa", "id_ed25519", ".npmrc", ".pypirc", "login data", "cookies", "web data", "local state", "key4.db", "logins.json"}
SECRET_BYTES = re.compile(rb"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|(?i:api[_-]?key|password|secret|token)\s*[:=]\s*[\"'][^\"']{8,})")
MAX_FILE = 10 * 1024 * 1024
MAX_FILES = 5000


def _load_roots() -> dict:
    try: return json.loads(ROOTS.read_text("utf-8"))
    except (OSError, ValueError): return {}

def _save_roots(rows: dict) -> None:
    tmp = ROOTS.with_suffix('.tmp'); tmp.write_text(json.dumps(rows, indent=2), 'utf-8'); tmp.replace(ROOTS)

def _blob(data: bytes) -> str:
    digest = hashlib.sha256(data).hexdigest(); dest = BLOBS / digest
    if not dest.exists():
        tmp = dest.with_suffix('.tmp'); tmp.write_bytes(data); tmp.replace(dest)
    return digest

def _scan(root: Path, previous: dict[str, dict[str, Any]] | None = None) -> dict[str, dict[str, Any]]:
    found = {}; count = 0
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d.lower() not in SKIP and not (Path(base) / d).is_symlink()]
        for name in files:
            f = Path(base) / name
            try:
                rel = f.relative_to(root).as_posix(); parts = [x.lower() for x in PurePosixPath(rel).parts]
                if f.is_symlink() or any(x in SKIP or x in SECRET or x.startswith('.env') or x.endswith(('.pem','.key','.p12','.pfx','.jks','.keystore')) for x in parts): continue
                stat = f.stat()
                if stat.st_size > MAX_FILE: continue
                prior = (previous or {}).get(rel)
                # Avoid rereading unchanged files on every three-second poll.
                if prior and prior.get("size") == stat.st_size and prior.get("mtime_ns") == stat.st_mtime_ns:
                    found[rel] = prior
                    count += 1
                    if count >= MAX_FILES: return found
                    continue
                data = f.read_bytes()
                if SECRET_BYTES.search(data): continue
                digest = hashlib.sha256(data).hexdigest()
                found[rel] = {"hash": digest, "blob": _blob(data), "size": len(data), "mtime_ns": stat.st_mtime_ns}
                count += 1
                if count >= MAX_FILES: return found
            except (OSError, ValueError): continue
    return found

def _event(root_id: str, root: Path, rel: str, kind: str, before: dict | None, after: dict | None) -> dict:
    eid = 'change-' + time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:8]
    row = {"id": eid, "root_id": root_id, "root": str(root), "path": rel, "kind": kind,
           "detected_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
           "before_hash": (before or {}).get('hash'), "before_blob": (before or {}).get('blob'),
           "after_hash": (after or {}).get('hash'), "after_blob": (after or {}).get('blob'),
           "restore_available": bool(before and before.get('blob')) or before is None}
    (EVENTS / f'{eid}.json').write_text(json.dumps(row, indent=2), 'utf-8')
    governance.audit('registered folder change detected', 2, 'warning', {"change_id":eid,"root":str(root),"path":rel,"kind":kind})
    return row

def register_root(path: str | Path, label: str = '') -> dict:
    candidate = Path(path).expanduser()
    if candidate.is_symlink(): raise ValueError('Choose an existing, non-symlink folder to monitor.')
    root = candidate.resolve()
    if not root.is_dir(): raise ValueError('Choose an existing, non-symlink folder to monitor.')
    # Prevent registering Goks own data or filesystem roots accidentally.
    if root == Path(root.anchor) or root == DATA.resolve() or ROOT.resolve() == root or ROOT.resolve() in root.parents:
        raise ValueError('This folder is reserved for system data and cannot be monitored.')
    with LOCK:
        rows = _load_roots()
        for existing in rows.values():
            if Path(existing['path']).resolve() == root:
                if label and existing.get('label') != label:
                    existing['label'] = label; rows[existing['id']] = existing; _save_roots(rows)
                return {k:v for k,v in existing.items() if k != 'baseline'} | {"baseline_files":len(existing.get('baseline',{}))}
        rid = 'watch-' + uuid.uuid4().hex[:10]
        baseline = _scan(root)
        row = {"id":rid,"path":str(root),"label":(label or root.name)[:100],"created_at":time.time(),"baseline":baseline,"last_scan":time.time(),"enabled":True}
        rows[rid] = row; _save_roots(rows)
        governance.audit('folder monitoring enabled', 2, 'success', {"root_id":rid,"path":str(root),"baseline_files":len(baseline)})
        return {k:v for k,v in row.items() if k != 'baseline'} | {"baseline_files":len(baseline)}

def list_roots() -> list[dict]:
    with LOCK:
        return [{k:v for k,v in x.items() if k != 'baseline'} | {"baseline_files":len(x.get('baseline',{}))} for x in _load_roots().values()]

def remove_root(root_id: str) -> bool:
    with LOCK:
        rows = _load_roots(); row = rows.pop(root_id, None)
        if not row: return False
        _save_roots(rows); governance.audit('folder monitoring disabled', 2, 'success', {"root_id":root_id,"path":row['path']}); return True

def scan_root(root_id: str) -> list[dict]:
    with LOCK:
        rows = _load_roots(); row = rows.get(root_id)
        if not row: raise ValueError('Monitored folder was not found.')
        root = Path(row['path']).resolve()
        if not root.is_dir(): raise ValueError('Monitored folder is no longer available.')
        before = row.get('baseline', {}); after = _scan(root, before); changes = []
        for rel in sorted(set(before) | set(after)):
            old, new = before.get(rel), after.get(rel)
            if (old or {}).get('hash') == (new or {}).get('hash'): continue
            kind = 'created' if old is None else ('deleted' if new is None else 'modified')
            changes.append(_event(root_id, root, rel, kind, old, new))
        row['baseline'] = after; row['last_scan'] = time.time(); rows[root_id] = row; _save_roots(rows)
        return changes

def scan_all() -> list[dict]:
    all_changes=[]
    for row in list_roots():
        if row.get('enabled'):
            try: all_changes.extend(scan_root(row['id']))
            except Exception as exc: governance.audit('folder monitor scan failed',2,'failed',{"root_id":row['id'],"reason":str(exc)[:200]})
    return all_changes

def list_events(root_id: str | None = None, limit: int = 100) -> list[dict]:
    rows=[]
    for p in sorted(EVENTS.glob('change-*.json'), key=lambda x:x.stat().st_mtime, reverse=True):
        try: row=json.loads(p.read_text('utf-8'))
        except (OSError,ValueError): continue
        if root_id and row.get('root_id') != root_id: continue
        rows.append(row)
        if len(rows)>=max(1,min(int(limit),500)): break
    return rows

def restore_event(event_id: str, confirmed: bool = False) -> dict:
    if not confirmed: raise ValueError('Explicit confirmation is required before restoring a monitored file.')
    p = EVENTS / (re.sub(r'[^a-zA-Z0-9_-]','-',event_id)+'.json')
    if not p.is_file(): raise ValueError('Change event was not found.')
    event=json.loads(p.read_text('utf-8')); root=Path(event['root']).resolve(); rel=PurePosixPath(event['path'])
    if rel.is_absolute() or '..' in rel.parts: raise ValueError('Unsafe recovery path.')
    target=(root / Path(*rel.parts)).resolve()
    if root not in target.parents or any(x.lower() in SECRET or x.lower().startswith('.env') for x in rel.parts): raise ValueError('Protected recovery path.')
    if not root.is_dir(): raise ValueError('Monitored folder is unavailable.')
    safety=governance.create_checkpoint(root)
    previous=event.get('before_blob')
    if previous:
        blob=(BLOBS / previous).resolve()
        if BLOBS.resolve() not in blob.parents or not blob.is_file() or hashlib.sha256(blob.read_bytes()).hexdigest()!=previous: raise ValueError('Previous file snapshot is missing or failed its integrity check.')
        target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(blob,target)
    elif event.get('kind') == 'created':
        if target.exists(): target.unlink()
    else: raise ValueError('No retained previous version exists for this change.')
    event['restored_at']=time.time(); event['restored']=True; event['safety_checkpoint']=safety['id']; p.write_text(json.dumps(event,indent=2),'utf-8')
    governance.audit('monitored file restored',3,'success',{"change_id":event_id,"path":str(target),"safety_checkpoint":safety['id']})
    return {"status":"restored","path":str(target),"safety_checkpoint":safety['id']}

_stop = threading.Event()
def _monitor_loop():
    while not _stop.wait(3.0): scan_all()
def start_monitor():
    if not getattr(start_monitor,'started',False):
        _stop.clear(); threading.Thread(target=_monitor_loop,daemon=True,name='goks-folder-monitor').start(); start_monitor.started=True
def stop_monitor():
    _stop.set(); start_monitor.started=False
