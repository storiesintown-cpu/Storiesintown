"""Renders a story part with the "in-this-town" skill engine (kit/in-this-town: Three.js + HyperFrames).

A kit part in data/stories/Sxxxx.json looks like:
  {"part": 1, "parts": 3, "story": {<kit story.json>}, "shots": [<kit shots.json>]}
Steps (the skill's own tools): voice (free Kokoro) -> timeline -> build -> audit -> render -> sound -> finish.
"""
import json, os, shutil, subprocess, sys
from . import common as C

KIT = os.path.join(C.ROOT, "kit", "in-this-town")
HF = ["npx", "--yes", "hyperframes@0.9.56"]

def run(cmd, cwd, label, timeout=None):
    print(f"--- {label}: {' '.join(cmd)}", flush=True)
    r = subprocess.run(cmd, cwd=cwd, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"{label} failed (exit {r.returncode})")

def prepare(part, proj, fake=False):
    """Creates the project folder and writes story.json / shots.json; with fake=True also builds with fake timing."""
    if os.path.exists(proj): shutil.rmtree(proj)
    run([sys.executable, os.path.join(KIT, "scripts", "new_project.py"), proj], C.ROOT, "new project")
    json.dump(part["story"], open(os.path.join(proj, "story.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(part["shots"], open(os.path.join(proj, "shots.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if fake:
        run([sys.executable, "tools/timeline.py", "--fake"], proj, "timeline (fake)")
        run([sys.executable, "tools/build.py"], proj, "build")

def render(part, out_path, voice="am_michael", fps=None):
    cfg = C.config().get("kit", {})
    fps = fps or cfg.get("fps", 30)
    proj = os.path.join(C.OUT, "proj_" + os.path.splitext(os.path.basename(out_path))[0])
    prepare(part, proj)
    run([sys.executable, "tools/voice.py", "--engine", "local", "--voice", cfg.get("voice", voice)], proj, "voice")
    run([sys.executable, "tools/timeline.py"], proj, "timeline")
    run([sys.executable, "tools/build.py"], proj, "build")
    subprocess.run(["node", "tools/audit.mjs"], cwd=proj)  # report only: the writer already fixed errors
    run(HF + ["render", "--quality", cfg.get("quality", "looks"), "--fps", str(fps), "--output", "renders/film.mp4"],
        proj, "render", timeout=4 * 3600)
    run([sys.executable, "tools/audio.py"], proj, "sound")
    if os.path.exists(out_path): os.remove(out_path)
    run([sys.executable, "tools/finish.py", "renders/film.mp4", os.path.abspath(out_path)], proj, "finish")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out_path],
                               capture_output=True, text=True).stdout.strip() or 0)
    return dur

def audit(part):
    """Writer-side check without voice: fake timing + build + the engine's audit. Returns (ok, report text)."""
    proj = os.path.join(C.OUT, "audit_tmp")
    try:
        prepare(part, proj, fake=True)
    except RuntimeError as e:
        return False, str(e)
    r = subprocess.run(["node", "tools/audit.mjs"], cwd=proj, capture_output=True, text=True)
    text = (r.stdout + r.stderr)[-3000:]
    ok = r.returncode == 0
    return ok, text
