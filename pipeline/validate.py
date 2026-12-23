import re as _re
_HOOK = _re.compile(r"^(in|at|on) (this|these) [a-z' -]{2,30}?,", _re.I)   # "In this town," / "In this kingdom," / "At this academy,"
def _hook(t): return bool(_HOOK.match((t or "").strip()))
"""Check a story file against what the engine can render. Usage: python -m pipeline.validate [files...]"""
import glob, os, re, sys
from engine.render import STYLES, ACTIONS, EMOTIONS, MOODS
from . import common as C

SHOTS = {"establishing", "wide", "track", "closeup", "two", "hero_vs_crowd", "vehicle"}
TIMES, WEATHERS, LOCATIONS = {"day", "sunset", "night"}, {"clear", "rain", "snow"}, {"street", "park"}
CROWD = set(ACTIONS) | {"none"}

def words(part):
    return sum(len(b.get("line", "").split()) for b in part["beats"])

NUM = {2: "two", 3: "three", 4: "four", 5: "five"}

def check_kit(story, deep=False, fix=False):
    err = []
    if not re.fullmatch(r"S\d{4}", story.get("id", "")): err.append("id must look like S0012")
    for k in ("rule", "title", "description", "parts"):
        if not story.get(k): err.append(f"missing {k}")
    tags = story.get("hashtags", [])
    if not (3 <= len(tags) <= 8 and all(isinstance(t, str) and t.startswith("#") for t in tags)):
        err.append("hashtags: 3-8 topic tags starting with #")
    if not _hook(story.get("rule", "")): err.append("rule must start with 'In this town, ...' (or 'In this kingdom, ...', 'At this academy, ...')")
    parts = story.get("parts", [])
    if len(parts) not in (1, 2, 3, 4, 5): err.append("a story has 1 to 5 parts")
    for i, p in enumerate(parts, 1):
        tag = f"part {i}"
        if p.get("part") != i or p.get("parts") != len(parts): err.append(f"{tag}: part/parts numbering")
        st, sh = p.get("story") or {}, p.get("shots") or []
        paras = st.get("paragraphs", [])
        if not paras or not sh: err.append(f"{tag}: needs story.paragraphs and shots"); continue
        me = st.get("cast", {}).get("me", {})
        if me.get("shirt", "").lower() != "#f77f00": err.append(f"{tag}: the hero 'me' must use the channel look (orange hoodie)")
        wc = sum(len(x.get("text", "").split()) for x in paras)
        if not 215 <= wc <= 260: err.append(f"{tag}: {wc} spoken words, need 220-250 (fast voice, about 62-70 s)")
        speak = [q for q in st.get("paragraphs", []) if q.get("speaker")]
        if len(speak) < 3: err.append(f"{tag}: only {len(speak)} direct lines, need 3-6 (dialogue with emotion)")
        bad = [q.get("emotion") for q in st.get("paragraphs", []) if q.get("emotion") and q.get("emotion") not in KIT_EMOTIONS]
        if bad: err.append(f"{tag}: unknown emotion {bad}; use {sorted(KIT_EMOTIONS)}")
        for who, v in (st.get("voices") or {}).items():
            name = v.get("name") if isinstance(v, dict) else v
            if who == "me" or not re.fullmatch(r"[a-z]{2}-[A-Z]{2}-\w+Neural", str(name)):
                err.append(f"{tag}: voice for {who!r} must be an Edge voice like en-US-GuyNeural (and none for me)")
        if not 40 <= len(sh) <= 64: err.append(f"{tag}: {len(sh)} shots, need 42-56 (a cut every 1.2-1.6 s)")
        if i == 1 and not _hook(paras[0].get("text", "")):
            err.append("part 1 must open with 'In this town, ...'")
        if i > 1 and not paras[0].get("text", "").lower().startswith("previously"):
            err.append(f"{tag}: must open with the recap 'Previously, in this town, ...'")
        if i < len(parts):
            last = paras[-1].get("text", "").lower()
            if "comment" not in last or f"part {NUM.get(i + 1, i + 1)}" not in last:
                err.append(f"{tag}: must end with 'Want part {NUM.get(i + 1)}? Comment part {NUM.get(i + 1)}!'")
        if deep and not err:
            from .kit_render import audit
            ok, report = audit(p, fix=fix)
            if not ok: err.append(f"{tag}: engine audit failed:\n" + report[-1500:])
    return err

KIT_EMOTIONS = {"surprised", "excited", "happy", "scared", "angry", "shout", "sad", "whisper", "nervous", "proud", "deadpan", "creepy"}

def check(story, deep=False, fix=False):
    if story.get("engine") == "kit":
        return check_kit(story, deep, fix)
    err = []
    if not re.fullmatch(r"S\d{4}", story.get("id", "")): err.append("id must look like S0012")
    for k in ("rule", "title", "description", "parts"):
        if not story.get(k): err.append(f"missing {k}")
    tags = story.get("hashtags", [])
    if not (3 <= len(tags) <= 8 and all(isinstance(t, str) and t.startswith("#") for t in tags)):
        err.append("hashtags: 3-8 topic tags starting with #")
    parts = story.get("parts", [])
    if len(parts) not in (1, 2, 3, 4, 5): err.append("a story has 1 to 5 parts")
    if not _hook(story.get("rule", "")): err.append("rule must start with 'In this town, ...' (or 'In this kingdom, ...', 'At this academy, ...')")
    for i, p in enumerate(parts, 1):
        tag = f"part {i}"
        if p.get("part") != i or p.get("parts") != len(parts): err.append(f"{tag}: part/parts numbering")
        cast = p.get("cast", {})
        if "hero" not in cast: err.append(f"{tag}: cast needs a 'hero'")
        for k, v in cast.items():
            if v not in STYLES: err.append(f"{tag}: unknown character style '{v}'")
        s = p.get("setting", {})
        if s.get("time", "day") not in TIMES: err.append(f"{tag}: time")
        if s.get("weather", "clear") not in WEATHERS: err.append(f"{tag}: weather")
        if s.get("location", "street") not in LOCATIONS: err.append(f"{tag}: location")
        if p.get("mood", "upbeat") not in MOODS: err.append(f"{tag}: mood")
        if i > 1 and not p.get("recap"): err.append(f"{tag}: parts 2+ need recap lines")
        beats = p.get("beats", [])
        if not 11 <= len(beats) <= 20: err.append(f"{tag}: 11-20 beats (has {len(beats)})")
        wc = words(p) + sum(len(x.split()) for x in p.get("recap", []))
        if not 100 <= wc <= 210: err.append(f"{tag}: spoken words should be 100-210, aim for 140-180 (has {wc})")
        if i == 1 and not _hook(beats[0].get("line", "")):
            err.append("part 1 must open with 'In this town...'")
        for j, b in enumerate(beats, 1):
            bt = f"{tag} beat {j}"
            if b.get("shot") not in SHOTS: err.append(f"{bt}: unknown shot '{b.get('shot')}'"); continue
            who = b.get("who")
            for w in (who if isinstance(who, list) else [who] if who else []):
                if w not in cast: err.append(f"{bt}: '{w}' not in cast")
            if b["shot"] == "two" and not (isinstance(who, list) and len(who) == 2): err.append(f"{bt}: 'two' needs who:[a,b]")
            if b["shot"] in ("track", "closeup", "hero_vs_crowd") and not who: err.append(f"{bt}: needs who")
            for k in ("action", "hero_action", "action_a", "action_b"):
                if k in b and b[k] not in ACTIONS: err.append(f"{bt}: bad {k} '{b[k]}'")
            if "crowd" in b and b["crowd"] not in CROWD: err.append(f"{bt}: bad crowd '{b['crowd']}'")
            for k in ("emotion", "emotion_other"):
                if k in b and b[k] not in EMOTIONS: err.append(f"{bt}: bad {k}")
            v = b.get("voice", "narrator")
            if v != "narrator" and v not in cast: err.append(f"{bt}: voice '{v}' not in cast")
            if len(b.get("line", "").split()) > 16: err.append(f"{bt}: line longer than 16 words")
            if b["shot"] == "vehicle" and b.get("vehicle", "bus") not in ("bus", "car"): err.append(f"{bt}: vehicle bus|car")
    return err

def main(files):
    fix = "--fix" in files  # with --deep: let the engine move people / turn cameras to clear layout errors, save the result
    deep = "--deep" in files or fix; files = [f for f in files if f not in ("--deep", "--fix")]
    files = files or sorted(glob.glob(os.path.join(C.STORIES, "S*.json")))
    bad = 0
    for f in files:
        story = C.load(f)
        e = check(story, deep, fix)
        if fix: C.save(f, story)
        print(("OK   " if not e else "FAIL ") + os.path.basename(f))
        for x in e: print("   -", x)
        bad += bool(e)
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main(sys.argv[1:])
