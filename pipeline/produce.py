"""Make the next video and send it to Telegram for approval.

Runs a few times a day (GitHub Actions). Respects videos_per_day and max_pending.
`python -m pipeline.produce --local` renders without Telegram/GitHub (for testing).
"""
import argparse, os, sys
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
    from . import sounds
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

def run(local=False, force=False, story=None):
    cfg, st = C.config(), C.state()
    # 1) keep the story queue filled (only if an API key is configured)
    if os.environ.get("ANTHROPIC_API_KEY") and planner.queued_videos(st) < cfg.get("min_queued_videos", 4):
        writer.write_api(cfg.get("write_batch", 3))
    # 2) limits
    made_today = st.setdefault("produced", {}).get(C.today(), 0)
    if not force and made_today >= cfg.get("videos_per_day", 1):
        print("daily limit reached"); return
    if not force and len(st.get("pending", [])) >= cfg.get("max_pending", 2):
        print("waiting for approvals"); return
    job = planner.next_job(st, only=story)
    if not job and story:  # a 🔁 may have been saved a moment after this run started: read the state again
        import time; time.sleep(20); st = C.fresh_state(); job = planner.next_job(st, only=story)
    if not job and story:
        print(f"{story}: nothing to render (already waiting or published)"); return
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
    msg = telegram.send_video(preview, caption(job, 0) + note, vid)
    if clean:
        try: demos(path, job)
        except Exception as ex: print("demos failed:", ex)
    if os.path.exists(path + ".layout.txt"):  # layout errors the automatic fixes couldn't clear
        try: telegram.send("⚠️ " + vid + ": possibili errori grafici rimasti (controlla questi momenti prima di approvare):\n" + open(path + ".layout.txt", encoding="utf-8").read()[:1500])
        except Exception as e: print("layout notes not sent:", e)
    if os.path.exists(path + ".notes.txt"):  # earshot's listening notes on the sound
        try: telegram.send("👂 Earshot ha ascoltato " + vid + ":\n" + open(path + ".notes.txt", encoding="utf-8").read())
        except Exception as e: print("notes not sent:", e)
    st = C.fresh_state()  # the listener may have published or discarded things during the render
    made_today = st.setdefault("produced", {}).get(C.today(), 0)
    st.setdefault("pending", [])
    st["pending"].append({"vid": vid, "story": job["story"], "part": job["part"], "seed": 0,
                          "message_id": msg["message_id"], "title": title_for(job), "created": C.now(),
                          "clean": clean})
    st["produced"][C.today()] = made_today + 1
    st.setdefault("log", []).append({"t": C.now(), "event": "produced", "vid": vid})
    C.save_state(st)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--story", default=None)
    a = ap.parse_args()
    run(local=a.local, force=a.force, story=a.story)
