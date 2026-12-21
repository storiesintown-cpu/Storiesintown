"""Shared helpers: paths, JSON state, GitHub release storage."""
import datetime as dt, glob, json, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
STORIES = os.path.join(DATA, "stories")
OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)
RELEASE_TAG = "videos"

def load(path, default=None):
    try:
        with open(path) as f: return json.load(f)
    except FileNotFoundError:
        return default

def save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f: json.dump(obj, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)

def config(): return load(os.path.join(ROOT, "config.json"), {})
def state():
    s = load(os.path.join(DATA, "state.json"), {})
    # self-heal: a text merge of state.json can leave top-level keys nested inside "stories": lift them back up
    sts = s.get("stories", {})
    for k in [k for k in list(sts) if not (k.startswith("S") and isinstance(sts[k], dict) and ("published" in sts[k] or "discarded" in sts[k]))]:
        v = sts.pop(k)
        if k == "pending" and isinstance(v, list):
            have = {q.get("vid") for q in s.get("pending", [])}; s.setdefault("pending", []).extend(q for q in v if q.get("vid") not in have)
        elif isinstance(v, dict) and isinstance(s.get(k), dict):
            for kk, vv in v.items(): s[k].setdefault(kk, vv)
        elif k not in s: s[k] = v
    # self-heal: a part already published/discarded can't still be waiting (a concurrent save may have put it back)
    done = {f"{sid}_p{n}" for sid, x in s.get("stories", {}).items() for n in x.get("published", [])}
    gone = {sid for sid, x in s.get("stories", {}).items() if x.get("discarded")}
    if s.get("pending"):
        s["pending"] = [q for q in s["pending"] if q["vid"] not in done and q.get("story") not in gone]
    return s
def save_state(s): save(os.path.join(DATA, "state.json"), s)

def fresh_state():
    """State as it is on GitHub right now (another job may have changed it while this one worked)."""
    if in_actions():
        subprocess.run(["git", "fetch", "-q", "origin", "main"], cwd=ROOT)
        r = subprocess.run(["git", "show", "origin/main:data/state.json"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            open(os.path.join(DATA, "state.json"), "w").write(r.stdout)
    return state()

def commit_state():
    if in_actions():
        subprocess.run(["bash", os.path.join(ROOT, "scripts", "commit_state.sh")], cwd=ROOT)

def dispatch(workflow, **inputs):
    """Start another workflow of this repository (needs GH_TOKEN with actions: write)."""
    args = ["api", "-X", "POST", f"repos/{os.environ.get('GITHUB_REPOSITORY', 'storiesintown-cpu/Storiesintown')}/actions/workflows/{workflow}/dispatches", "-f", "ref=main"]
    for k, v in inputs.items(): args += ["-f", f"inputs[{k}]={v}"]
    return gh(*args, check=False).returncode == 0
def plan(): return load(os.path.join(DATA, "plan.json"), {"pattern_pos": 0, "next_story_num": 1})
def save_plan(p): save(os.path.join(DATA, "plan.json"), p)

def stories():
    return {os.path.basename(p)[:-5]: load(p) for p in sorted(glob.glob(os.path.join(STORIES, "S*.json")))}

def today(): return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
def now(): return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def video_id(story_id, part): return f"{story_id}_p{part}"

def in_actions(): return os.environ.get("GITHUB_ACTIONS") == "true"

def gh(*args, check=True):
    return subprocess.run(["gh", *args], check=check, capture_output=True, text=True)

RENDERS = os.path.join(ROOT, "data", "renders.json")

def _renders():
    try: return json.load(open(RENDERS))
    except Exception: return {}

def store_video(path, h=None):
    """Keep the rendered file as a GitHub release asset (Actions) or locally.
    With a hash, data/renders.json remembers it (saved even when the run fails) so a later run can reuse this render."""
    if not in_actions(): return
    if gh("release", "view", RELEASE_TAG, check=False).returncode != 0:
        gh("release", "create", RELEASE_TAG, "-t", "Rendered videos", "-n", "Storage for rendered videos (auto).")
    gh("release", "upload", RELEASE_TAG, path, "--clobber")
    if h:
        r = _renders(); r[os.path.splitext(os.path.basename(path))[0]] = h
        json.dump(r, open(RENDERS, "w"), indent=1, sort_keys=True)

def store_film(vid, h, proj):
    """Keeps the finished silent film (and the project files the sound step needs) so a later failure doesn't cost the render."""
    if not in_actions(): return
    tgz = os.path.join(OUT, vid + "_film.tgz")
    subprocess.run(["tar", "czf", tgz, "--exclude=node_modules", "--exclude=renders/frames", "-C", proj, "."], check=False)
    if gh("release", "upload", RELEASE_TAG, tgz, "--clobber", check=False).returncode == 0:
        r = _renders(); r[vid + "_film"] = h
        json.dump(r, open(RENDERS, "w"), indent=1, sort_keys=True)

def reuse_film(vid, h, proj):
    """True (project restored into proj) when this exact part's film was already rendered by an earlier run."""
    if not in_actions() or _renders().get(vid + "_film") != h: return False
    os.makedirs(proj, exist_ok=True)
    gh("release", "download", RELEASE_TAG, "-p", vid + "_film.tgz", "-D", OUT, "--clobber", check=False)
    tgz = os.path.join(OUT, vid + "_film.tgz")
    if not os.path.exists(tgz): return False
    return subprocess.run(["tar", "xzf", tgz, "-C", proj]).returncode == 0 and os.path.exists(os.path.join(proj, "renders", "film.mp4"))

def reuse_video(vid, h):
    """True (and the file in out/) if the release already holds a render of exactly this part."""
    if not in_actions() or _renders().get(vid) != h: return False
    os.makedirs(OUT, exist_ok=True)
    gh("release", "download", RELEASE_TAG, "-p", vid + ".mp4", "-D", OUT, "--clobber", check=False)
    return os.path.exists(os.path.join(OUT, vid + ".mp4"))

def fetch_video(vid):
    path = os.path.join(OUT, vid + ".mp4")
    if os.path.exists(path): return path
    if in_actions():
        gh("release", "download", RELEASE_TAG, "-p", vid + ".mp4", "-D", OUT, "--clobber")
    if not os.path.exists(path): raise FileNotFoundError(path)
    return path

def drop_video(vid):
    if in_actions():
        gh("release", "delete-asset", RELEASE_TAG, vid + ".mp4", "-y", check=False)
        r = _renders()
        if r.pop(vid, None): json.dump(r, open(RENDERS, "w"), indent=1, sort_keys=True)


def schedule_cfg(cfg=None):
    return (cfg or config()).get("schedule") or {}

def local_now(cfg=None):
    import datetime as dt
    from zoneinfo import ZoneInfo
    cfg = cfg or config()
    return dt.datetime.now(ZoneInfo(cfg.get("slots_tz", "Europe/Rome")))

def saga_mode(cfg=None, day=None):
    """True from schedule.from on (Italian date): morning batch + booked publishing times."""
    sc = schedule_cfg(cfg); f = sc.get("from")
    d = day or local_now(cfg).strftime("%Y-%m-%d")
    return bool(f) and d >= f

def rest_day(cfg=None, day=None):
    d = day or local_now(cfg).strftime("%Y-%m-%d")
    return d in (schedule_cfg(cfg).get("rest_days") or [])
