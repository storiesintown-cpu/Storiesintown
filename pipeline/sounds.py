"""Viral sounds instead of the engine's own music.

The rendered video carries only the voice and the sound effects ("clean" video). At publish time:
  - Instagram gets the clean video plus a sound from Instagram's own library (Audio API, audio_configuration),
    at a volume worked out so that every sound sits the same distance under the voice;
  - YouTube gets the clean video mixed with the MP3 the user sent for that sound, ducked under the voice;
  - TikTok gets the clean video: the user adds the sound in the app.
A family (tense / calm / fun) without a sound yet falls back to the engine's own track for that family.

data/sounds.json:
  {"ratio_db": 14, "families": {"tense": [{"ig_audio_id", "title", "artist", "ig_lufs", "mp3", "mp3_lufs", "trim_db"}]},
   "last_search": [...]}
Telegram: /suoni [words], /usa <famiglia> <n>, an MP3 with caption <famiglia>, /livello <dB>, /calibra, /suoni_lista.
"""
import hashlib, json, os, re, subprocess, sys, tempfile, wave
import requests
from . import common as C

PATH = os.path.join(C.DATA, "sounds.json")
DIR = os.path.join(C.DATA, "sounds")
IT = {"ansia": "tense", "ansiosa": "tense", "tesa": "tense", "paura": "tense",
      "tranquillo": "calm", "tranquilla": "calm", "serena": "calm", "calma": "calm",
      "normale": "fun", "normalità": "fun", "normalita": "fun", "comica": "fun", "divertente": "fun",
      "tense": "tense", "calm": "calm", "fun": "fun"}
NAME = {"tense": "ansia", "calm": "tranquillo", "fun": "normale"}
DEFAULT_RATIO = 14  # dB the music sits under the voice (bigger = quieter music)


def load():
    d = C.load(PATH, {}) or {}
    d.setdefault("ratio_db", DEFAULT_RATIO); d.setdefault("families", {}); d.setdefault("last_search", [])
    return d


def save(d):
    C.save(PATH, d)


# ------------------------------------------------------------------ loudness
def lufs(src):
    """Integrated loudness (LUFS) of a file or URL; None if it can't be measured."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-vn", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, timeout=300)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try: return float(r.stdout.strip())
    except ValueError: return 60.0


# ------------------------------------------------------------------ choice
def family_of(meta, part_no):
    """The story's music family (tense / calm / fun)."""
    try:
        st = meta["parts"][part_no - 1].get("story", {})
        m = st.get("music", "")
    except Exception:
        st, m = {}, ""
    if m in ("tense", "calm", "fun"): return m
    for f in ("tense", "calm", "fun"):
        if str(m).startswith(f): return f
    try:  # same rule the engine uses
        sys.path.insert(0, os.path.join(C.ROOT, "kit", "in-this-town", "assets", "starter", "tools"))
        import themes
        return themes.pick(st, meta.get("id", "")).split("_")[0]
    except Exception:
        return "fun"


def pick(meta, part_no):
    """(family, sound entry or None). Same sound for every part of a series; sounds of a family take turns."""
    fam = family_of(meta, part_no)
    def usable(f):
        return [e for e in load()["families"].get(f, []) if e.get("mp3") and os.path.exists(os.path.join(C.ROOT, e["mp3"]))]
    try: m = str(meta["parts"][part_no - 1].get("story", {}).get("music", ""))
    except Exception: m = ""
    known = any(m.startswith(f) for f in ("tense", "calm", "fun")) or m.split()[0:1] and m.split()[0].lower() in IT
    lst = usable(fam) if known else []
    if not lst:   # unknown family or no working sound: the "normale" main sound (track 4)
        fb = usable("fun"); main = [e for e in fb if e.get("main")] or fb
        if main: return "fun", main[0]
        return fam, None
    h = int(hashlib.md5(meta.get("id", "").encode()).hexdigest(), 16)
    mains = [e for e in lst if e.get("main")]; spares = [e for e in lst if not e.get("main")]
    if mains and spares:  # the main sound about half of the time, the spares take turns in the rest
        return fam, (mains[h % len(mains)] if h % 100 < 50 else spares[(h // 100) % len(spares)])
    return fam, lst[h % len(lst)]


# ------------------------------------------------------------------ YouTube mix
def _theme_wav(fam, seconds, sid):
    """The engine's own track for the family, as a wav (fallback when no sound is set)."""
    tools = os.path.join(C.ROOT, "kit", "in-this-town", "assets", "starter", "tools")
    sys.path.insert(0, tools)
    import numpy as np, themes, snd as S
    name = themes.pick({"music": fam}, sid)
    b = np.zeros((int((seconds + 1) * S.SR), 2), np.float32); themes.TRACKS[name](b, 0.0, seconds)
    b /= max(float(np.abs(b).max()), 1e-6); b *= 0.8
    out = os.path.join(tempfile.gettempdir(), f"theme_{name}.wav")
    w = wave.open(out, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(S.SR)
    w.writeframes((b * 32767).astype(np.int16).tobytes()); w.close()
    return out


def mix(video, out, music, ratio_db=None, trim_db=0.0, impacts=None):
    """Video + music under the voice: music levelled to (voice - ratio) LUFS, ducked while someone speaks,
    looped/cut to the video's length with a short fade-out."""
    ratio_db = load()["ratio_db"] if ratio_db is None else ratio_db
    v, m = lufs(video) or -16.0, lufs(music) or -14.0
    gain = (v - ratio_db) - m + float(trim_db or 0)
    dur = duration(video)
    duck = ""
    try:   # impact frames: the music drops out after each hit and comes back (same curve as the kit's effects)
        if impacts is None: impacts = json.load(open(video + ".impacts.json"))
        for t in impacts:
            duck += f",volume='if(between(t,{t + 0.06:.3f},{t + 0.45:.3f}),0.05,if(between(t,{t + 0.45:.3f},{t + 0.95:.3f}),0.05+0.95*(t-{t + 0.45:.3f})/0.5,1))':eval=frame"
    except Exception: pass
    fc = (f"[1:a]aloop=loop=-1:size=2e9,atrim=0:{dur:.2f},volume={gain:.2f}dB{duck},afade=t=out:st={max(0, dur - 1.2):.2f}:d=1.2,"
          f"aformat=channel_layouts=stereo[m];"
          f"[0:a]aformat=channel_layouts=stereo,asplit=2[v1][v2];"
          f"[m][v1]sidechaincompress=threshold=0.04:ratio=4:attack=15:release=350:makeup=1[md];"
          f"[v2][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-stream_loop", "-1", "-i", music, "-filter_complex", fc,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest", out], check=True, timeout=600)
    return out


def youtube_version(video, meta, part_no, out=None, impacts=None):
    """The video with its family's music for YouTube (and for the Telegram preview)."""
    fam, e = pick(meta, part_no)
    out = out or video.replace(".mp4", "_yt.mp4")
    if e and e.get("mp3") and os.path.exists(os.path.join(C.ROOT, e["mp3"])):
        return mix(video, out, os.path.join(C.ROOT, e["mp3"]), trim_db=e.get("trim_db", 0), impacts=impacts), fam, e
    return mix(video, out, _theme_wav(fam, duration(video), meta.get("id", "")), impacts=impacts), fam, None


# ------------------------------------------------------------------ Instagram
def ig_config(video, entry):
    """audio_configuration for the Reel, or None. Volume worked out like the YouTube mix (linear %)."""
    if not entry or not entry.get("ig_audio_id") or entry.get("ig_ok") is False: return None
    ratio = load()["ratio_db"]
    v = lufs(video) or -16.0
    il = entry.get("ig_lufs")
    if il is None:
        pct = 25
    else:
        pct = 100 * 10 ** (((v - ratio) - il + float(entry.get("trim_db", 0) or 0)) / 20)
    return {"audio_id": str(entry["ig_audio_id"]), "audio_volume": int(max(3, min(100, round(pct)))), "video_volume": 100}


def _graph(path, **p):
    tok = os.environ["IG_ACCESS_TOKEN"].strip(); p["access_token"] = tok
    r = requests.get(f"https://graph.facebook.com/{C.config().get('instagram', {}).get('graph_version', 'v25.0')}/{path}",
                     params=p, timeout=60)
    j = r.json()
    if "error" in j: raise RuntimeError(j["error"].get("message", str(j))[:300])
    return j


def search(query=""):
    """Instagram sounds the app may use: music + original sounds (trending when query is empty)."""
    uid = os.environ["IG_USER_ID"].strip(); found = []
    for t in ("original_sound", "music"):
        p = {"audio_type": t, "user_id": uid}
        if query: p["search_query"] = query
        try:
            j = _graph("ig_audio", **p)
        except Exception as e:
            print("audio search", t, e); continue
        for a in (j.get("audio") or j.get("data") or [])[:6]:
            found.append({"ig_audio_id": str(a.get("audio_id") or a.get("id")), "title": a.get("title", "?"),
                          "artist": a.get("display_artist") or a.get("ig_username") or "", "type": t,
                          "seconds": round((a.get("duration_in_ms") or 0) / 1000),
                          "preview": a.get("download_url") or "", "link": a.get("on_platform_audio_preview_link") or ""})
    d = load(); d["last_search"] = found; save(d)
    return found


def audio_id_from(text):
    """The sound's id from an Instagram audio link (instagram.com/reels/audio/<id>/) or a bare number."""
    m = re.search(r"/audio/(\d+)", text) or re.fullmatch(r"\s*(\d{6,})\s*", text)
    return m.group(1) if m else None


def use_link(fam_word, text):
    """Adds the sound of an Instagram audio link to a family (checks it with the Audio API and measures it)."""
    fam = IT.get(fam_word.lower())
    if not fam: raise ValueError("famiglia: ansia, serena o comica")
    aid = audio_id_from(text)
    if not aid: raise ValueError("non trovo l'id del suono nel link (deve contenere /reels/audio/numero)")
    uid = os.environ["IG_USER_ID"].strip()
    try:
        a = _graph(aid, user_id=uid)
    except Exception as e:
        raise RuntimeError(f"Instagram non dà questo suono alle app ({str(e)[:120]}). Prova a cercarlo con /suoni + titolo")
    e = {"ig_audio_id": str(a.get("audio_id") or a.get("id") or aid), "title": a.get("title", "?"),
         "artist": a.get("display_artist") or a.get("ig_username") or "", "type": a.get("audio_type", ""),
         "seconds": round((a.get("duration_in_ms") or 0) / 1000), "link": text.strip()}
    e["ig_lufs"] = lufs(a["download_url"]) if a.get("download_url") else None
    d = load(); d["families"].setdefault(fam, []).append(e); save(d)
    return fam, e


def use(fam_word, n):
    """Adds result n of the last search to a family; measures its loudness from Instagram's preview."""
    fam = IT.get(fam_word.lower())
    if not fam: raise ValueError("famiglia: ansia, serena o comica")
    d = load(); res = d.get("last_search", [])
    if not 1 <= n <= len(res): raise ValueError(f"scegli un numero da 1 a {len(res)} (prima fai /suoni)")
    a = dict(res[n - 1]); a.pop("preview_lufs", None)
    a["ig_lufs"] = lufs(a["preview"]) if a.get("preview") else None
    d["families"].setdefault(fam, []).append({k: a.get(k) for k in ("ig_audio_id", "title", "artist", "type", "seconds", "ig_lufs", "link")})
    save(d)
    return fam, a


def _pcm(path, seconds=40, sr=22050):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-t", str(seconds), "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32), sr


def find_loop(path):
    """(start, length) in seconds of the song's first bars: tempo from the onset envelope, loop of 4 or 8 bars
    (whichever is closer to 12 s), starting at the first strong beat."""
    import numpy as np
    x, sr = _pcm(path)
    hop = 128
    n = len(x) // hop
    if n < 200: return 0.0, min(len(x) / sr, 12.0)
    frames = x[: n * hop].reshape(n, hop)
    env = np.log1p(100 * np.sqrt((frames ** 2).mean(1)))
    on = np.maximum(0, np.diff(env, prepend=env[0]))
    on -= on.mean()
    fps = sr / hop
    ac = np.correlate(on, on, "full")[len(on) - 1:]
    lo, hi = int(fps * 60 / 180), int(fps * 60 / 70)  # 70-180 BPM
    k = lo + int(np.argmax(ac[lo:hi]))
    a, b, c = ac[k - 1], ac[k], ac[k + 1]          # parabolic peak: sub-frame precision
    off = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    beat = (k + off) / fps
    # refine on the whole excerpt: the lag of 8 beats is measured directly (errors don't add up)
    k8 = int(round(8 * beat * fps)); w = max(2, int(0.03 * fps))
    if k8 + w + 1 < len(ac):
        j = k8 - w + int(np.argmax(ac[k8 - w:k8 + w + 1]))
        a, b, c = ac[j - 1], ac[j], ac[j + 1]
        off = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
        beat = (j + off) / fps / 8
    bar = 4 * beat
    bars = min((4, 8, 16), key=lambda k: abs(k * bar - 12))
    strong = np.where(on > on.max() * 0.4)[0]
    start = float(strong[0] / fps) if len(strong) else 0.0
    start = max(0.0, start - 0.02)
    return round(float(start), 3), round(float(bars * bar), 3)


def _logspec(x, n=2048, h=512):
    import numpy as np
    if len(x) < n + h: return np.zeros(1)
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::h] * np.hanning(n)
    return np.log1p(np.abs(np.fft.rfft(fr, axis=1))[:, :400])


def loop_score(x, sr, st, L, w=2.0):
    """How seamless a loop is: the sound right after its end vs right after its start (1 = identical)."""
    import numpy as np
    a = _logspec(x[int(st * sr):int((st + w) * sr)]); b = _logspec(x[int((st + L) * sr):int((st + L + w) * sr)])
    m = min(a.size, b.size)
    if m < 100: return -1.0
    return float(np.corrcoef(a.ravel()[:m], b.ravel()[:m])[0, 1])


def best_loop(path, max_end=None, search=24.0, max_len=20.0, len_penalty=0.004):
    """The most seamless loop among whole-bar lengths (6-20 s) starting on a beat in the song's first seconds.
    max_end: the loop must end before this second (e.g. an instrumental intro before the singing starts)."""
    st0, L0 = find_loop(path)
    x, sr = _pcm(path, seconds=(max_end or search) + 24)
    beat = L0 / (4 * min((4, 8, 16), key=lambda k: abs(L0 / k / 4 - 0.5)))  # find_loop's length is 4/8/16 bars
    best = (-2.0, st0, L0)
    limit = (max_end or search)
    for k in (8, 12, 16, 24, 32, 48, 64):  # beats
        L = k * beat
        if not 6.0 <= L <= max_len: continue
        j = 0
        while True:
            st = st0 + j * beat; j += 1
            if st + L > limit or st > search: break
            sc = loop_score(x, sr, st, L) - len_penalty * abs(L - 12) - 0.002 * st
            if sc > best[0]: best = (sc, st, L)
    return round(float(best[1]), 3), round(float(best[2]), 3), round(float(best[0]), 3)


def make_loop(src, dst, start, length, xf=0.4, dip=0.22, dip_gain=0.6, target_lufs=-16.0):
    """The loop segment, its tail crossfaded into its head so the repeat has no seam (stereo, 44.1 kHz)."""
    import numpy as np
    sr = 44100
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{length + xf + 0.05:.3f}", "-i", src,
                        "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()
    n, k = int(length * sr), int(xf * sr)
    k = min(k, len(x) - n) if len(x) > n else 0
    out = x[:n].copy()
    if k > 0:
        t = np.linspace(0, 1, k, dtype=np.float32)[:, None]
        out[:k] = x[:k] * np.sqrt(t) + x[n:n + k] * np.sqrt(1 - t)   # equal-power crossfade of tail into head
    d = int(dip * sr)   # a short, light volume dip at the seam (fade out / fade in) so the repeat never clicks
    if d > 0 and len(out) > 2 * d:
        c = (1 - np.cos(np.linspace(0, np.pi, d, dtype=np.float32))) / 2
        out[:d] *= (dip_gain + (1 - dip_gain) * c)[:, None]
        out[-d:] *= (dip_gain + (1 - dip_gain) * c[::-1])[:, None]
    if target_lufs is not None:   # every loop at the same loudness (the quiet ones come up)
        tmp = dst + ".tmp.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "-", tmp],
                       input=out.tobytes(), check=True)
        g = 10 ** ((target_lufs - lufs(tmp)) / 20); os.remove(tmp)
        out = out * g
        pk = np.abs(out).max()
        if pk > 0.95: out *= 0.95 / pk
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "-",
                        "-c:a", "flac", dst], input=out.tobytes(), check=True)   # flac: no encoder gap, loops seamlessly
    return dst


def add_mp3(fam_word, local_path, filename=""):
    """An MP3 from Telegram: the YouTube version of the family's last sound that has none (or a YouTube-only sound)."""
    fam = IT.get((fam_word or "").lower().split()[0] if fam_word else "")
    if not fam: raise ValueError("scrivi nella didascalia la famiglia: ansia, serena o comica")
    os.makedirs(DIR, exist_ok=True)
    d = load(); lst = d["families"].setdefault(fam, [])
    target = next((e for e in reversed(lst) if not e.get("mp3")), None)
    if target is None:
        target = {"title": os.path.splitext(filename)[0] or "mp3", "artist": "", "ig_audio_id": None}; lst.append(target)
    k = len([f for f in os.listdir(DIR) if f.startswith(fam) and f.endswith(".flac")]) + 1
    full = os.path.join(DIR, f"{fam}_{k}_full.mp3"); dst = os.path.join(DIR, f"{fam}_{k}.flac")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", local_path, "-vn", "-c:a", "libmp3lame", "-b:a", "192k", full], check=True)
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*-\s*(\d+(?:[.,]\d+)?)", fam_word or "")
    if m:  # seconds chosen by hand in the caption, e.g. "ansia 0-12"
        a, b = float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))
        start, length = a, max(2.0, b - a)
    else:
        start, length, _ = best_loop(full)
    make_loop(full, dst, start, length)
    target["mp3"] = os.path.relpath(dst, C.ROOT); target["mp3_lufs"] = lufs(dst)
    target["loop"] = {"start": start, "length": length, "full": os.path.relpath(full, C.ROOT)}
    save(d)
    return fam, target


def listing():
    d = load(); lines = [f"🎚 Musica {d['ratio_db']} dB sotto la voce (/livello per cambiare)"]
    for fam in ("tense", "calm", "fun"):
        lst = d["families"].get(fam, [])
        lines.append(f"\n{NAME[fam].upper()}: " + ("nessun suono, uso la nostra musica" if not lst else ""))
        for i, e in enumerate(lst, 1):
            lines.append(f"  {i}. {e.get('title')} {('– ' + e['artist']) if e.get('artist') else ''}"
                         f" | IG {'✅' if e.get('ig_audio_id') else '—'} | YouTube {'✅' if e.get('mp3') else '— manda l’MP3'}"
                         + (f" | {e['trim_db']:+g} dB" if e.get("trim_db") else ""))
    return "\n".join(lines)


def remove(fam_word, n):
    fam = IT.get(fam_word.lower()); d = load(); lst = d["families"].get(fam or "", [])
    if not 1 <= n <= len(lst): raise ValueError("numero non valido (vedi /suoni_lista)")
    e = lst.pop(n - 1); save(d); return fam, e


def trim(fam_word, n, db):
    fam = IT.get(fam_word.lower()); d = load(); lst = d["families"].get(fam or "", [])
    if not 1 <= n <= len(lst): raise ValueError("numero non valido (vedi /suoni_lista)")
    lst[n - 1]["trim_db"] = float(db); save(d); return fam, lst[n - 1]


def ig_check():
    """Checks every Instagram sound with the Audio API (available to apps?), stores title, artist and loudness."""
    d = load(); uid = os.environ["IG_USER_ID"].strip(); report = []
    for fam, lst in d["families"].items():
        for e in lst:
            if not e.get("ig_audio_id"): continue
            try:
                a = _graph(e["ig_audio_id"], user_id=uid)
                e["ig_ok"] = True
                e["title"] = a.get("title") or e.get("title"); e["artist"] = a.get("display_artist") or a.get("ig_username") or e.get("artist", "")
                e["seconds"] = round((a.get("duration_in_ms") or 0) / 1000)
                if a.get("download_url"): e["ig_lufs"] = lufs(a["download_url"])
                report.append(f"✅ {NAME[fam]} {e.get('n', '')}: {e['title']}{(' – ' + e['artist']) if e.get('artist') else ''}"
                              + (f" ({e['ig_lufs']:.0f} LUFS)" if e.get("ig_lufs") is not None else ""))
            except Exception as ex:
                e["ig_ok"] = False; e["ig_error"] = str(ex)[:200]
                report.append(f"❌ {NAME[fam]} {e.get('n', '')}: Instagram non lo dà alle app ({str(ex)[:90]}). Su Instagram userò la sua versione MP3 nel video.")
    save(d)
    return report


def ig_simulation(video, entry, out):
    """What the Reel will sound like: the clean video + Instagram's own preview of the sound at the volume the bot
    will ask for (Instagram doesn't duck the music under the voice, so neither does this)."""
    conf = ig_config(video, entry)
    if not conf: return None
    a = _graph(entry["ig_audio_id"], user_id=os.environ["IG_USER_ID"].strip())
    url = a.get("download_url")
    if not url: return None
    vol = conf["audio_volume"] / 100.0
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-stream_loop", "-1", "-i", url, "-filter_complex",
                    f"[1:a]volume={vol:.3f},aformat=channel_layouts=stereo[m];[0:a]aformat=channel_layouts=stereo[v];"
                    f"[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out],
                   check=True, timeout=600)
    return out, conf


def free_loop(path, max_end=None, search=60.0, min_len=8.0, max_len=30.0, w=2.0, top=40):
    """Beat-free loop search for ambient tracks where the beat grid is unreliable: every (start, length) pair on a
    ~12 ms grid, scored by spectral similarity over w seconds after the seam, then refined with loop_score."""
    import numpy as np
    x, sr = _pcm(path, seconds=(max_end or search) + max_len + w + 1)
    h = 512
    S = _logspec(x, 2048, h); S = S - S.mean(1, keepdims=True); S /= (np.linalg.norm(S, axis=1, keepdims=True) + 1e-9)
    T = len(S); fps = sr / h; W = int(w * fps)
    limit = (max_end or (search + max_len))
    cands = []
    for l in range(int(min_len * fps), int(max_len * fps) + 1):
        n = T - l
        if n <= W: break
        sim = np.einsum("ij,ij->i", S[:n], S[l:l + n])
        c = np.convolve(sim, np.ones(W) / W, "valid")   # mean similarity over the w s after the seam
        ends = (np.arange(len(c)) + l) / fps
        c[(ends > limit - w) | (np.arange(len(c)) / fps > search)] = -9
        i = int(c.argmax()); cands.append((float(c[i]), i / fps, l / fps))
    cands.sort(reverse=True)
    best = (-2, 0, 0)
    for _, st, L in cands[:top]:
        for dst in (-0.02, 0, 0.02):
            for dl in (-0.03, -0.015, 0, 0.015, 0.03):
                sc = loop_score(x, sr, max(0, st + dst), L + dl, w)
                if sc > best[0]: best = (sc, max(0, st + dst), L + dl)
    return round(best[1], 3), round(best[2], 3), round(best[0], 3)
