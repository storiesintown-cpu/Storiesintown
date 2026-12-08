"""Writes new stories following the 1-1-3-1-1-2 pattern.

Two ways to use it:
  python -m pipeline.writer --brief 7    -> prints what the next 7 stories must be (for a Claude scheduled task)
  python -m pipeline.writer --api 7      -> writes them with the Anthropic API (needs ANTHROPIC_API_KEY)
"""
import argparse, json, os, re, sys
import requests
from . import common as C, planner, validate

def used_rules():
    return [s.get("rule", "") for s in C.stories().values()]

def brief(n):
    cfg, pl = C.config(), C.plan()
    sizes = planner.slot_sizes(n, cfg, pl)
    num = pl.get("next_story_num", 1)
    return {"stories_to_write": [{"id": f"S{num + i:04d}", "parts": k} for i, k in enumerate(sizes)],
            "used_rules": used_rules(), "save_to": "data/stories/<id>.json",
            "after_saving": "run: python -m pipeline.writer --commit-plan <how many you wrote>",
            "format": "see writer/prompt.md"}

def call_claude(system, user, cfg):
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=300, headers={
        "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
        "content-type": "application/json"}, json={
        "model": cfg.get("writer_model", "claude-sonnet-5-5"), "max_tokens": 12000,
        "system": system, "messages": [{"role": "user", "content": user}]})
    r.raise_for_status()
    text = "".join(b.get("text", "") for b in r.json()["content"] if b.get("type") == "text")
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0))

def write_api(n):
    cfg = C.config()
    system = open(os.path.join(C.ROOT, "writer", "prompt.md")).read()
    written = 0
    for _ in range(n):
        pl = C.plan(); size = planner.slot_sizes(1, cfg, pl)[0]; sid = f"S{pl.get('next_story_num', 1):04d}"
        user = (f"Write story {sid} with exactly {size} part(s).\nRules already used (do not reuse):\n- " +
                "\n- ".join(used_rules()[-150:]))
        story, errors = None, []
        for attempt in range(3):
            msg = user if not errors else user + "\n\nYour previous JSON had these problems, fix them:\n- " + "\n- ".join(errors)
            try:
                story = call_claude(system, msg, cfg)
            except (ValueError, KeyError) as e:
                errors = [f"invalid JSON: {e}"]; continue
            story["id"] = sid
            errors = validate.check(story)
            if not errors: break
        if errors:
            print(f"{sid}: giving up: {errors}", file=sys.stderr); break
        C.save(os.path.join(C.STORIES, sid + ".json"), story)
        C.save_plan(planner.advance(pl, cfg)); written += 1
        print(f"wrote {sid} ({size} parts): {story['rule']}")
    return written

def commit_plan(k):
    pl, cfg = C.plan(), C.config()
    for _ in range(k): planner.advance(pl, cfg)
    C.save_plan(pl); print(json.dumps(pl))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--brief", type=int); g.add_argument("--api", type=int); g.add_argument("--commit-plan", type=int)
    a = ap.parse_args()
    if a.brief: print(json.dumps(brief(a.brief), indent=2, ensure_ascii=False))
    elif a.api: write_api(a.api)
    else: commit_plan(a.commit_plan)
