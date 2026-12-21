"""Make the next video and send it to Telegram for approval.

Runs a few times a day (GitHub Actions). Respects videos_per_day and max_pending.
`python -m pipeline.produce --local` renders without Telegram/GitHub (for testing).
"""
import argparse, json, os, sys
from engine.render import render_part
from . import common as C, planner, writer, captions

def caption(job, seed):
    m, p = job["meta"], job["data"]
    part = f"Parte {job['part']}/{p['parts']}" if p["parts"] > 1 else "Storia singola"
    c = captions.build(m, job["part"], "instagram")
    return (f"🎬 {m['id']} · {part} · variante {seed}\n\n{c['title']}\n\n{c['description']}\n\n"
            f"{' '.join(c['hashtags'])}")

def title_for(job):
    m, p = job["meta"], job["data"]
    t = m["title"]
    if p["parts"] > 1: t += f" (Part {job['part']}/{p['parts']})"
    return t[:90]

def render_job(job, seed=0):
    vid = C.video_id(job["story"], job["part"])
    out = os.path.join(C.OUT, vid + ".mp4")
    if "story" in job["data"]:  # kit engine (Three.js + HyperFrames)
        from .kit_render import render, part_hash, deliver
        h = part_hash(job["data"])
        if C.reuse_video(vid, h):  # same story already rendered by an earlier (failed) run
            print(f"reusing the stored render of {vid}")
            deliver(out, job["data"], label=False, speed=False)  # older renders may still be too big for Telegram
            dur = float(__import__("subprocess").run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip() or 0)
        else:
            dur = render(job["data"], out)
        job["hash"] = h
    else:
        dur = render_part(job["data"], out, job["prev"], seed=seed)
    return vid, out, dur

def demos(path, job):
    """Until the music level is confirmed (/livello): 3 YouTube levels and the Instagram simulation of this video."""
    from . import sounds, telegram
    if sounds.load().get("calibrated"): return
    fam, e = sounds.pick(job["meta"], job["part"])
    import subprocess
    cut = path.replace(".mp4", "_demo.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "2", "-t", "28", "-i", path, "-c", "copy", cut], check=True)
    music = os.path.join(C.ROOT, e["mp3"]) if e and e.get("mp3") else sounds._theme_wav(fam, 30, job["meta"].get("id", ""))
    telegram.send("🎚 Prova livelli (28 s di questo video). Le 3 versioni YouTube hanno la musica a 3 altezze; scegli con /livello. "
                  "Dopo, arriva la simulazione di come suonerà su Instagram.")
    for db, lab in ((20, "BASSA"), (14, "MEDIA"), (9, "ALTA")):
        out = sounds.mix(cut, cut.replace(".mp4", f"_{db}.mp4"), music, ratio_db=db, trim_db=(e or {}).get("trim_db", 0))
        telegram.send_clip(out, f"YouTube · musica {lab} ({db} dB sotto la voce) → /livello {db}")
    if e and e.get("ig_audio_id") and e.get("ig_ok", True):
        r = sounds.ig_simulation(cut, e, cut.replace(".mp4", "_ig.mp4"))
        if r:
            telegram.send_clip(r[0], f"Instagram (simulazione) · suono «{e.get('title')}» al {r[1]['audio_volume']}% sotto la voce al 100%, "
                                     f"livello attuale {sounds.load()['ratio_db']:g} dB. Instagram non abbassa la musica quando si parla.")

def next_slot(cfg, within_h=4.0):
    """The next fixed delivery time (config "slots", Italian time) within a few hours, as a UTC ISO string."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(cfg.get("slots_tz", "Europe/Rome")); now = dt.datetime.now(tz)
    for day in (0, 1):
        for hm in sorted(cfg.get("slots", [])):
            h, m = map(int, hm.split(":"))
            t = (now + dt.timedelta(days=day)).replace(hour=h, minute=m, second=0, microsecond=0)
            if now < t <= now + dt.timedelta(hours=within_h):
                return t.astimezone(dt.timezone.utc).isoformat()
    return None

def send_bundle(b, job=None):
    """Sends a finished video (and its notes) to Telegram; returns the message."""
    from . import telegram
    path, vid = b["path"], b["vid"]
    msg = telegram.send_video(b["preview"], b["caption"], vid)
    cover = path.replace(".mp4", "_cover.jpg")
    if b.get("thumb_t") is not None and os.path.exists(cover):
        try: telegram.send_photo(cover, f"🖼 Miniatura di {vid} (secondo {b['thumb_t']:.1f}). Va da sola su YouTube e Instagram; su TikTok sceglila come copertina.")
        except Exception as e: print("cover not sent:", e)
    if b.get("clean") and job:
        try: demos(path, job)
        except Exception as ex: print("demos failed:", ex)
    if os.path.exists(path + ".layout.txt"):  # layout errors the automatic fixes couldn't clear
        try: telegram.send("⚠️ " + vid + ": possibili errori grafici rimasti (controlla questi momenti prima di approvare):\n" + open(path + ".layout.txt", encoding="utf-8").read()[:1500])
        except Exception as e: print("layout notes not sent:", e)
    if os.path.exists(path + ".notes.txt"):  # earshot's listening notes on the sound
        try: telegram.send("👂 Earshot ha ascoltato " + vid + ":\n" + open(path + ".notes.txt", encoding="utf-8").read())
        except Exception as e: print("notes not sent:", e)
    return msg

def announce():
    """After the morning batch: one message listing the day's videos with the publishing times and 📤 Pubblica tutto."""
    from . import telegram, schedule
    st = C.fresh_state(); cfg = C.config()
    day = C.local_now(cfg).strftime("%Y-%m-%d")
    items = sorted((p for p in st.get("pending", []) if p.get("batch") == day and not p.get("publish_at")), key=lambda p: (p["story"], p["part"]))
    if not items:
        telegram.send("⚠️ Stamattina non è arrivato nessun video: controlla i rendering o premi /nuovo."); return
    times = schedule.free_times(st, len(items), cfg)
    lines = [f"• {t.strftime('%H:%M')} → {p['title']}" for p, t in zip(items, times)]
    telegram.send_buttons("🗓 Video di oggi (" + str(len(items)) + "):\n" + "\n".join(lines) +
                          "\n\nGuardali uno per uno: ✅ prenota il singolo video, 🔁 lo rifà, ❌ lo scarta. Oppure:",
                          [[{"text": "📤 Pubblica tutto agli orari", "callback_data": "all:" + day}]])

def deliver():
    """Deliver job: waits for the fixed time, sends the held video, records its message."""
    import json, time, datetime as dt
    f = os.path.join(C.OUT, "outbox.json")
    if not os.path.exists(f): print("nothing to deliver"); return
    b = json.load(open(f))
    wait = (dt.datetime.fromisoformat(b["send_at"]) - dt.datetime.now(dt.timezone.utc)).total_seconds()
    st = C.fresh_state()
    item = next((p for p in st.get("pending", []) if p["vid"] == b["vid"]), None)
    if item is None: print("already handled"); return
    if wait > 0: print(f"waiting {wait/60:.0f} min"); time.sleep(wait)
    meta = C.stories().get(b["story"])
    job = {"story": b["story"], "part": b["part"], "meta": meta, "data": meta["parts"][b["part"] - 1]} if meta else None
    msg = send_bundle(b, job)
    st = C.fresh_state()
    for p in st.get("pending", []):
        if p["vid"] == b["vid"]: p["message_id"] = msg["message_id"]; p.pop("send_at", None)
    C.save_state(st)

def run(local=False, force=False, story=None, scheduled=False, part=None, batch=False):
    cfg, st = C.config(), C.state()
    # 1) keep the story queue filled (only if an API key is configured)
    if not batch and os.environ.get("ANTHROPIC_API_KEY") and planner.queued_videos(st) < cfg.get("min_queued_videos", 4):
        writer.write_api(cfg.get("write_batch", 3))
    # 2) limits
    made_today = st.setdefault("produced", {}).get(C.today(), 0)
    if not force and not scheduled and made_today >= cfg.get("videos_per_day", 1):
        print("daily limit reached"); return
    if not force and len(st.get("pending", [])) >= cfg.get("max_pending", 2):
        print("waiting for approvals"); return
    send_at = next_slot(cfg) if scheduled else None
    if batch: force = True   # the morning batch: one of the day's videos, sent at once
    job = planner.next_job(st, only=story, part=part)
    if not job and story:  # a 🔁 may have been saved a moment after this run started: read the state again
        import time; time.sleep(20); st = C.fresh_state(); job = planner.next_job(st, only=story)
    if not job and story:
        print(f"{story}: nothing to render (already waiting or published)"); return
    if not job and any(planner.held(m) for m in C.stories().values()):
        print("only saga episodes left: they wait for the saga start (config schedule.from)"); return
    if not job:
        msg = "📭 Coda vuota: servono nuove storie (attività programmata di Claude o ANTHROPIC_API_KEY)."
        print(msg)
        if not local and os.environ.get("TELEGRAM_BOT_TOKEN"):
            from . import telegram; telegram.send(msg)
        return
    vid, path, dur = render_job(job)
    print(f"rendered {vid} {dur:.1f}s")
    if local: return path
    from . import telegram
    C.store_video(path, job.get("hash"))
    preview, note = path, ""
    from .kit_render import external
    clean = "story" in job["data"] and external(job["data"])
    if clean:  # show the YouTube version: clean video + its music
        try:
            from . import sounds
            preview, fam, e = sounds.youtube_version(path, job["meta"], job["part"])
            note = (f"\n🎵 {sounds.NAME[fam]}: " + (f"{e.get('title')}" + ("" if e.get("ig_audio_id") else " (solo YouTube)") if e
                    else "nostra musica (nessun suono impostato per questa famiglia: /suoni)"))
        except Exception as ex:
            print("preview mix failed:", ex); preview = path
    impacts = None
    try: impacts = json.load(open(path + ".impacts.json")) or None
    except Exception: pass
    thumb_t = None
    try:
        from . import thumbs
        thumb_t = thumbs.pick(preview); thumbs.frame(preview, thumb_t, path.replace(".mp4", "_cover.jpg"))
    except Exception as e: print("cover failed:", e)
    bundle = {"vid": vid, "story": job["story"], "part": job["part"], "path": path, "preview": preview, "thumb_t": thumb_t,
              "caption": caption(job, 0) + note, "clean": clean, "send_at": send_at}
    msg = {"message_id": None}
    if send_at:  # scheduled run: the deliver job sends it at the fixed time
        import json
        json.dump(bundle, open(os.path.join(C.OUT, "outbox.json"), "w"))
    else:
        msg = send_bundle(bundle, job)
    st = C.fresh_state()  # the listener may have published or discarded things during the render
    made_today = st.setdefault("produced", {}).get(C.today(), 0)
    st.setdefault("pending", [])
    st["pending"].append({"vid": vid, "story": job["story"], "part": job["part"], "seed": 0,
                          "message_id": msg["message_id"], "title": title_for(job), "created": C.now(),
                          "clean": clean, "thumb_t": thumb_t, "impacts": impacts, **({"send_at": send_at} if send_at else {}),
                          **({"batch": C.local_now(cfg).strftime("%Y-%m-%d")} if batch or C.saga_mode(cfg) else {})})
    st["produced"][C.today()] = made_today + 1
    st.setdefault("log", []).append({"t": C.now(), "event": "produced", "vid": vid})
    C.save_state(st)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--story", default=None)
    ap.add_argument("--scheduled", action="store_true"); ap.add_argument("--deliver", action="store_true")
    ap.add_argument("--part", type=int, default=None); ap.add_argument("--batch", action="store_true")
    ap.add_argument("--announce", action="store_true")
    a = ap.parse_args()
    if a.deliver: deliver()
    elif a.announce: announce()
    else: run(local=a.local, force=a.force, story=a.story, scheduled=a.scheduled, part=a.part or None, batch=a.batch)
