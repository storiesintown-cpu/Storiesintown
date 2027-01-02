"""Read the Telegram buttons and act: ✅ publish, 🔁 re-render, ❌ discard.

`python -m pipeline.poll --listen 340` keeps listening (Telegram long polling) for that many minutes and answers each
press within seconds; the approvals workflow runs it back to back. Text commands in the chat:
/stato  – queue and pending videos      /nuovo – make the next video now (ignores the daily limit)
"""
import os, sys, time, traceback
import datetime as dt
from . import common as C, planner, telegram, produce, captions

def publish(item, st):
    cfg = C.config(); plats = cfg.get("platforms", {})
    sts = C.stories(); meta = sts[item["story"]]; pn = item["part"]
    path = C.fetch_video(item["vid"])   # the stored video (voice + effects only when music is "external")
    yt, ig, tt = (captions.build(meta, pn, p) for p in ("youtube", "instagram", "tiktok"))
    ext = cfg.get("kit", {}).get("music") == "external" and item.get("clean")  # older videos already have their music
    yt_path, sound = path, None
    if ext:
        from . import sounds
        try:
            yt_path, fam, sound = sounds.youtube_version(path, meta, pn, impacts=item.get("impacts"))
        except Exception as e:
            print("youtube mix failed:", e); traceback.print_exc()
    ig_manual = None; tt_comment = None
    res, notes = {}, []
    cover_s, cover_jpg = item.get("thumb_t"), None
    try:
        from . import thumbs
        if cover_s is None: cover_s = thumbs.pick(yt_path)
        cover_jpg = thumbs.frame(yt_path, cover_s, yt_path.replace(".mp4", "_cover.jpg"))
    except Exception as e:
        print("cover failed:", e); cover_s = None
    if plats.get("youtube"):
        try:
            from .publish_youtube import upload
            r = upload(yt_path, yt["title"], yt["description"], yt["tags"], cfg); res["youtube"] = r
            if cover_jpg: yt_cover_later(r["id"], cover_jpg)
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
            audio = sounds.ig_config(path, sound) if ext else None
            if audio:
                try:
                    r = upload(path, ig["caption"], cfg, audio=audio, cover_s=cover_s); r["sound"] = {"title": sound.get("title"), **audio}
                except Exception as ae:  # the library sound can't be attached: publish with the music mixed in
                    print("instagram sound failed:", ae)
                    notes.append(f"🎵 Instagram: suono «{sound.get('title')}» non accettato ({str(ae)[:120]}), pubblicato con la musica nel video.")
                    try: C.store_video(yt_path)
                    except Exception: pass
                    r = upload(yt_path, ig["caption"], cfg, hosted=True, cover_s=cover_s)
            else:
                hosted = True
                if yt_path != path:   # the music-mixed copy must be public too, so Meta can fetch it if the direct upload fails
                    try: C.store_video(yt_path)
                    except Exception as he: hosted = False; print("mixed copy not hosted:", he)
                r = upload(yt_path, ig["caption"], cfg, hosted=hosted, cover_s=cover_s)
            res["instagram"] = r
            if r.get("retried"): print("instagram needed:", r["retried"])
            try:
                from .publish_instagram import comment as ig_comment
                ig_comment(r["id"], ig["comment"], cfg); r["comment"] = True
            except Exception as ce:
                print("instagram comment:", ce)
                from .publish_instagram import has_comment
                time.sleep(15)
                if has_comment(r["id"], ig["comment"], cfg): r["comment"] = True   # it went through despite the error
                else:
                    r["comment_error"] = str(ce)[:300]
                    ig_comment_later(r["id"], ig["comment"], cfg)
                    notes.append("💬 Instagram: commento con gli hashtag in attesa, riprovo da solo tra 4 e 12 minuti.")
            notes.append(f"📸 Instagram: {r['url']}" + (f" (suono: {r['sound']['title']}, volume {r['sound']['audio_volume']}%)" if r.get("sound") else ""))
        except Exception as e:
            notes.append(f"⚠️ Instagram non riuscito: {e}"); traceback.print_exc()
            res["instagram_error"] = str(e)[:900]
            ig_manual = ig["caption"]
    for name, mod, icon in (("facebook", "publish_facebook", "📘 Facebook"), ("threads", "publish_threads", "🧵 Threads")):
        if not plats.get(name): continue
        try:
            import importlib
            m = importlib.import_module("." + mod, __package__)
            if name == "threads":
                try: C.store_video(yt_path)   # Threads fetches the video from a public URL
                except Exception as he: print("threads copy not hosted:", he)
            r = m.upload(yt_path, ig["caption"], cfg); res[name] = r
            notes.append(f"{icon}: {r.get('url') or 'pubblicato'}")
        except Exception as e:
            notes.append(f"⚠️ {icon} non riuscito: {str(e)[:300]}"); traceback.print_exc()
            res[name + "_error"] = str(e)[:900]
    if C.saga_mode(cfg):
        pass   # TikTok is published by hand: the reminder with the video came a few minutes before
    elif plats.get("tiktok"):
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
    if any(k in res for k in ("youtube", "instagram", "tiktok", "facebook", "threads")) or not any(plats.values()):
        ss["published"].append(item["part"])
        st.setdefault("log", []).append({"t": C.now(), "event": "published", "vid": item["vid"], "res": res})
    if ig_manual:
        notes.append("📸 Testo per caricare a mano su Instagram:\n\n" + ig_manual)
    if tt_comment:
        notes.append("💬 TikTok: appena è pubblico, commenta con:\n" + tt_comment)
    return res, notes, tt["caption"]

def yt_cover_later(video_id, jpg):
    """YouTube takes a Short's cover only after processing (a few minutes): set it in the background."""
    import threading
    def go():
        from .publish_youtube import set_thumbnail
        try: set_thumbnail(video_id, jpg); print("youtube cover set", flush=True)
        except Exception as e:
            print("youtube cover:", e, flush=True)
            hint = " Il canale deve essere verificato col telefono (youtube.com/verify) per usare le miniature." if "403" in str(e) else ""
            telegram.send(f"🖼 YouTube: miniatura automatica non impostata ({str(e)[:120]}).{hint}")
    threading.Thread(target=go, daemon=True).start()

def ig_comment_later(media_id, text, cfg):
    """Instagram often rejects a hashtag-only comment posted seconds after the Reel (spam filter, subcode 1772107):
    retry later, in the background, with a short line before the hashtags."""
    import threading
    def go():
        from .publish_instagram import comment as ig_comment, has_comment
        ok = "💬 Instagram: commento con gli hashtag pubblicato."
        for wait, t in ((240, text), (480, "Which part surprised you most? 👇\n\n" + text)):
            time.sleep(wait)
            if has_comment(media_id, text, cfg): telegram.send(ok); return   # an earlier try did go through
            try: ig_comment(media_id, t, cfg); telegram.send(ok); return
            except Exception as e: print("instagram comment retry:", e, flush=True)
        time.sleep(20)
        if has_comment(media_id, text, cfg): telegram.send(ok); return
        telegram.send("💬 Instagram: il commento non passa il filtro. Commenta a mano:\n" + text)
    threading.Thread(target=go, daemon=True).start()

def handle_callback(cb, st):
    data = cb.get("data", ""); action, _, vid = data.partition(":")
    if action == "all":
        book_all(cb, st, vid); return
    item = next((p for p in st.get("pending", []) if p["vid"] == vid), None)
    if not item:
        telegram.answer(cb["id"], "Già gestito."); return
    if action == "ok" and C.saga_mode():
        from . import schedule
        was = item.get("publish_at"); t = schedule.book(item, st)
        if not t:
            telegram.answer(cb["id"], "Nessun orario libero nei prossimi giorni."); return
        moved = [p for p in schedule.reorder(st) if p is not item]   # a series stays in order even if approved out of order
        t = dt.datetime.fromisoformat(item["publish_at"]).astimezone(C.local_now().tzinfo)
        for p in moved:
            telegram.edit_caption(p["message_id"], f"✅ APPROVATO: esce {when(dt.datetime.fromisoformat(p['publish_at']).astimezone(C.local_now().tzinfo))}\n{p['title']}")
        if moved:
            telegram.send("🔀 Ho riordinato gli orari per tenere le serie in ordine:\n" + "\n".join(f"• {when(dt.datetime.fromisoformat(p['publish_at']).astimezone(C.local_now().tzinfo))} → {p['title']}" for p in sorted(moved, key=lambda p: p['publish_at'])))
        telegram.answer(cb["id"], ("Già prenotato per " if was else "Prenotato per ") + t.strftime("%H:%M"))
        telegram.edit_caption(item["message_id"], f"✅ APPROVATO: esce {when(t)}\n{item['title']}")
        return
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

def when(t):
    """'oggi alle 14:00' / 'domani alle 11:00' / 'il 27/12 alle 20:30' (t local)."""
    today = C.local_now().date()
    d = (t.date() - today).days
    return ("oggi" if d == 0 else "domani" if d == 1 else t.strftime("il %d/%m")) + " alle " + t.strftime("%H:%M")

def book_all(cb, st, day):
    """📤 Pubblica tutto: every waiting video of that morning (then any other waiting one) gets the next free time."""
    from . import schedule
    items = [p for p in st.get("pending", []) if not p.get("publish_at") and p.get("batch") == day]
    items += [p for p in st.get("pending", []) if not p.get("publish_at") and p.get("batch") and p not in items]
    if not items:
        if cb: telegram.answer(cb["id"], "Niente da prenotare: sono già tutti prenotati.")
        return
    if cb: telegram.answer(cb["id"], "Prenoto…")
    lines = []
    for p in sorted(items, key=lambda p: (p["story"], p["part"])):   # story order, a series in its order
        t = schedule.book(p, st)
        if not t: lines.append(f"• {p['title']}: nessun orario libero"); continue
        telegram.edit_caption(p["message_id"], f"✅ APPROVATO: esce {when(t)}\n{p['title']}")
        lines.append(f"• {when(t)} → {p['title']}")
    for p in schedule.reorder(st):   # keep every series in its order
        t2 = dt.datetime.fromisoformat(p["publish_at"]).astimezone(C.local_now().tzinfo)
        telegram.edit_caption(p["message_id"], f"✅ APPROVATO: esce {when(t2)}\n{p['title']}"); lines.append(f"• (spostato) {when(t2)} → {p['title']}")
    m = C.schedule_cfg().get("tiktok_reminder_min", 5)
    telegram.send(("🤖 Approvati in automatico" if not cb else "📤 Prenotati") + ":\n" + "\n".join(lines) + f"\n\nYouTube, Instagram, Facebook e Threads partono da soli. Per TikTok ti scrivo {m} minuti prima di ogni orario, con il video pronto.")

def tiktok_reminder(item, st):
    """A few minutes before the publishing time: the finished video (with its music) and the TikTok text, to post by hand."""
    import datetime as dt
    meta = C.stories()[item["story"]]; pn = item["part"]
    path = C.fetch_video(item["vid"]); out = path
    if C.config().get("kit", {}).get("music") == "external" and item.get("clean"):
        from . import sounds
        try: out = sounds.youtube_version(path, meta, pn, impacts=item.get("impacts"))[0]
        except Exception as e: print("tiktok mix failed:", e)
    t = dt.datetime.fromisoformat(item["publish_at"]).astimezone(C.local_now().tzinfo)
    tt = captions.build(meta, pn, "tiktok")
    telegram.send_clip(out, f"⏰ TikTok alle {t.strftime('%H:%M')}: salva questo video e pubblicalo su TikTok così com'è (la musica c'è già, niente suoni di TikTok). Il testo è nel messaggio qui sotto.")
    telegram.send(tt["caption"])
    if tt.get("comment"): telegram.send("💬 Dopo la pubblicazione commenta con:\n" + tt["comment"])

def check_due():
    """Saga mode: TikTok reminders and publications whose time has come (called by the listener every minute or so)."""
    from . import schedule
    st = C.fresh_state()
    # auto-approval (config schedule.auto_book: a list of dates, or true for every day): once the morning videos are
    # all there (after auto_book_after, default 07:00), they are booked like "Pubblica tutto"
    sc = C.schedule_cfg(); ab = sc.get("auto_book"); now = C.local_now(); day = now.strftime("%Y-%m-%d")
    if (ab is True or (isinstance(ab, list) and day in ab)) and now.strftime("%H:%M") >= sc.get("auto_book_after", "07:00") \
            and any(p.get("batch") == day and not p.get("publish_at") for p in st.get("pending", [])):
        book_all(None, st, day); C.save_state(st); C.commit_state(); st = C.fresh_state()
    moved = schedule.reorder(st)   # a part approved out of order: put the series back in order
    if moved:
        for p in moved:
            telegram.edit_caption(p["message_id"], f"✅ APPROVATO: esce {when(dt.datetime.fromisoformat(p['publish_at']).astimezone(C.local_now().tzinfo))}\n{p['title']}")
        telegram.send("🔀 Ho riordinato gli orari per tenere le serie in ordine:\n" + "\n".join(f"• {when(dt.datetime.fromisoformat(p['publish_at']).astimezone(C.local_now().tzinfo))} → {p['title']}" for p in sorted(moved, key=lambda p: p['publish_at'])))
        C.save_state(st); C.commit_state(); st = C.fresh_state()
    rem, pub = schedule.due(st)
    if not rem and not pub: return
    for it in rem:
        try: tiktok_reminder(it, st)
        except Exception as e: traceback.print_exc(); telegram.send(f"⚠️ Promemoria TikTok per {it['title']} non riuscito: {e}")
        it["reminded"] = True
    C.save_state(st); C.commit_state()
    for it in pub:
        st = C.fresh_state(); item = next((p for p in st.get("pending", []) if p["vid"] == it["vid"]), None)
        if not item: continue
        try:
            res, notes, text = publish(item, st)
            st["pending"].remove(item)
            telegram.edit_caption(item["message_id"], f"✅ PUBBLICATO\n{item['title']}")
            telegram.send(f"🚀 Uscito: {item['title']}\n" + "\n".join(notes))
            C.drop_video(item["vid"])
        except Exception as e:
            traceback.print_exc(); item["tries"] = item.get("tries", 0) + 1
            if item["tries"] < 3:
                telegram.send(f"⚠️ Pubblicazione di {item['title']} non riuscita: {e}. Riprovo tra 10 minuti.")
                item["publish_at"] = dt_now_plus(10)
            else:
                telegram.send(f"⚠️ Pubblicazione di {item['title']} non riuscita 3 volte: {e}. Resta in attesa: premi ✅ per riprenotarla.")
                item.pop("publish_at", None)
        C.save_state(st); C.commit_state()

def dt_now_plus(minutes):
    import datetime as dt
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=minutes)).isoformat()

HELP_SOUNDS = ("🎵 Suoni:\n/suoni parola → cerca su Instagram (senza parola: di tendenza)\n"
               "/usa ansia|normale|tranquillo N → collega il risultato N alla famiglia\n"
               "/usa ansia|normale|tranquillo <link del suono Instagram> → collega quel suono\n"
               "manda un MP3 con didascalia ansia|normale|tranquillo → versione YouTube dell'ultimo suono di quella famiglia\n"
               "/suoni_lista → cosa è impostato · /togli famiglia N · /ritocca famiglia N +3 (dB)\n"
               "/livello 14 → quanti dB la musica sta sotto la voce (più alto = musica più bassa)\n"
               "/calibra → 3 prove (musica bassa, media, alta) sull'ultimo video in attesa")

def sound_command(msg, text):
    """Telegram commands and MP3 uploads for the viral sounds. True if the message was about sounds."""
    from . import sounds
    raw = (msg.get("text") or msg.get("caption") or "").strip()
    media = msg.get("audio") or (msg.get("document") if str((msg.get("document") or {}).get("mime_type", "")).startswith("audio") else None) or msg.get("voice")
    if media:
        tmp = os.path.join(C.OUT, "tg_audio"); os.makedirs(C.OUT, exist_ok=True)
        telegram.download(media["file_id"], tmp)
        fam, e = sounds.add_mp3(raw, tmp, media.get("file_name", ""))
        lp = e.get("loop") or {}
        telegram.send(f"✅ MP3 salvato per {sounds.NAME[fam]}: «{e.get('title')}». Loop: dal secondo {lp.get('start', 0):.1f} per {lp.get('length', 0):.1f} s, ripetuto per tutto il video"
                      f" (per sceglierlo a mano rimanda l'MP3 con didascalia «{sounds.NAME[fam]} 0-12»).\n\n" + sounds.listing())
        try:
            prev = os.path.join(C.OUT, "loop_preview.mp3")
            import subprocess
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "2", "-i", os.path.join(C.ROOT, e["mp3"]), "-c:a", "libmp3lame", "-b:a", "192k", prev], check=True)
            telegram._call("sendAudio", files={"audio": open(prev, "rb")}, chat_id=telegram.chat_id(),
                           caption=f"🔁 Il loop di «{e.get('title')}», ripetuto 3 volte")
        except Exception as ex: print("loop preview not sent:", ex)
        return True
    if text.startswith("/suoni_lista"):
        telegram.send(sounds.listing()); return True
    if text.startswith("/suoni"):
        q = raw.split(None, 1)[1] if len(raw.split(None, 1)) > 1 else ""
        res = sounds.search(q)
        if not res:
            telegram.send("Nessun suono trovato (Instagram mostra solo quelli autorizzati per le app). Prova un'altra parola."); return True
        lines = [f"{i}. {'🎤' if r['type'] == 'original_sound' else '🎵'} {r['title']}{(' – ' + r['artist']) if r['artist'] else ''} ({r['seconds']}s)"
                 + (f"\n   {r['link'] or r['preview']}" if (r['link'] or r['preview']) else "") for i, r in enumerate(res, 1)]
        telegram.send(("🔎 " + (q or "di tendenza") + "\n\n" + "\n".join(lines) + "\n\nScegli con /usa ansia|normale|tranquillo N")[:4000]); return True
    if text.startswith("/usa"):
        parts = raw.split()
        if len(parts) < 3:
            telegram.send("Scrivi così: /usa ansia 3 (dopo /suoni) oppure /usa ansia <link del suono Instagram>"); return True
        if "instagram.com" in parts[2] or (parts[2].isdigit() and len(parts[2]) > 5):
            fam, a = sounds.use_link(parts[1], parts[2])
        else:
            fam, a = sounds.use(parts[1], int(parts[2]))
        telegram.send(f"✅ «{a['title']}» collegato a {sounds.NAME[fam]} per Instagram" + (f" (volume misurato: {a['ig_lufs']:.0f} LUFS)" if a.get('ig_lufs') is not None else "")
                      + f".\nOra mandami l'MP3 dello stesso brano con didascalia «{sounds.NAME[fam]}» per YouTube."); return True
    if text.startswith("/togli"):
        p = raw.split(); fam, e = sounds.remove(p[1], int(p[2])); telegram.send(f"🗑 Tolto «{e.get('title')}» da {sounds.NAME[fam]}"); return True
    if text.startswith("/ritocca"):
        p = raw.split(); fam, e = sounds.trim(p[1], int(p[2]), float(p[3].replace(',', '.')))
        telegram.send(f"🎚 «{e.get('title')}»: {e['trim_db']:+g} dB rispetto al livello normale"); return True
    if text.startswith("/livello"):
        p = raw.split()
        d = sounds.load(); d["ratio_db"] = float(p[1].replace(',', '.')); d["calibrated"] = True; sounds.save(d)
        telegram.send(f"🎚 Musica {d['ratio_db']:g} dB sotto la voce su tutti i video nuovi."); return True
    if text.startswith("/calibra"):
        calibrate(); return True
    if text.startswith("/aiuto") or text.startswith("/help"):
        telegram.send(HELP_SOUNDS); return True
    return False

def calibrate():
    """Three 25-second samples of the newest waiting video with the music at three levels."""
    from . import sounds
    st = C.state(); pend = st.get("pending", [])
    if not pend:
        telegram.send("Serve un video in attesa per la prova: arriverà col prossimo."); return
    it = pend[-1]; meta = C.stories()[it["story"]]
    path = C.fetch_video(it["vid"]); cut = path.replace(".mp4", "_cal.mp4")
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "3", "-t", "25", "-i", path, "-c", "copy", cut], check=True)
    for db, lab in ((20, "BASSA"), (14, "MEDIA"), (9, "ALTA")):
        fam, e = sounds.pick(meta, it["part"])
        music = os.path.join(C.ROOT, e["mp3"]) if e and e.get("mp3") else sounds._theme_wav(fam, 30, meta.get("id", ""))
        out = sounds.mix(cut, cut.replace(".mp4", f"_{db}.mp4"), music, ratio_db=db, trim_db=(e or {}).get("trim_db", 0))
        telegram.send_clip(out, f"Musica {lab}: {db} dB sotto la voce → scegli con /livello {db}")

def handle_text(msg, st):
    text = (msg.get("text") or msg.get("caption") or "").strip().lower()
    if sound_command(msg, text):
        return
    if text.startswith("/stato"):
        import datetime as _dt
        pend = "\n".join(f"• {p['vid']} – {p['title']}" + (f" (esce {when(_dt.datetime.fromisoformat(p['publish_at']).astimezone(C.local_now().tzinfo))})" if p.get("publish_at") else "")
                         for p in st.get("pending", [])) or "nessuno"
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

def check_slots():
    """Starts the render for the next fixed Telegram time ("slots") early enough: GitHub's own timer can run
    hours late, the listener is always on. One start per slot (data/state.json "slot_runs")."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    cfg = C.config(); slots = cfg.get("slots", [])
    tz = ZoneInfo(cfg.get("slots_tz", "Europe/Rome")); now = dt.datetime.now(tz)
    if C.rest_day(cfg): return
    if C.saga_mode(cfg):
        h, m = map(int, C.schedule_cfg(cfg).get("render_at", "05:30").split(":"))
        t = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if not (t <= now < t + dt.timedelta(hours=3)): return
        key = "batch " + now.strftime("%Y-%m-%d")
        st = C.fresh_state()
        if key in st.get("slot_runs", {}): return
        st.setdefault("slot_runs", {})[key] = C.now()
        st["slot_runs"] = dict(sorted(st["slot_runs"].items())[-12:])
        C.save_state(st); C.commit_state()
        ok = C.dispatch("morning.yml")
        print(f"{key}: started" if ok else f"{key}: dispatch failed", flush=True)
        return
    if not slots: return
    lead = dt.timedelta(minutes=cfg.get("render_lead_min", 140))
    for hm in slots:
        h, m = map(int, hm.split(":"))
        t = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if not (t - lead <= now < t - dt.timedelta(minutes=20)): continue
        key = t.strftime("%Y-%m-%d %H:%M")
        st = C.fresh_state()
        if key in st.get("slot_runs", {}): return
        st.setdefault("slot_runs", {})[key] = C.now()
        st["slot_runs"] = dict(sorted(st["slot_runs"].items())[-12:])
        C.save_state(st); C.commit_state()
        ok = C.dispatch("produce.yml", scheduled="true")
        print(f"slot {key}: render started" if ok else f"slot {key}: dispatch failed", flush=True)
        return

def listen(minutes):
    """Answers every press within a few seconds for `minutes`, saving the state after each one."""
    me = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
    end = time.time() + minutes * 60
    off = C.fresh_state().get("telegram_offset", 0)
    print(f"listening for {minutes} min from offset {off}", flush=True)
    while time.time() < end:
        try: check_slots()
        except Exception as e: print("slot check failed:", e, flush=True)
        try:
            if C.saga_mode(): check_due()
        except Exception as e: print("due check failed:", e, flush=True); traceback.print_exc()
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
