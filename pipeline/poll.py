"""Read the Telegram buttons and act: ✅ publish, 🔁 re-render, ❌ discard.

`python -m pipeline.poll --listen 340` keeps listening (Telegram long polling) for that many minutes and answers each
press within seconds; the approvals workflow runs it back to back. Text commands in the chat:
/stato  – queue and pending videos      /nuovo – make the next video now (ignores the daily limit)
"""
import os, sys, time, traceback
from . import common as C, planner, telegram, produce, captions

def publish(item, st):
    cfg = C.config(); plats = cfg.get("platforms", {})
    sts = C.stories(); meta = sts[item["story"]]; pn = item["part"]
    path = C.fetch_video(item["vid"])
    yt, ig, tt = (captions.build(meta, pn, p) for p in ("youtube", "instagram", "tiktok"))
    ig_manual = None; tt_comment = None
    res, notes = {}, []
    if plats.get("youtube"):
        try:
            from .publish_youtube import upload
            r = upload(path, yt["title"], yt["description"], yt["tags"], cfg); res["youtube"] = r
            try:
                from .publish_youtube import comment
                comment(r["id"], yt["comment"]); r["comment"] = True
            except Exception as ce:
                r["comment_error"] = str(ce)[:300]; print("youtube comment:", ce)
                notes.append("💬 YouTube: commento con gli hashtag non riuscito (manca il permesso commenti). Commenta a mano:\n" + yt["comment"])
            notes.append(f"▶️ YouTube: {r['url']}" + (" (PRIVATO: progetto Google da verificare)" if r.get("privacy") == "private" and cfg['youtube'].get('privacy') != "private" else ""))
        except Exception as e:
            notes.append(f"⚠️ YouTube non riuscito: {e}"); traceback.print_exc()
            res["youtube_error"] = str(e)[:900]
    if plats.get("instagram"):
        try:
            from .publish_instagram import upload
            r = upload(path, ig["caption"], cfg); res["instagram"] = r
            if r.get("retried"): print("instagram needed:", r["retried"])
            try:
                from .publish_instagram import comment as ig_comment
                ig_comment(r["id"], ig["comment"], cfg); r["comment"] = True
            except Exception as ce:
                r["comment_error"] = str(ce)[:300]; print("instagram comment:", ce)
                notes.append("💬 Instagram: commento con gli hashtag non riuscito. Commenta a mano:\n" + ig["comment"])
            notes.append(f"📸 Instagram: {r['url']}")
        except Exception as e:
            notes.append(f"⚠️ Instagram non riuscito: {e}"); traceback.print_exc()
            res["instagram_error"] = str(e)[:900]
            ig_manual = ig["caption"]
    if plats.get("tiktok"):
        try:
            from .publish_tiktok import upload
            r = upload(path, tt["caption"], cfg); res["tiktok"] = r
            if r.get("mode") == "inbox":
                notes.append("📥 TikTok: bozza inviata. Apri TikTok → tocca la notifica nella posta in arrivo → incolla il testo qui sotto → Pubblica.")
            else:
                notes.append("🎵 TikTok: caricato come video PRIVATO (Solo io) con descrizione e 5 hashtag. Apri il profilo → video → ⋯ → Impostazioni privacy → Tutti.")
            tt_comment = tt["comment"]
        except Exception as e:
            notes.append(f"⚠️ TikTok non riuscito: {e}. Caricalo a mano con il testo qui sotto."); traceback.print_exc()
            res["tiktok_error"] = str(e)[:900]
    else:
        notes.append("🎵 TikTok: salva il video qui sopra e caricalo a mano con il testo qui sotto.")
    ss = planner.story_status(st, item["story"])
    if any(k in res for k in ("youtube", "instagram", "tiktok")) or not any(plats.values()):
        ss["published"].append(item["part"])
        st.setdefault("log", []).append({"t": C.now(), "event": "published", "vid": item["vid"], "res": res})
    if ig_manual:
        notes.append("📸 Testo per caricare a mano su Instagram:\n\n" + ig_manual)
    if tt_comment:
        notes.append("💬 TikTok: appena è pubblico, commenta con:\n" + tt_comment)
    return res, notes, tt["caption"]

def handle_callback(cb, st):
    data = cb.get("data", ""); action, _, vid = data.partition(":")
    item = next((p for p in st.get("pending", []) if p["vid"] == vid), None)
    if not item:
        telegram.answer(cb["id"], "Già gestito."); return
    if action == "ok":
        telegram.answer(cb["id"], "Pubblico…")
        res, notes, text = publish(item, st)
        st["pending"].remove(item)
        telegram.edit_caption(item["message_id"], f"✅ PUBBLICATO\n{item['title']}")
        telegram.send("\n".join(notes))
        telegram.send(text)  # TikTok text alone, easy to copy
        C.drop_video(vid)
    elif action == "redo":
        telegram.answer(cb["id"], "Rifaccio il video (circa un'ora)…")
        st["pending"].remove(item)
        C.drop_video(vid)
        telegram.edit_caption(item["message_id"], f"🔁 In rifacimento (arriva tra circa un'ora)\n{item['title']}")
        C.save_state(st); C.commit_state()  # the new render must see that this video is no longer waiting
        if not C.dispatch("produce.yml", story=item["story"]):
            telegram.send("⚠️ Non riesco ad avviare il nuovo rendering: premi /nuovo")
    elif action == "no":
        telegram.answer(cb["id"], "Scartato.")
        st["pending"].remove(item)
        planner.story_status(st, item["story"])["discarded"] = True
        telegram.edit_caption(item["message_id"], f"❌ SCARTATO (storia {item['story']} saltata)\n{item['title']}")
        C.drop_video(vid)
        st.setdefault("log", []).append({"t": C.now(), "event": "discarded", "vid": vid})

def handle_text(msg, st):
    text = (msg.get("text") or "").strip().lower()
    if text.startswith("/stato"):
        pend = "\n".join(f"• {p['vid']} – {p['title']}" for p in st.get("pending", [])) or "nessuno"
        nxt = planner.next_job(st)
        telegram.send(f"⏳ In attesa di approvazione:\n{pend}\n\n📚 Video in coda: {planner.queued_videos(st)}\n"
                      f"➡️ Prossimo: {nxt['story'] + ' parte ' + str(nxt['part']) if nxt else 'nessuno (servono storie)'}\n"
                      f"🧩 Prossimi formati: {planner.slot_sizes(6)}")
    elif text.startswith("/nuovo"):
        ok = C.dispatch("produce.yml")
        telegram.send("🎬 Preparo il prossimo video: arriva tra circa un'ora." if ok else "⚠️ Non riesco ad avviare il video.")

def run():
    st = C.state(); me = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
    ups = telegram.updates(st.get("telegram_offset", 0))
    print(f"{len(ups)} updates:", [[k for k in u if k != "update_id"] for u in ups])
    for u in ups:
        st["telegram_offset"] = u["update_id"] + 1
        try:
            if "callback_query" in u and str(u["callback_query"]["message"]["chat"]["id"]) == me:
                handle_callback(u["callback_query"], st)
            elif "message" in u and str(u["message"]["chat"]["id"]) == me:
                handle_text(u["message"], st)
        except Exception as e:
            traceback.print_exc(); telegram.send(f"⚠️ Errore: {e}")
        C.save_state(st)
    C.save_state(st)

def handle(u, st, me):
    st["telegram_offset"] = u["update_id"] + 1
    try:
        if "callback_query" in u and str(u["callback_query"]["message"]["chat"]["id"]) == me:
            handle_callback(u["callback_query"], st)
        elif "message" in u and str(u["message"]["chat"]["id"]) == me:
            handle_text(u["message"], st)
    except Exception as e:
        traceback.print_exc(); telegram.send(f"⚠️ Errore: {e}")

def listen(minutes):
    """Answers every press within a few seconds for `minutes`, saving the state after each one."""
    me = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
    end = time.time() + minutes * 60
    off = C.fresh_state().get("telegram_offset", 0)
    print(f"listening for {minutes} min from offset {off}", flush=True)
    while time.time() < end:
        try:
            ups = telegram.updates(off, wait=50)
        except Exception as e:
            print("getUpdates failed:", e, flush=True); time.sleep(10); continue
        if not ups:
            continue
        print(time.strftime("%H:%M:%S"), f"{len(ups)} updates:", [[k for k in u if k != "update_id"] for u in ups], flush=True)
        st = C.fresh_state()
        for u in ups:
            handle(u, st, me)
            off = st["telegram_offset"]
        C.save_state(st); C.commit_state()

if __name__ == "__main__":
    if "--listen" in sys.argv:
        listen(float(sys.argv[sys.argv.index("--listen") + 1]))
    else:
        run()
