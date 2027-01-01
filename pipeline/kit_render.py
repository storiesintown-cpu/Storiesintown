"""Renders a story part with the "in-this-town" skill engine (kit/in-this-town: Three.js + HyperFrames).

A kit part in data/stories/Sxxxx.json looks like:
  {"part": 1, "parts": 3, "story": {<kit story.json>}, "shots": [<kit shots.json>]}
Steps (the skill's own tools): voice (free Kokoro) -> timeline -> build -> audit -> render -> sound -> finish.
"""
import hashlib, json, os, re, shutil, subprocess, sys
from . import common as C

KIT = os.path.join(C.ROOT, "kit", "in-this-town")
HF = ["npx", "--yes", "hyperframes@0.9.56"]

def run(cmd, cwd, label, timeout=None):
    print(f"--- {label}: {' '.join(cmd)}", flush=True)
    r = subprocess.run(cmd, cwd=cwd, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"{label} failed (exit {r.returncode})")

def external(part):
    """Voice + effects only (sound added per platform) when music is "external" AND the story's family already has
    a sound set; otherwise the engine's own music stays in the video, as before."""
    if C.config().get("kit", {}).get("music") != "external": return False
    from . import sounds
    m = (part.get("story") or {}).get("music", "")
    fam = next((f for f in ("tense", "calm", "fun") if str(m).startswith(f)), None) or sounds.family_of({"parts": [part]}, 1)
    return sounds.pick({"id": "x", "parts": [part]}, 1)[1] is not None   # any family falls back to "normale" main

def _js_keys(fname, start):
    """Top-level keys of a JS object literal in the kit's library (the engine's own list of actions / faces)."""
    import re
    src = open(os.path.join(KIT, "assets", "starter", "assets", "lib", fname), encoding="utf-8").read()
    i = src.index(start); i = src.index("{", i); d = 0
    for j in range(i, len(src)):
        d += src[j] == "{"; d -= src[j] == "}"
        if d == 0: break
    body = src[i + 1:j]; keys, d = [], 0
    for m in re.finditer(r"[{}]|(?:^|,|\n)\s*([A-Za-z_]+)\s*[:(]", body):
        t = m.group(0)
        if t == "{": d += 1
        elif t == "}": d -= 1
        elif d == 0 and m.group(1): keys.append(m.group(1))
    return set(keys)

ALIAS_DO = {"walk": "idle", "run": "idle", "stand": "idle", "move": "idle", "wait": "idle", "speak": "talk",
            "shout": "angry", "yell": "angry", "scream": "scared", "panic": "scared", "gasp": "shock", "surprised": "shock",
            "smile": "idle", "happy": "cheer", "celebrate": "cheer", "sad": "cry", "lie": "sleep", "fly": "float",
            "punch": "fist", "grab": "hold", "give": "present", "show": "present", "wave_left": "waveL", "hide": "sneak", "swing": "slash", "strike": "slash", "attack": "slash", "cut": "slash"}
ALIAS_FACE = {"neutral": "meh", "mad": "angry", "surprised": "wow", "shock": "gasp", "shocked": "gasp", "fear": "scared", "afraid": "scared", "confused": "worried", "excited": "wow", "bored": "meh", "tired": "sleepy", "embarrassed": "sheepish", "think": "meh", "thinking": "meh"}

def sanitize(shots):
    """Unknown actions/faces would stop the whole render after the voice step (e.g. "do": "walk"):
    map them to the closest one the engine has, and say so in the log."""
    try:
        acts = _js_keys("t_auto.js", "const DO = (A.DO =")
        faces = _js_keys("t_people.js", "const EXPR =")
    except Exception as e:
        print("sanitize skipped:", e); return shots
    if not acts: return shots
    fixed = []
    try: places = _js_keys("t_auto.js", "const PLACES = (A.PLACES =")
    except Exception: places = set()
    for sh in shots:
        pl = sh.get("place")
        if places and pl and pl not in places:
            sh["place"] = "arena" if "arena" in pl.lower() else "hall" if "hall" in pl.lower() or "academy" in pl.lower() else "forest" if "forest" in pl.lower() or "wood" in pl.lower() else "library" if "librar" in pl.lower() else "plaza"
            fixed.append(f"{sh.get('id', '?')}: place {pl}->{sh['place']}")
    def fix(x, sid):
        d = x.get("do")
        if d is not None and d not in acts:
            x["do"] = ALIAS_DO.get(d, "idle") if ALIAS_DO.get(d, "idle") in acts else "idle"; fixed.append(f"{sid}: do {d}->{x['do']}")
            if d in ("walk", "run") and x.get("to") and not x.get("move"): x["move"] = d
        f = x.get("face")
        if faces and f is not None and f not in faces:
            nf = ALIAS_FACE.get(f); nf = nf if nf in faces else ("meh" if "meh" in faces else next(iter(faces)))
            x["face"] = nf; fixed.append(f"{sid}: face {f}->{nf}")
        for t in x.get("then", []) or []: fix(t, sid)
    for sh in shots:
        for c in sh.get("cast", []) or []:
            if isinstance(c, dict): fix(c, sh.get("id", "?"))
    if fixed: print("sanitized:", "; ".join(fixed))
    return shots

def prepare(part, proj, fake=False):
    """Creates the project folder and writes story.json / shots.json; with fake=True also builds with fake timing."""
    if os.path.exists(proj): shutil.rmtree(proj)
    run([sys.executable, os.path.join(KIT, "scripts", "new_project.py"), proj], C.ROOT, "new project")
    story = json.loads(json.dumps(part["story"]))
    cfg = C.config().get("kit", {})
    if "max_pause" in cfg:  # fast pacing: almost no gap between paragraphs
        for p in story["paragraphs"]:   # "keep_pause": a beat the story needs (e.g. after an explosion)
            if not p.get("keep_pause"): p["pause"] = min(p.get("pause", 0.3), cfg["max_pause"])
        if not story.get("keep_tail"): story["tail"] = cfg.get("tail", story.get("tail", 1.5))
    if external(part):  # the video carries voice + effects only; the sound is added per platform
        story["music"] = "none"
    for p in story["paragraphs"]:  # every character now has its own natural voice: no robotic pitch-shift on top
        if p.get("speaker"):
            p.pop("pitch", None)
    pl = story.get("plate")  # Blender plate for the first shots (pipeline/plate.py): green key only if the video exists
    if pl:
        exists = bool(pl.get("file")) and os.path.exists(os.path.join(C.ROOT, pl["file"]))
        if os.environ.get("PLATE_EXPORT"): pl["green"] = False
        elif exists: pl["green"] = True
        else: story.pop("plate")
    json.dump(story, open(os.path.join(proj, "story.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(sanitize(json.loads(json.dumps(part["shots"]))), open(os.path.join(proj, "shots.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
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
    vid = os.path.splitext(os.path.basename(out_path))[0]
    proj = os.path.join(C.OUT, "proj_" + vid)
    key = part_hash(part)
    if C.reuse_film(vid, key, proj):  # an earlier run got this far: only the sound and finishing are left
        print(f"--- reusing the rendered film of {vid}", flush=True)
        return proj
    prepare(part, proj)
    left = stage(part, proj, voice)
    lp = out_path + ".layout.txt"
    if os.path.exists(lp): os.remove(lp)
    if left: open(lp, "w", encoding="utf-8").write("\n".join(left))
    run(HF + ["render", "--quality", cfg.get("quality", "looks"), "--fps", str(fps), "--output", "renders/film.mp4"],
        proj, "render", timeout=4 * 3600)
    plate_composite(proj, fps)
    C.store_film(vid, key, proj)
    return proj

def stage(part, proj, voice="am_michael"):
    """Voice, timing, build and automatic layout fixes of a prepared project (everything before the render)."""
    cfg = C.config().get("kit", {})
    run([sys.executable, "tools/voice.py", "--engine", cfg.get("voice_engine", "local"), "--voice", cfg.get("voice", voice),
         "--edge-voice", cfg.get("edge_voice", "en-US-BrianMultilingualNeural"), f"--rate={cfg.get('voice_rate', '+15%')}",
         f"--pitch={cfg.get('voice_pitch', '+8Hz')}", "--speed", str(cfg.get("kokoro_speed", 1.0))], proj, "voice")
    run([sys.executable, "tools/timeline.py"], proj, "timeline")
    run([sys.executable, "tools/build.py"], proj, "build")
    return autofix(proj)  # layout errors (people inside furniture, hidden faces...): fix what can be fixed automatically

def plate_composite(proj, fps=30):
    """Puts the Blender plate under the green part of the rendered film (captions stay on top)."""
    st = json.load(open(os.path.join(proj, "story.json"), encoding="utf-8"))
    pl = st.get("plate")
    if not pl or not pl.get("green"): return
    until = json.load(open(os.path.join(proj, "shots_times.json"), encoding="utf-8"))[pl["shots"]]["start"]
    film, out = os.path.join(proj, "renders", "film.mp4"), os.path.join(proj, "renders", "film_plate.mp4")
    fc = (f"[1:v]scale=1080:1920,fps={fps},tpad=stop_mode=clone:stop_duration=3,trim=0:{until:.4f},setpts=PTS-STARTPTS[p];"
          f"[0:v]split[a][b];[a]trim=0:{until:.4f},setpts=PTS-STARTPTS,colorkey=0x00ff00:0.32:0.08[k];[p][k]overlay=format=auto[first];"
          f"[b]trim=start={until:.4f},setpts=PTS-STARTPTS[rest];[first][rest]concat=n=2:v=1:a=0[cc];")
    pre = float(pl.get("preimpact", 0) or 0)   # a light reverse impact that announces the hit at the cut: the frame is sucked in, then a half-negative flicker
    if pre > 0:
        a0, n0, n1 = until - 0.2 - pre, until - 0.2 - 0.1, until - 0.2 - 0.02
        k = f"pow(max(0\\,min(1\\,(t-{a0:.3f})/{pre:.3f}))\\,2)*lt(t\\,{until - 0.2:.3f})"
        fc += (f"[cc]scale=w='trunc(1080*(1+0.14*{k})/2)*2':h='trunc(1920*(1+0.14*{k})/2)*2':eval=frame,crop=1080:1920,split[z1][z2];"
               f"[z2]negate[ng];[z1][ng]blend=all_expr='A*0.15+B*0.85':enable='between(t,{n0:.3f},{n1:.3f})',format=yuv420p[v]")
    else:
        fc += "[cc]format=yuv420p[v]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-i", os.path.join(C.ROOT, pl["file"]), "-filter_complex", fc,
                    "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out], check=True)
    os.replace(out, film)
    print(f"--- plate {pl['file']} keyed in for the first {until:.2f} s", flush=True)

def sound(proj, part, out_path, real=None):
    """Voice + music + effects on the rendered film, final pass; returns the duration."""
    print("--- sound effects:", "real recordings" if sfx_env(real) else "synth", flush=True)
    run([sys.executable, "tools/audio.py"], proj, "sound")
    if os.path.exists(out_path): os.remove(out_path)
    run([sys.executable, "tools/finish.py", "renders/film.mp4", os.path.abspath(out_path)], proj, "finish")
    deliver(out_path, part)
    try:   # hit times for the platform music (sounds.mix ducks it there)
        imp = json.load(open(os.path.join(proj, "audio", "impacts.json"))).get("impacts", [])
        sp = float(C.config().get("kit", {}).get("final_speed", 1.0))
        json.dump([round(t / sp, 3) for t in imp], open(out_path + ".impacts.json", "w"))
    except Exception: pass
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

MARKS = ["front", "frontLeft", "frontRight", "left", "right", "center", "farLeft", "farRight"]
ERR = re.compile(r"^\s*(s\d+)\s+[\d.]+s\s+ERROR\s+(.*)$")

def _errors(proj):
    r = subprocess.run(["node", "tools/audit.mjs"], cwd=proj, capture_output=True, text=True)
    out = {}
    for line in (r.stdout or "").splitlines():
        m = ERR.match(line)
        if m: out.setdefault(m.group(1), []).append(m.group(2))
    return out

def _seated_filter(proj, errs):
    """Drops 'body inside' errors of people placed at a furniture spot (desk, sofa, bed...): they touch it by design."""
    shots = json.load(open(os.path.join(proj, "shots.json"), encoding="utf-8"))
    def seated(sid, msg):
        m = re.match(r"(\S+?)'s body is inside", msg); i = int(sid[1:]) - 1
        if not m or not 0 <= i < len(shots): return False
        c = next((c for c in (shots[i].get("cast") or []) if c.get("who") == m.group(1)), {})
        return isinstance(c.get("at"), str) and c["at"] not in MARKS
    out = {}
    for k, v in errs.items():
        v = [m for m in v if not seated(k, m)]
        if v: out[k] = v
    return out

def autofix(proj, rounds=4):
    """Runs the engine's audit and, for every shot with an error, tries another mark for the person involved
    (someone inside furniture / inside someone else) or another camera angle (hidden face, face out of frame,
    camera in a wall). Re-builds and re-checks; returns the errors that are left (empty = clean)."""
    path = os.path.join(proj, "shots.json")
    a0s = {}  # each shot's original camera angle
    for rnd in range(rounds + 1):
        errs = _seated_filter(proj, _errors(proj))
        if not errs:
            if rnd: print(f"--- autofix: clean after {rnd} round(s)", flush=True)
            return []
        if rnd == rounds:
            break
        shots = json.load(open(path, encoding="utf-8"))
        for sid, msgs in errs.items():
            i = int(sid[1:]) - 1
            if not 0 <= i < len(shots): continue
            sh = shots[i]; cast = sh.get("cast") or []
            used = {c.get("at") for c in cast if isinstance(c.get("at"), str)}
            moved = False
            for msg in msgs:
                m = re.match(r"(\S+?)'s (?:head|body) is inside", msg) or re.match(r"(\S+) and (\S+) stand inside each other", msg)
                if m:
                    who = m.group(1)
                    if m.lastindex == 2 and rnd % 2: who = m.group(2)  # two people too close: alternate who moves
                    c = next((c for c in cast if c.get("who") == who), None)
                    if c is not None and (c.get("at") is None or c.get("at") in MARKS):
                        free = [k for k in MARKS if k not in used and k != c.get("at")]
                        if free:
                            c["at"] = free[rnd % len(free)]; used.add(c["at"]); moved = True
                            c.pop("to", None)  # a walk from the old mark would end inside the object again
                    continue
            if any(k in " ".join(msgs) for k in ("hidden by", "out of frame", "camera ")) or (not moved and msgs):
                cam = sh.setdefault("cam", {})
                a0 = a0s.setdefault(i, cam.get("angle", 0))
                cam["angle"] = max(-70, min(70, a0 + [35, -35, 60, -60][rnd % 4]))
                if rnd >= 2 and cam.get("size") in ("xclose", "close"): cam["size"] = "medium"
        json.dump(shots, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"--- autofix round {rnd + 1}: {sum(len(v) for v in errs.values())} error(s) in {len(errs)} shot(s)", flush=True)
        run([sys.executable, "tools/build.py"], proj, "build")
    left = [f"{k}: {m}" for k, v in sorted(errs.items()) for m in v]
    print("--- autofix: still wrong:", left, flush=True)
    return left

def audit(part, fix=False):
    """Writer-side check without voice: fake timing + build + the engine's audit. Returns (ok, report text)."""
    proj = os.path.join(C.OUT, "audit_tmp")
    try:
        prepare(part, proj, fake=True)
    except RuntimeError as e:
        return False, str(e)
    if fix:  # writer side: let the automatic fixes run, then hand the fixed shots back
        left = autofix(proj)
        part["shots"] = json.load(open(os.path.join(proj, "shots.json"), encoding="utf-8"))
        return not left, "\n".join(left)
    errs = _seated_filter(proj, _errors(proj))
    return not errs, "\n".join(f"{k}: {m}" for k, v in sorted(errs.items()) for m in v)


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
    if external(part):  # same loudness every time, so the music can be levelled under it
        af = (af + "," if af != "anull" else "") + "loudnorm=I=-16:TP=-1.5:LRA=11"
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
