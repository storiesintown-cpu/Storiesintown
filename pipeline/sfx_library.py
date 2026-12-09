"""Builds the real sound-effects library in assets/sfx/ (run by .github/workflows/sfx-library.yml).

For every effect name the kit uses (tools/audio.py SFX, plus "step"), it searches Openverse for CC0 recordings
(free, no attribution needed), keeps a few short ones, cleans them (trim the silence in front, cut to length,
short fade, same peak) and writes assets/sfx/<name>/NN.wav. When Openverse has nothing usable, earshot makes one.
assets/sfx/library.json lists every file with its source; CREDITS.md is for people.

  python -m pipeline.sfx_library            # fill only names that have no files yet
  python -m pipeline.sfx_library --redo pop whoosh
"""
import argparse, json, os, re, subprocess, sys, tempfile, time
import numpy as np, requests, soundfile as sf
from . import common as C

LIB = os.path.join(C.ROOT, "assets", "sfx")
API = "https://api.openverse.org/v1/audio/"
SR = 48000
UA = {"User-Agent": "stories-in-town-sfx/1.0 (github.com/storiesintown-cpu/storiesintown)"}

# name -> (Openverse query, max seconds, earshot description if nothing is found)
WANT = {
    "pop":          ("cartoon pop",        0.5, "a short bright cartoon pop, like a cork"),
    "whoosh":       ("whoosh",             0.8, "a fast airy whoosh passing by"),
    "swish":        ("swish",              0.5, "a quick light swish of cloth"),
    "sparkle":      ("magic sparkle",      1.2, "a magical twinkling sparkle chime"),
    "ding":         ("ding bell",          1.2, "a single clear ding of a small bell"),
    "bell":         ("church bell",        4.0, "one deep church bell strike"),
    "bikebell":     ("bicycle bell",       1.0, "a bicycle bell ring ring"),
    "boing":        ("boing",              0.8, "a cartoon spring boing"),
    "womp":         ("sad trombone",       1.6, "a sad trombone womp womp"),
    "honk":         ("car horn",           1.0, "a short car horn honk"),
    "beep":         ("beep",               0.3, "a short electronic beep"),
    "kaching":      ("cash register",      1.2, "a cash register ka-ching"),
    "scratch":      ("record scratch",     1.0, "a vinyl record scratch"),
    "squeak":       ("rubber squeak",      0.8, "a rubber toy squeak"),
    "knock":        ("door knock",         0.8, "two knocks on a wooden door"),
    "slam":         ("door slam",          1.0, "a door slamming shut"),
    "click":        ("click",              0.2, "a small mechanical click"),
    "clink":        ("glass clink",        0.8, "two glasses clinking"),
    "crowd":        ("crowd cheer",        2.5, "a small crowd cheering"),
    "roar":         ("monster roar",       2.0, "a big monster roar"),
    "crunch":       ("crunch",             0.7, "a crunchy bite of an apple"),
    "chomp":        ("bite chomp",         0.6, "a cartoon chomp bite"),
    "tear":         ("paper tear",         1.0, "a sheet of paper tearing"),
    "bark":         ("dog bark",           0.8, "one dog bark"),
    "yip":          ("small dog yip",      0.5, "a small dog yip"),
    "flap":         ("wings flap",         0.8, "big wings flapping"),
    "fire":         ("fire crackle",       2.0, "a crackling fire"),
    "tick":         ("clock tick",         0.4, "one clock tick"),
    "crickets":     ("crickets night",     2.5, "crickets at night"),
    "wind":         ("wind gust",          3.0, "a gust of wind"),
    "rise":         ("riser",              1.2, "a rising whoosh riser"),
    "slidewhistle": ("slide whistle down", 1.0, "a slide whistle going down"),
    "slideup":      ("slide whistle up",   1.0, "a slide whistle going up"),
    "hit":          ("punch impact",       0.7, "a punchy impact hit"),
    "kick":         ("thud impact",        0.7, "a heavy thud"),
    "clap":         ("single clap",        0.4, "one hand clap"),
    "splash":       ("water splash",       1.2, "a water splash"),
    "step":         ("footstep",           0.35, "one footstep on pavement"),
}
PER_NAME = 3


def ffmpeg_mono(src, max_s):
    """Any audio file -> cleaned mono float array at 48 kHz, or None."""
    af = ("silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.01,"
          f"atrim=0:{max_s},afade=t=out:st={max(0.0, max_s - 0.06)}:d=0.06")
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", str(SR), "-af", af, "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode or not r.stdout:
        return None
    x = np.frombuffer(r.stdout, np.float32).copy()
    if len(x) < SR * 0.05:
        return None
    # cut the quiet tail (below -45 dB of the peak), keep a short fade
    pk = np.abs(x).max()
    if pk < 1e-3:
        return None
    loud = np.nonzero(np.abs(x) > pk * 10 ** (-45 / 20))[0]
    x = x[: loud[-1] + int(0.03 * SR)]
    n = min(len(x), int(0.02 * SR))
    x[-n:] *= np.linspace(1, 0, n)
    return (x / np.abs(x).max() * 0.89).astype(np.float32)


def search(q):
    """CC0 results for q: short sound effects first, then without filters if those give nothing."""
    for extra in ({"category": "sound_effect", "length": "shortest"}, {"length": "shortest"}, {}):
        res = _search(dict({"q": q, "license": "cc0", "page_size": 20}, **extra))
        print(f"   openverse {extra or 'no filter'}: {len(res)} results", flush=True)
        if res:
            return res
    return []


def _search(p):
    for i in range(4):
        r = requests.get(API, params=p, headers=UA, timeout=30)
        if r.status_code == 429:
            time.sleep(15 * (i + 1)); continue
        r.raise_for_status()
        time.sleep(3.5)  # anonymous limit: 20 requests a minute
        return r.json().get("results", [])
    return []


def from_openverse(name, q, max_s, out_dir, n):
    words = [w for w in re.findall(r"[a-z]+", q.lower()) if len(w) > 3]
    found = []
    res = search(q)
    # titles/tags that mention the sound first, short ones first
    def score(r):
        txt = (r.get("title") or "").lower() + " " + " ".join(t.get("name", "") for t in r.get("tags") or [])
        return (-sum(w in txt for w in words), r.get("duration") or 99999)
    for r in sorted(res, key=score):
        if len(found) >= n:
            break
        dur = (r.get("duration") or 0) / 1000
        if not r.get("url") or dur > 12:
            continue
        try:
            with tempfile.NamedTemporaryFile(suffix=os.path.splitext(r["url"])[1][:5] or ".mp3", delete=False) as tmp:
                tmp.write(requests.get(r["url"], headers=UA, timeout=60).content)
            x = ffmpeg_mono(tmp.name, max_s)
        except Exception as e:
            print("   skip", r.get("id"), e); x = None
        finally:
            try: os.remove(tmp.name)
            except Exception: pass
        if x is None:
            print("   unusable:", (r.get("title") or "")[:40], r.get("filetype"), dur, "s")
            continue
        f = f"{len(found) + 1:02d}.wav"
        sf.write(os.path.join(out_dir, f), x, SR, subtype="PCM_16")
        found.append({"file": f, "source": "openverse", "id": r.get("id"), "title": r.get("title"),
                      "creator": r.get("creator"), "license": "cc0", "page": r.get("foreign_landing_url"),
                      "provider": r.get("provider")})
    return found


def from_earshot(name, desc, max_s, out_dir):
    tmp = os.path.join(out_dir, "_earshot.ogg")
    r = subprocess.run(["earshot", "make", desc, "-o", tmp], capture_output=True, text=True, timeout=900)
    if r.returncode or not os.path.exists(tmp):
        print("   earshot failed:", (r.stderr or r.stdout)[-300:]); return []
    x = ffmpeg_mono(tmp, max_s); os.remove(tmp)
    if x is None:
        return []
    sf.write(os.path.join(out_dir, "01.wav"), x, SR, subtype="PCM_16")
    return [{"file": "01.wav", "source": "earshot", "title": desc, "creator": "earshot (made in code)", "license": "own"}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--redo", nargs="*", default=[], help="names to download again ('all' for everything)")
    ap.add_argument("--no-earshot", action="store_true")
    a = ap.parse_args()
    os.makedirs(LIB, exist_ok=True)
    idx_path = os.path.join(LIB, "library.json")
    idx = C.load(idx_path, {})
    has_earshot = not a.no_earshot and subprocess.run(["which", "earshot"], capture_output=True).returncode == 0
    for name, (q, max_s, desc) in WANT.items():
        if idx.get(name) and name not in a.redo and "all" not in a.redo:
            continue
        d = os.path.join(LIB, name)
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        print(f"-> {name}: '{q}'", flush=True)
        try:
            got = from_openverse(name, q, max_s, d, PER_NAME)
        except Exception as e:
            print("   openverse error:", e); got = []
        if not got and has_earshot:
            got = from_earshot(name, desc, max_s, d)
        print(f"   {len(got)} file(s)", flush=True)
        if got:
            idx[name] = got
        else:
            idx.pop(name, None); os.rmdir(d)
        C.save(idx_path, idx)
    lines = ["# Sound effects: sources", "", "Openverse files are CC0 (no attribution needed); listed anyway.", ""]
    for name in sorted(idx):
        for e in idx[name]:
            lines.append(f"- `{name}/{e['file']}`: {e.get('title')} by {e.get('creator')} ({e['source']}) {e.get('page') or ''}")
    open(os.path.join(LIB, "CREDITS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    missing = [n for n in WANT if n not in idx]
    print(f"\nlibrary: {len(idx)} names, missing (synth stays): {missing}")


if __name__ == "__main__":
    sys.exit(main())
