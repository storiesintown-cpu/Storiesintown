"""Read the Telegram buttons and act: ✅ publish, 🔁 re-render, ❌ discard.

Runs every 30 minutes (GitHub Actions). Text commands in the chat:
/stato  – queue and pending videos      /nuovo – make the next video now (ignores the daily limit)
"""
import os, traceback
from . import common as C, planner, telegram, produce

def description(meta, part):
    tags = " ".join(meta.get("hashtags", ["#inthistown", "#shorts"]))
    extra = ""
    if part["parts"] > 1:
        nxt = part["part"] + 1
        extra = f"\n\nPart {part['part']} of {part['parts']}." + (
            f" 💬 Comment \"PART {nxt}\" and follow so you don't miss it!" if part["part"] < part["parts"] else "")
    return f"{meta['description']}{extra}\n\n{tags}"

def publish(item, st):
    cfg = C.config(); plats = cfg.get("platforms", {})
    sts = C.stories(); meta = sts[item["story"]]; part = meta["parts"][item["part"] - 1]
    path = C.fetch_video(item["vid"])
    desc = description(meta, part); title = item["title"]
    res, notes = {}, []
    if plats.get("youtube"):
        try:
            from .publish_youtube import upload
            tags = [t.lstrip("#") for t in meta.get("hashtags", [])] + cfg.get("youtube", {}).get("extra_tags", [])
            r = upload(path, f"{title} #shorts", desc, tags, cfg); res["youtube"] = r
            notes.append(f"▶️ YouTube: {r['url']}" + (" (PRIVATO: progetto Google da verificare)" if r.get("privacy") == "private" and cfg['youtube'].get('privacy') != "private" else ""))
        except Exception as e:
            notes.append(f"⚠️ YouTube non riuscito: {e}"); traceback.print_exc()
    if plats.get("instagram"):
        try:
            from .publish_instagram import upload
            r = upload(path, f"{title}\n\n{desc}", cfg); res["instagram"] = r
            notes.append(f"📸 Instagram: {r['url']}")
        except Exception as e:
            notes.append(f"⚠️ Instagram non riuscito: {e}"); traceback.print_exc()
    if plats.get("tiktok"):
        try:
            from .publish_tiktok import upload
            r = upload(path, f"{title} {' '.join(meta.get('hashtags', []))}", cfg); res["tiktok"] = r
            notes.append(f"🎵 TikTok: inviato ({r['privacy']})")
        except Exception as e:
            notes.append(f"⚠️ TikTok non riuscito: {e}"); traceback.print_exc()
    else:
        notes.append("🎵 TikTok: salva il video qui sopra e caricalo a mano (titolo e descrizione qui sotto).")
    ss = planner.story_status(st, item["story"])
    if res or not any(plats.values()):
        ss["published"].append(item["part"])
        st.setdefault("log", []).append({"t": C.now(), "event": "published", "vid": item["vid"], "res": res})
    return res, notes, f"{title} #shorts\n\n{desc}"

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
        telegram.send("\n".join(notes) + "\n\n— Testo per TikTok/Instagram —\n" + text)
        C.drop_video(vid)
    elif action == "redo":
        telegram.answer(cb["id"], "Rifaccio con un'altra variante…")
        sts = C.stories(); story = sts[item["story"]]; p = item["part"]
        job = {"story": item["story"], "part": p, "data": story["parts"][p - 1],
               "prev": story["parts"][: p - 1], "meta": story}
        seed = item.get("seed", 0) + 1
        v, path, _ = produce.render_job(job, seed=seed)
        C.store_video(path)
        telegram.edit_caption(item["message_id"], f"🔁 Sostituito da una nuova variante\n{item['title']}")
        msg = telegram.send_video(path, produce.caption(job, seed), v)
        item.update({"seed": seed, "message_id": msg["message_id"], "created": C.now()})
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
        C.save_state(st); produce.run(force=True); st.clear(); st.update(C.state())

def run():
    st = C.state(); me = str(os.environ["TELEGRAM_CHAT_ID"])
    ups = telegram.updates(st.get("telegram_offset", 0))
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

if __name__ == "__main__":
    run()
