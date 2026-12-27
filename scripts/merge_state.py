"""JSON-aware merge of data/state.json (a text merge can nest keys or drop entries).
usage: merge_state.py MINE THEIRS OUT [BASE]  — MINE = this run's state, THEIRS = what is on the remote now,
BASE = the state this run started from (a video in BASE that either side removed stays removed)."""
import json, sys

mine, theirs = (json.load(open(p)) for p in sys.argv[1:3])
out = dict(theirs)
st = {}
for src in (theirs.get("stories", {}), mine.get("stories", {})):
    for sid, x in src.items():
        if not isinstance(x, dict): continue
        y = st.setdefault(sid, {"published": [], "discarded": False})
        y["published"] = sorted(set(y.get("published", [])) | set(x.get("published", [])))
        y["discarded"] = bool(y.get("discarded") or x.get("discarded"))
        for k, v in x.items():
            if k not in ("published", "discarded"): y[k] = v
out["stories"] = st
done = {f"{sid}_p{n}" for sid, x in st.items() for n in x["published"]} | {f"{sid}_p{n}" for sid, x in st.items() if x["discarded"] for n in range(1, 9)}
# a video that one side removed from the waiting list (published, discarded, redone) stays removed;
# a new one that only this run added is kept; for the same video the fields are joined (this run's values win:
# a booking time or a 'reminded' flag set here must not be lost)
tv = {q["vid"]: q for q in theirs.get("pending", [])}; mv = {q["vid"]: q for q in mine.get("pending", [])}
base = set()
if len(sys.argv) > 4:
    try: base = {q["vid"] for q in json.load(open(sys.argv[4])).get("pending", [])}
    except Exception: base = set()
pend = []
for vid in list(tv) + [v for v in mv if v not in tv]:
    if vid in done or (vid in base and (vid not in tv or vid not in mv)): continue
    a, b = tv.get(vid), mv.get(vid)
    if a is None or b is None: pend.append(a or b); continue
    m = {**a, **{k: v for k, v in b.items() if v is not None}}   # same video: keep every field, this run's values win
    if a.get("message_id") and not b.get("message_id"): m["message_id"] = a["message_id"]
    pend.append(m)
out["pending"] = pend
out["produced"] = {d: max(theirs.get("produced", {}).get(d, 0), mine.get("produced", {}).get(d, 0)) for d in set(theirs.get("produced", {})) | set(mine.get("produced", {}))}
out["telegram_offset"] = max(theirs.get("telegram_offset", 0) or 0, mine.get("telegram_offset", 0) or 0)
out["slot_runs"] = dict(sorted({**theirs.get("slot_runs", {}), **mine.get("slot_runs", {})}.items())[-12:])
seen, log = set(), []
for e in theirs.get("log", []) + mine.get("log", []):
    k = json.dumps(e, sort_keys=True)
    if k not in seen: seen.add(k); log.append(e)
out["log"] = log[-400:]
for k, v in mine.items():
    if k not in out: out[k] = v
json.dump(out, open(sys.argv[3], "w"), indent=2, ensure_ascii=False)
