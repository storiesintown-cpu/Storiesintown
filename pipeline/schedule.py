"""Saga mode (config "schedule"): the day's videos arrive together in the morning; ✅ or 📤 Pubblica tutto books each one
for a publishing time; the listener publishes it then (YouTube, Instagram, Facebook, Threads) and, a few minutes before,
sends the video for TikTok (published by hand)."""
import datetime as dt
from . import common as C


def _times_from(now, cfg, days=3):
    sc = C.schedule_cfg(cfg)
    for d in range(days):
        day = now + dt.timedelta(days=d)
        if C.rest_day(cfg, day.strftime("%Y-%m-%d")): continue
        for hm in sorted(sc.get("times", [])):
            h, m = map(int, hm.split(":"))
            yield day.replace(hour=h, minute=m, second=0, microsecond=0)


def booked(st):
    return {p["publish_at"] for p in st.get("pending", []) if p.get("publish_at")}


def free_times(st, n, cfg=None, now=None):
    """The next n publishing times not taken yet, at least 15 minutes from now (Italian time, aware datetimes)."""
    cfg = cfg or C.config(); now = now or C.local_now(cfg)
    taken = booked(st); out = []
    for t in _times_from(now, cfg):
        if t < now + dt.timedelta(minutes=15): continue
        iso = t.astimezone(dt.timezone.utc).isoformat()
        if iso in taken: continue
        out.append(t)
        if len(out) == n: break
    return out


def book(item, st, cfg=None):
    """Gives the video the earliest free publishing time; returns it (local datetime) or None."""
    if item.get("publish_at"):
        return dt.datetime.fromisoformat(item["publish_at"]).astimezone(C.local_now(cfg).tzinfo)
    t = free_times(st, 1, cfg)
    if not t: return None
    item["publish_at"] = t[0].astimezone(dt.timezone.utc).isoformat()
    return t[0]


def reorder(st, cfg=None):
    """Keeps a series in its order whatever order the videos were approved in: the booked times still ahead (not yet
    reminded, at least 15 minutes away) are given out again in story order. Returns the videos whose time changed."""
    now = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=15)
    mov = [p for p in st.get("pending", []) if p.get("publish_at") and p.get("story") and not p.get("reminded")
           and dt.datetime.fromisoformat(p["publish_at"]) > now]
    times = sorted((p["publish_at"] for p in mov), key=dt.datetime.fromisoformat)
    changed = []
    for p, t in zip(sorted(mov, key=lambda p: (p["story"], p.get("part", 0))), times):
        if p["publish_at"] != t:
            p["publish_at"] = t; changed.append(p)
    return changed


def due(st, cfg=None):
    """(reminders, publications): pending videos whose TikTok reminder or publishing time has come."""
    cfg = cfg or C.config(); now = dt.datetime.now(dt.timezone.utc)
    lead = dt.timedelta(minutes=C.schedule_cfg(cfg).get("tiktok_reminder_min", 5))
    rem, pub = [], []
    for p in st.get("pending", []):
        if not p.get("publish_at"): continue
        t = dt.datetime.fromisoformat(p["publish_at"])
        if not p.get("reminded") and now >= t - lead: rem.append(p)
        if now >= t: pub.append(p)
    return rem, pub
