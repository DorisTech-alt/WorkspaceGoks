"""Hugging Face GGUF catalogue, hardware estimates and resumable concurrent downloads."""
import hashlib, json, os, re, threading, time, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote
import httpx
import psutil
from paths import DATA

STORE = DATA / 'models'; PARTS = STORE / '.partial'; STATE = DATA / 'model_downloads.json'
STORE.mkdir(parents=True, exist_ok=True); PARTS.mkdir(parents=True, exist_ok=True)
_lock = threading.RLock(); _controls = {}; _jobs = {}
MAX_CONCURRENT = max(1, min(3, int(os.getenv('WORKBENCH_MODEL_DOWNLOADS', '2'))))
_pool = ThreadPoolExecutor(max_workers=MAX_CONCURRENT, thread_name_prefix='model-download')
try: _jobs = {j['id']: j for j in json.loads(STATE.read_text('utf-8'))}
except (OSError, ValueError, TypeError): _jobs = {}
for j in _jobs.values():
    if j.get('status') == 'downloading': j['status'] = 'paused'
    j.setdefault('speed_bps', 0); j.setdefault('eta_seconds', None)

def _save():
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(list(_jobs.values()), indent=2), 'utf-8'); tmp.replace(STATE)

def _safe_name(s): return re.sub(r'[^\w.() -]+', '_', s).strip(' .')[:150] or 'model.gguf'

def hardware():
    vm=psutil.virtual_memory(); du=psutil.disk_usage(str(STORE))
    return {'ram_total':vm.total,'ram_available':vm.available,'ram_used':vm.used,'disk_total':du.total,'disk_used':du.used,'disk_free':du.free,
            'max_concurrent_downloads':MAX_CONCURRENT,'platform':os.name}

CATEGORIES = {
 'coding': 'coder code programming', 'reasoning': 'reasoning thinking math',
 'vision': 'vision vl multimodal', 'uncensored': 'uncensored dolphin abliterated',
 'general': 'instruct chat', 'embedding': 'embedding embed',
}
def search_models(query='', category='all', limit=24):
    terms = query.strip()
    if category in CATEGORIES: terms = (terms + ' ' + CATEGORIES[category]).strip()
    params={'filter':'gguf','sort':'downloads','direction':-1,'limit':max(1,min(int(limit),50))}
    if terms: params['search']=terms
    with httpx.Client(timeout=25,follow_redirects=True) as c:
        r=c.get('https://huggingface.co/api/models',params=params); r.raise_for_status()
    out=[]
    for m in r.json():
        out.append({'id':m.get('id'),'downloads':m.get('downloads',0),'likes':m.get('likes',0),
                    'pipeline_tag':m.get('pipeline_tag'),'last_modified':m.get('lastModified'),
                    'tags':(m.get('tags') or [])[:12], 'category':category if category in CATEGORIES else 'general'})
    return out

def model_details(repo):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo): raise ValueError('Invalid Hugging Face repository ID.')
    with httpx.Client(timeout=25,follow_redirects=True) as c:
        r=c.get('https://huggingface.co/api/models/'+quote(repo,safe='/')+'?expand[]=cardData&expand[]=config&expand[]=safetensors'); r.raise_for_status(); m=r.json()
    cfg=m.get('config') or {}; card=m.get('cardData') or {}
    return {'id':m.get('id'),'downloads':m.get('downloads',0),'likes':m.get('likes',0),'tags':(m.get('tags') or [])[:30],
            'pipeline_tag':m.get('pipeline_tag'),'license':card.get('license'),'description':card.get('pipeline_tag') or m.get('pipeline_tag'),
            'context_length':cfg.get('max_position_embeddings') or cfg.get('max_sequence_length'), 'architecture':(cfg.get('architectures') or [None])[0]}

def model_files(repo):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo): raise ValueError('Invalid Hugging Face repository ID.')
    url='https://huggingface.co/api/models/'+quote(repo,safe='/')+'/tree/main?recursive=true&expand=true'
    with httpx.Client(timeout=30,follow_redirects=True) as c: r=c.get(url); r.raise_for_status()
    files=[]
    for f in r.json():
        name=f.get('path','')
        if f.get('type')=='file' and name.lower().endswith('.gguf'):
            lfs=f.get('lfs') or {}; oid=lfs.get('oid') or f.get('oid')
            if isinstance(oid,str) and oid.startswith('sha256:'): oid=oid.split(':',1)[1]
            q=re.search(r'(Q[2-8]_K_[MS]|Q[2-8]_[0-9]|IQ[1-4]_[A-Z0-9_]+|F16|F32|BF16)',name.upper())
            files.append({'path':name,'size':f.get('size') or lfs.get('size'),'sha256':oid,'quantization':q.group(1) if q else 'Unknown'})
    return sorted(files,key=lambda x:(x['size'] or 0,x['path']))

def assess_file(size):
    h=hardware(); size=int(size or 0); # conservative heuristic, not a benchmark
    estimated=max(size, int(size*1.25)) if size else 0
    ram_ok=bool(size and h['ram_available'] >= estimated)
    disk_need=int(size*2.1) if size else 0  # keep the source GGUF and allow Ollama's imported copy
    disk_ok=bool(size and h['disk_free'] >= disk_need)
    return {'estimated_ram':estimated,'ram_available':h['ram_available'],'disk_free':h['disk_free'],'estimated_disk_needed':disk_need,
            'ram_ok':ram_ok,'disk_ok':disk_ok,'recommendation':'Good fit by available-memory estimate' if ram_ok and disk_ok else ('Insufficient free disk space' if not disk_ok else 'May exceed available RAM; use a smaller quantization')}

def list_jobs():
    with _lock: return [dict(j) for j in sorted(_jobs.values(),key=lambda x:x.get('created',0),reverse=True)]

def create_download(repo,path,expected_size=None,sha256=None):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo): raise ValueError('Invalid repository ID.')
    if not path or path.startswith('/') or '..' in Path(path).parts or '"' in path or any(ord(ch)<32 for ch in path) or not path.lower().endswith('.gguf'): raise ValueError('Choose a valid GGUF file path from the repository.')
    jid=uuid.uuid4().hex; dest=STORE/_safe_name(repo.replace('/','--')+'--'+Path(path).name); part=PARTS/(jid+'.part')
    job={'id':jid,'repo':repo,'file':path,'name':dest.name,'destination':str(dest),'part':str(part),'expected_size':expected_size,'sha256':sha256,
         'downloaded':part.stat().st_size if part.exists() else 0,'status':'queued','error':None,'created':time.time(),'speed_bps':0,'eta_seconds':None}
    with _lock: _jobs[jid]=job; _controls[jid]={'pause':threading.Event(),'cancel':threading.Event()}; _save()
    _pool.submit(_download,jid); return dict(job)

def _download(jid):
    with _lock:
        j=_jobs.get(jid); ctl=_controls.setdefault(jid,{'pause':threading.Event(),'cancel':threading.Event()})
        if not j or j['status'] not in ('queued','paused','failed'): return
        ctl['pause'].clear(); ctl['cancel'].clear(); j['status']='downloading'; j['error']=None; _save(); snap=dict(j)
    part=Path(snap['part']); dest=Path(snap['destination']); part.parent.mkdir(parents=True,exist_ok=True)
    url='https://huggingface.co/'+snap['repo']+'/resolve/main/'+quote(snap['file'],safe='/')
    try:
        with httpx.Client(timeout=httpx.Timeout(connect=30,read=90,write=30,pool=30),follow_redirects=True) as c:
            while True:
                if ctl['cancel'].is_set():
                    part.unlink(missing_ok=True)
                    with _lock: j.update(status='cancelled',downloaded=0,speed_bps=0,eta_seconds=None); _save()
                    return
                offset=part.stat().st_size if part.exists() else 0; headers={'Range':f'bytes={offset}-'} if offset else {}
                with c.stream('GET',url,headers=headers) as r:
                    if offset and r.status_code==200: part.unlink(missing_ok=True); offset=0
                    r.raise_for_status(); total=snap.get('expected_size')
                    if not total:
                        cr=r.headers.get('content-range','')
                        if '/' in cr:
                            try: total=int(cr.rsplit('/',1)[1])
                            except ValueError: pass
                        if not total:
                            try: total=int(r.headers.get('content-length',''))+offset
                            except ValueError: pass
                    started=time.monotonic(); last_t=started; last_b=offset
                    with part.open('ab' if offset else 'wb') as f:
                        for chunk in r.iter_bytes(1024*1024):
                            if ctl['cancel'].is_set() or ctl['pause'].is_set(): break
                            f.write(chunk); f.flush(); now=time.monotonic(); current=part.stat().st_size
                            if now-last_t>=0.5:
                                speed=max(0,(current-last_b)/(now-last_t)); last_t=now; last_b=current
                                with _lock:
                                    j.update(downloaded=current,expected_size=total or j.get('expected_size'),speed_bps=speed,
                                             eta_seconds=max(0,(total-current)/speed) if total and speed>0 else None); _save()
                    if ctl['cancel'].is_set():
                        part.unlink(missing_ok=True)
                        with _lock: j.update(status='cancelled',downloaded=0,speed_bps=0,eta_seconds=None); _save()
                        return
                    if ctl['pause'].is_set():
                        with _lock: j.update(status='paused',downloaded=part.stat().st_size,speed_bps=0,eta_seconds=None); _save()
                        return
                    break
        size=part.stat().st_size
        if snap.get('expected_size') and size!=snap['expected_size']: raise ValueError(f'Incomplete download: received {size} of {snap["expected_size"]} bytes. Resume to continue.')
        if snap.get('sha256') and len(snap['sha256'])==64:
            h=hashlib.sha256()
            with part.open('rb') as f:
                for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
            if h.hexdigest().lower()!=snap['sha256'].lower(): raise ValueError('SHA-256 verification failed; file retained for inspection.')
        dest.parent.mkdir(parents=True,exist_ok=True); part.replace(dest)
        with _lock: j.update(status='complete',downloaded=size,destination=str(dest),speed_bps=0,eta_seconds=0); _save()
    except Exception as e:
        with _lock: j.update(status='failed',error=str(e),downloaded=part.stat().st_size if part.exists() else 0,speed_bps=0,eta_seconds=None); _save()

def control(jid,action):
    with _lock:
        j=_jobs.get(jid)
        if not j: raise KeyError('Download not found.')
        ctl=_controls.setdefault(jid,{'pause':threading.Event(),'cancel':threading.Event()})
        if action=='pause' and j['status']=='downloading': ctl['pause'].set()
        elif action=='resume' and j['status'] in ('paused','failed','queued'):
            j['status']='queued'; ctl['pause'].clear(); ctl['cancel'].clear(); _save(); _pool.submit(_download,jid)
        elif action=='cancel' and j['status'] in ('queued','downloading','paused','failed'):
            ctl['cancel'].set()
            if j['status']!='downloading': Path(j['part']).unlink(missing_ok=True); j.update(status='cancelled',downloaded=0); _save()
        elif action=='delete' and j['status']!='downloading':
            Path(j['part']).unlink(missing_ok=True)
            if j['status']=='complete': Path(j['destination']).unlink(missing_ok=True)
            del _jobs[jid]; _save()
        else: raise ValueError(f'Cannot {action} a {j["status"]} download.')
    return list_jobs()


def downloaded_gguf_files():
    """List downloaded source GGUFs without exposing arbitrary filesystem paths."""
    rows = []
    STORE.mkdir(parents=True, exist_ok=True)
    for path in STORE.iterdir():
        try:
            if path.suffix.lower() == ".gguf" and path.is_file() and not path.is_symlink():
                stat = path.stat()
                rows.append({"name": path.name, "size": stat.st_size, "modified": stat.st_mtime})
        except OSError:
            continue
    return sorted(rows, key=lambda row: row["modified"], reverse=True)


def remove_downloaded_gguf(name):
    """Remove one explicitly selected GGUF source file from the app-owned model store."""
    if not isinstance(name, str) or Path(name).name != name or not name.lower().endswith(".gguf"):
        raise ValueError("Choose a downloaded GGUF file from the list.")
    candidate = STORE / name
    if candidate.is_symlink():
        raise ValueError("Symbolic links cannot be removed through the model store.")
    target = candidate.resolve()
    if target.parent != STORE.resolve() or not target.is_file():
        raise FileNotFoundError("That downloaded model file is not present in the WorkspaceGoks model store.")
    with _lock:
        for job in _jobs.values():
            if Path(job.get("destination", "")).resolve() == target and job.get("status") == "downloading":
                raise ValueError("This model is still downloading. Pause or cancel it first.")
        target.unlink()
        for job in _jobs.values():
            if Path(job.get("destination", "")).resolve() == target and job.get("status") == "complete":
                job["status"] = "source_removed"
                job["downloaded"] = 0
        _save()
    return {"removed": name}


def temporary_cleanup_preview():
    """Only identify orphaned partial-download files; paused/failed downloads are preserved."""
    referenced = set()
    with _lock:
        for job in _jobs.values():
            part = job.get("part")
            if part:
                try:
                    referenced.add(Path(part).resolve())
                except OSError:
                    pass
    candidates = []
    for path in PARTS.glob("*.part"):
        try:
            if path.is_file() and not path.is_symlink() and path.resolve() not in referenced:
                candidates.append(path)
        except OSError:
            continue
    return {"files": len(candidates), "bytes": sum(path.stat().st_size for path in candidates),
            "items": [path.name for path in candidates]}


def cleanup_temporary_downloads():
    """Delete only orphaned .part files in the app-owned partial-download directory."""
    preview = temporary_cleanup_preview()
    removed = 0
    freed = 0
    for name in preview["items"]:
        path = PARTS / name
        try:
            if path.parent.resolve() != PARTS.resolve() or path.is_symlink():
                continue
            size = path.stat().st_size
            path.unlink()
            removed += 1
            freed += size
        except OSError:
            continue
    return {"removed_files": removed, "freed_bytes": freed,
            "remaining": temporary_cleanup_preview()}

# Resume queued records after a normal restart; interrupted downloads remain paused for explicit recovery.
def recover_queued():
    with _lock: ids=[j['id'] for j in _jobs.values() if j.get('status')=='queued']
    for jid in ids: _pool.submit(_download,jid)

recover_queued()
