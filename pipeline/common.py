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
def state(): return load(os.path.join(DATA, "state.json"), {})
def save_state(s): save(os.path.join(DATA, "state.json"), s)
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

def store_video(path):
    """Keep the rendered file as a GitHub release asset (Actions) or locally."""
    if not in_actions(): return
    if gh("release", "view", RELEASE_TAG, check=False).returncode != 0:
        gh("release", "create", RELEASE_TAG, "-t", "Rendered videos", "-n", "Storage for rendered videos (auto).")
    gh("release", "upload", RELEASE_TAG, path, "--clobber")

def fetch_video(vid):
    path = os.path.join(OUT, vid + ".mp4")
    if os.path.exists(path): return path
    if in_actions():
        gh("release", "download", RELEASE_TAG, "-p", vid + ".mp4", "-D", OUT, "--clobber")
    if not os.path.exists(path): raise FileNotFoundError(path)
    return path

def drop_video(vid):
    if in_actions(): gh("release", "delete-asset", RELEASE_TAG, vid + ".mp4", "-y", check=False)
