"""Renders a story part with the "in-this-town" skill engine (kit/in-this-town: Three.js + HyperFrames).

A kit part in data/stories/Sxxxx.json looks like:
  {"part": 1, "parts": 3, "story": {<kit story.json>}, "shots": [<kit shots.json>]}
Steps (the skill's own tools): voice (free Kokoro) -> timeline -> build -> audit -> render -> sound -> finish.
"""
import hashlib, json, os, shutil, subprocess, sys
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
    story = json.loads(json.dumps(part["story"]))
    cfg = C.config().get("kit", {})
    if "max_pause" in cfg:  # fast pacing: almost no gap between paragraphs
        for p in story["paragraphs"]:
            p["pause"] = min(p.get("pause", 0.3), cfg["max_pause"])
        story["tail"] = cfg.get("tail", story.get("tail", 1.5))
    for p in story["paragraphs"]:  # a character with an own voice is not pitch-shifted on top
        if p.get("speaker") in (story.get("voices") or {}):
            p.pop("pitch", None)
    json.dump(story, open(os.path.join(proj, "story.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(part["shots"], open(os.path.join(proj, "shots.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if fake:
        run([sys.executable, "tools/timeline.py", "--fake"], proj, "timeline (fake)")
        run([sys.executable, "tools/build.py"], proj, "build")

SFX_LIB = os.path.join(C.ROOT, "assets", "sfx")

def sfx_env(real=None):
    """Real recorded effects (assets/sfx) instead of the synth ones: config.json "sfx": {"real": true, ...}."""
    s = C.config().get("sfx", {})
    if real is None:  # production: on from "real_from" (UTC, ISO) if set
        real = s.get("real", False) and C.now() >= s.get("real_from", "")
    for k in ("ITT_SFX_LIB", "ITT_SFX_GAIN_DB", "ITT_SFX_SYNTH"):
        os.environ.pop(k, None)
    if real and os.path.exists(os.path.join(SFX_LIB, "library.json")):
        os.environ["ITT_SFX_LIB"] = SFX_LIB
        os.environ["ITT_SFX_GAIN_DB"] = str(s.get("gain_db", -3))
        os.environ["ITT_SFX_SYNTH"] = ",".join(s.get("keep_synth", []))
        return True
    return False

def render(part, out_path, voice="am_michael", fps=None):
    proj = film(part, out_path, voice, fps)
    return sound(proj, part, out_path)

def film(part, out_path, voice="am_michael", fps=None):
    """Everything up to the silent rendered film; returns the project folder."""
    cfg = C.config().get("kit", {})
    fps = fps or cfg.get("fps", 30)
    proj = os.path.join(C.OUT, "proj_" + os.path.splitext(os.path.basename(out_path))[0])
    prepare(part, proj)
    run([sys.executable, "tools/voice.py", "--engine", cfg.get("voice_engine", "local"), "--voice", cfg.get("voice", voice),
         "--edge-voice", cfg.get("edge_voice", "en-US-BrianMultilingualNeural"), f"--rate={cfg.get('voice_rate', '+15%')}",
         f"--pitch={cfg.get('voice_pitch', '+8Hz')}", "--speed", str(cfg.get("kokoro_speed", 1.0))], proj, "voice")
    run([sys.executable, "tools/timeline.py"], proj, "timeline")
    run([sys.executable, "tools/build.py"], proj, "build")
    subprocess.run(["node", "tools/audit.mjs"], cwd=proj)  # report only: the writer already fixed errors
    run(HF + ["render", "--quality", cfg.get("quality", "looks"), "--fps", str(fps), "--output", "renders/film.mp4"],
        proj, "render", timeout=4 * 3600)
    return proj

def sound(proj, part, out_path, real=None):
    """Voice + music + effects on the rendered film, final pass; returns the duration."""
    print("--- sound effects:", "real recordings" if sfx_env(real) else "synth", flush=True)
    run([sys.executable, "tools/audio.py"], proj, "sound")
    if os.path.exists(out_path): os.remove(out_path)
    run([sys.executable, "tools/finish.py", "renders/film.mp4", os.path.abspath(out_path)], proj, "finish")
    deliver(out_path, part)
    notes(out_path)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out_path],
                               capture_output=True, text=True).stdout.strip() or 0)
    return dur

def notes(out_path):
    """earshot listens to the finished video; its notes go to <video>.notes.txt (sent to Telegram after the video)."""
    p = out_path + ".notes.txt"
    if os.path.exists(p): os.remove(p)
    s = C.config().get("sfx", {})
    if not s.get("critique") or C.now() < s.get("real_from", "") or not shutil.which("earshot"):
        return
    try:
        r = subprocess.run(["earshot", "critique", out_path, "--video", out_path], capture_output=True, text=True, timeout=1800)
        text = (r.stdout or "").strip()
        if r.returncode == 0 and text:
            open(p, "w", encoding="utf-8").write(text)
        print("--- earshot:", text[:2000] or r.stderr[-500:], flush=True)
    except Exception as e:
        print("--- earshot skipped:", e)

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


FONT = os.path.join(KIT, "assets", "starter", "assets", "fonts", "InterDisplay-Black.otf")
MAX_MB = 45  # Telegram bots can send files up to 50 MB

def part_hash(part):
    """Fingerprint of a part: same story + shots + engine settings = same video (lets a retry reuse the render)."""
    blob = json.dumps({"p": part, "kit": C.config().get("kit", {})}, sort_keys=True).encode()
    return hashlib.sha1(blob).hexdigest()[:12]

def deliver(path, part, label=True, speed=True):
    """Final pass: "PART x/y" label on top for series, and a size that Telegram accepts (< 45 MB)."""
    n, k = (part.get("parts", 1) if label else 1), part.get("part", 1)
    mb = os.path.getsize(path) / 1e6
    sp = float(C.config().get("kit", {}).get("final_speed", 1.0)) if speed else 1.0
    if n <= 1 and mb <= MAX_MB and abs(sp - 1) < 0.01:
        return
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                               capture_output=True, text=True).stdout.strip() or 60)
    dur /= sp
    kbps = int(min(6000, (MAX_MB - 2) * 8000 / dur - 192))  # video bitrate that keeps the file under MAX_MB
    vf, af = "null", "anull"
    if abs(sp - 1) >= 0.01:  # the whole film a little faster: livelier moves, quicker voice (pitch kept)
        vf, af = f"setpts=PTS/{sp:.4f}", f"atempo={sp:.4f}"
    if n > 1:
        vf += (f",drawtext=fontfile='{FONT}':text='PART {k}/{n}':fontsize=64:fontcolor=white:borderw=6:bordercolor=black@0.85"
              ":x=(w-text_w)/2:y=150")
    tmp = path + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-vf", vf, "-af", af, "-r", "30", "-c:v", "libx264", "-preset", "veryfast",
                    "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p", "-b:v", f"{kbps}k",
                    "-maxrate", f"{int(kbps*1.3)}k", "-bufsize", f"{kbps*2}k", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-ac", "2", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, path)
    print(f"deliver: {mb:.0f} MB -> {os.path.getsize(path)/1e6:.0f} MB, speed x{sp:g}, {dur:.1f} s" + (f", label PART {k}/{n}" if n > 1 else ""))
