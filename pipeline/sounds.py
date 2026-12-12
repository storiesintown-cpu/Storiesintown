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
IT = {"ansia": "tense", "ansiosa": "tense", "tesa": "tense", "paura": "tense", "serena": "calm", "calma": "calm",
      "tranquilla": "calm", "comica": "fun", "divertente": "fun", "tense": "tense", "calm": "calm", "fun": "fun"}
NAME = {"tense": "ansia", "calm": "serena", "fun": "comica"}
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
    lst = [e for e in load()["families"].get(fam, []) if e.get("ig_audio_id") or e.get("mp3")]
    if not lst: return fam, None
    h = int(hashlib.md5(meta.get("id", "").encode()).hexdigest(), 16)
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


def mix(video, out, music, ratio_db=None, trim_db=0.0):
    """Video + music under the voice: music levelled to (voice - ratio) LUFS, ducked while someone speaks,
    looped/cut to the video's length with a short fade-out."""
    ratio_db = load()["ratio_db"] if ratio_db is None else ratio_db
    v, m = lufs(video) or -16.0, lufs(music) or -14.0
    gain = (v - ratio_db) - m + float(trim_db or 0)
    dur = duration(video)
    fc = (f"[1:a]aloop=loop=-1:size=2e9,atrim=0:{dur:.2f},volume={gain:.2f}dB,afade=t=out:st={max(0, dur - 1.2):.2f}:d=1.2,"
          f"aformat=channel_layouts=stereo[m];"
          f"[0:a]aformat=channel_layouts=stereo,asplit=2[v1][v2];"
          f"[m][v1]sidechaincompress=threshold=0.04:ratio=4:attack=15:release=350:makeup=1[md];"
          f"[v2][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-stream_loop", "-1", "-i", music, "-filter_complex", fc,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest", out], check=True, timeout=600)
    return out


def youtube_version(video, meta, part_no, out=None):
    """The video with its family's music for YouTube (and for the Telegram preview)."""
    fam, e = pick(meta, part_no)
    out = out or video.replace(".mp4", "_yt.mp4")
    if e and e.get("mp3") and os.path.exists(os.path.join(C.ROOT, e["mp3"])):
        return mix(video, out, os.path.join(C.ROOT, e["mp3"]), trim_db=e.get("trim_db", 0)), fam, e
    return mix(video, out, _theme_wav(fam, duration(video), meta.get("id", ""))), fam, None


# ------------------------------------------------------------------ Instagram
def ig_config(video, entry):
    """audio_configuration for the Reel, or None. Volume worked out like the YouTube mix (linear %)."""
    if not entry or not entry.get("ig_audio_id"): return None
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


def add_mp3(fam_word, local_path, filename=""):
    """An MP3 from Telegram: the YouTube version of the family's last sound that has none (or a YouTube-only sound)."""
    fam = IT.get((fam_word or "").lower().split()[0] if fam_word else "")
    if not fam: raise ValueError("scrivi nella didascalia la famiglia: ansia, serena o comica")
    os.makedirs(DIR, exist_ok=True)
    d = load(); lst = d["families"].setdefault(fam, [])
    target = next((e for e in reversed(lst) if not e.get("mp3")), None)
    if target is None:
        target = {"title": os.path.splitext(filename)[0] or "mp3", "artist": "", "ig_audio_id": None}; lst.append(target)
    k = len([f for f in os.listdir(DIR) if f.startswith(fam)]) + 1
    dst = os.path.join(DIR, f"{fam}_{k}.mp3")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", local_path, "-vn", "-c:a", "libmp3lame", "-b:a", "192k", dst], check=True)
    target["mp3"] = os.path.relpath(dst, C.ROOT); target["mp3_lufs"] = lufs(dst)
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
