"""Story pattern (config.json "pattern": 3-3-2-4-1-3-5-1-2 after the pilot) and the order in which parts are produced.

Each story is written whole (all its parts at once, so the series stays consistent);
parts are produced and published in order, one at a time.
"""
import os
from . import common as C

def slot_sizes(n, cfg=None, pl=None):
    """Sizes (number of parts) of the next n stories to write, following the pattern."""
    cfg = cfg or C.config(); pl = pl or C.plan()
    pat = cfg.get("pattern", [3, 3, 2, 4, 1, 3, 5, 1, 2]); pos = pl.get("pattern_pos", 0)
    return [pat[(pos + i) % len(pat)] for i in range(n)]

def advance(pl, cfg=None):
    cfg = cfg or C.config(); pat = cfg.get("pattern", [3, 3, 2, 4, 1, 3, 5, 1, 2])
    pl["pattern_pos"] = (pl.get("pattern_pos", 0) + 1) % len(pat)
    pl["next_story_num"] = pl.get("next_story_num", 1) + 1
    return pl

def story_status(st, sid):
    return st.setdefault("stories", {}).setdefault(sid, {"published": [], "discarded": False})

def ready(story):
    """Only stories that pass today's rules get rendered (kit engine, length for the fast pace, no known layout errors)."""
    lc = C.load(os.path.join(C.DATA, "layout_check.json"), {}) or {}
    sid = story.get("id", "")
    if sid in lc:  # layout errors the automatic fixes can't clear: wait for the writer (a rewrite changes the hash)
        import hashlib
        try:
            if hashlib.sha1(open(os.path.join(C.STORIES, sid + ".json"), "rb").read()).hexdigest()[:12] == lc[sid].get("hash"):
                return False
        except OSError:
            pass
    if C.config().get("kit_only", True) and story.get("engine") != "kit":
        return False
    if story.get("pilot"): return True   # special episode, written by hand, outside the length rules
    from .validate import check
    return not check(story)

def held(story, cfg=None):
    """A saga episode (era medieval) before the saga starts (config schedule.from): not rendered yet."""
    eras = {(p.get("story") or {}).get("era") for p in story.get("parts", [])}
    return "medieval" in eras and not C.saga_mode(cfg)

def day_jobs(n, st=None, sts=None):
    """The next n videos to render together (the morning batch): distinct (story, part), in order."""
    st = st if st is not None else C.state(); sts = sts or C.stories()
    import copy
    fake = {"pending": list(st.get("pending", [])), "stories": copy.deepcopy(st.get("stories", {}))}
    out = []
    for _ in range(n):
        j = next_job(fake, sts)
        if not j: break
        out.append({"story": j["story"], "part": j["part"]})
        fake["pending"].append({"vid": C.video_id(j["story"], j["part"])})
    return out

def next_job(st=None, sts=None, only=None, part=None):
    """First story (by id) that is not finished: its next part. None if the queue is empty."""
    st = st if st is not None else C.state(); sts = sts or C.stories()
    busy = {p["vid"] for p in st.get("pending", [])}
    for sid, story in sts.items():
        if only and sid != only: continue
        if story.get("pilot") and only != sid: continue   # the pilot is produced only on request (/nuovo S0000)
        if only != sid and held(story): continue           # saga episodes wait for config schedule.from
        ss = story_status(st, sid)
        if ss["discarded"]: continue
        n = len(story["parts"])
        nxt = part or len(ss["published"]) + 1
        while nxt <= n and C.video_id(sid, nxt) in busy:
            nxt += 1  # this part is waiting (or about to be published by hand): a series goes on with its next part
        if nxt > n: continue
        if not ss["published"] and not ready(story):
            continue  # old format or not up to the current rules: waits for the writer to redo it
        prev = [story["parts"][i] for i in range(nxt - 1)]
        return {"story": sid, "part": nxt, "data": story["parts"][nxt - 1], "prev": prev, "meta": story}
    return None

def queued_videos(st=None, sts=None):
    st = st if st is not None else C.state(); sts = sts or C.stories()
    total = 0
    for sid, story in sts.items():
        ss = story_status(st, sid)
        if not ss["discarded"] and not story.get("pilot"):
            total += len(story["parts"]) - len(ss["published"])
    return total

if __name__ == "__main__":
    import json
    print(json.dumps({"next_slots": slot_sizes(6), "queued_videos": queued_videos(),
                      "next_job": (lambda j: j and {"story": j["story"], "part": j["part"]})(next_job())}, indent=2))
