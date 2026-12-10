"""The narration: one take per paragraph of story.json, each with its word times.

  python tools/voice.py                   ElevenLabs (env ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID, or "voice" in story.json)
  python tools/voice.py --engine local    a free voice made on this PC (Kokoro, through "npx hyperframes tts")
  python tools/voice.py --engine files    your own recordings: put vo/p01.wav (or .mp3), vo/p02.wav, ... in vo/ first
  --force          make every take again (otherwise only new or changed paragraphs are made)
  --only p03,p07   make just these takes again
  --voice NAME     Kokoro voice for --engine local (default am_michael)
  python tools/voice.py --engine edge     free Microsoft neural voice (pip install edge-tts, needs internet); falls back to Kokoro
  --edge-voice NAME / --rate +15% / --pitch +8Hz   Edge voice settings; --speed 1.2 speeds up Kokoro takes

Writes vo/pNN.mp3 (or .wav) and vo/pNN.json = {"file", "text", "words": [[start, end, word]], "keep"}.
"keep" is where the take's sound ends: the film plays every take whole, never cut inside.
Numbers in the text should be written as words ("nineteen eighty"), so the voice and the captions agree.
Next: python tools/timeline.py
"""
import argparse, base64, json, os, re, subprocess, sys, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VO = os.path.join(ROOT, "vo")
API = "https://api.elevenlabs.io"
HF = ["npx", "--yes", "hyperframes@0.9.56"]
SHELL = os.name == "nt"


def decode(path, sr=16000):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def speech_end(path, last_word_start):
    """Where the sound of the take really ends (the voice's own decay, after its last word starts)."""
    import numpy as np
    a = decode(path); sr = 16000; hop = 160
    n = len(a) // hop
    if n == 0:
        return 0.0
    rms = np.sqrt((a[: n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(rms)
    thr = max(-52.0, db.max() - 40.0)
    i0 = int(max(0.0, last_word_start) * sr / hop)
    loud = np.where(db[i0:] > thr)[0]
    end = (i0 + (loud[-1] + 1 if len(loud) else 0)) * hop / sr
    return round(min(len(a) / sr, end + 0.12), 3)


def words_from_alignment(al):
    out, word, start = [], "", 0.0
    chars, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    for i, ch in enumerate(chars):
        if ch.isspace():
            if word:
                out.append([round(start, 3), round(en[i - 1], 3), word]); word = ""
        else:
            if not word:
                start = st[i]
            word += ch
    if word:
        out.append([round(start, 3), round(en[-1], 3), word])
    return out


def eleven(text, prev, key, voice, model, fmt):
    body = {"text": text, "model_id": model}
    if prev:
        body["previous_text"] = prev
    req = urllib.request.Request(f"{API}/v1/text-to-speech/{voice}/with-timestamps?output_format={fmt}", data=json.dumps(body).encode(),
                                 method="POST", headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())


def make_eleven(i, paras, story):
    key = os.environ.get("ELEVENLABS_API_KEY")
    voice = os.environ.get("ELEVENLABS_VOICE_ID") or story.get("voice")
    if not key or not voice:
        raise SystemExit("ElevenLabs needs ELEVENLABS_API_KEY and a voice id (ELEVENLABS_VOICE_ID, or \"voice\" in story.json).\n"
                         "No ElevenLabs? Use --engine local (free voice on this PC) or --engine files (your own recordings).")
    models = [os.environ.get("ELEVENLABS_MODEL") or story.get("voice_model") or "eleven_v4", "eleven_v3", "eleven_multilingual_v2"]
    text, prev = paras[i]["text"], paras[i - 1]["text"] if i else None
    last = None
    for model in dict.fromkeys(models):
        for fmt in ("mp3_44100_192", "mp3_44100_128"):
            try:
                d = eleven(text, prev, key, voice, model, fmt)
                mp3 = os.path.join(VO, "p%02d.mp3" % (i + 1))
                open(mp3, "wb").write(base64.b64decode(d["audio_base64"]))
                return mp3, words_from_alignment(d["alignment"])
            except urllib.error.HTTPError as e:
                body = e.read()[:400].decode("utf-8", "replace")
                last = f"ElevenLabs {e.code}: {body}"
                if e.code in (401, 402, 429):
                    raise SystemExit(last + "\n(check the API key, the plan's credits or wait for the rate limit)")
                if "model" in body.lower() and e.code in (400, 404, 422):
                    break  # try the next model
                if e.code in (400, 403) and fmt == "mp3_44100_192":
                    continue  # the bitrate depends on the plan
                raise SystemExit(last)
    raise SystemExit(last or "ElevenLabs failed")


def transcribe_words(path, text):
    """Word times for a take made elsewhere: HyperFrames' transcriber, else spread over the speech by syllables."""
    try:
        r = subprocess.run(HF + ["transcribe", path, "--json"], cwd=ROOT, capture_output=True, text=True, timeout=900, shell=SHELL)
        data = json.loads(r.stdout[r.stdout.find("{"):]) if "{" in r.stdout else None
        found = []

        def walk(o):
            if isinstance(o, dict):
                w = o.get("word") or o.get("text")
                if isinstance(w, str) and isinstance(o.get("start"), (int, float)) and isinstance(o.get("end"), (int, float)) and " " not in w.strip():
                    found.append([float(o["start"]), float(o["end"]), w.strip()])
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(data)
        mine = text.split()
        if found and abs(len(found) - len(mine)) <= max(2, len(mine) // 10):
            if found[0][0] > 1000:  # milliseconds
                found = [[a / 1000, b / 1000, w] for a, b, w in found]
            if len(found) == len(mine):
                return [[a, b, w] for (a, b, _), w in zip(found, mine)]   # keep the script's spelling
            print(f"  note: the transcript has {len(found)} words, the text {len(mine)}: timing words by syllables inside the speech")
    except Exception as e:  # transcriber missing or unexpected output
        print(f"  note: transcription unavailable ({str(e)[:80]}): timing words by syllables inside the speech")
    return spread_words(path, text)


def spread_words(path, text):
    import numpy as np
    a = decode(path); sr = 16000; hop = 160
    n = len(a) // hop
    rms = np.sqrt((a[: n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(rms); loud = np.where(db > max(-50, db.max() - 35))[0]
    t0, t1 = loud[0] * hop / sr, (loud[-1] + 1) * hop / sr
    ws = text.split()
    wt = [max(1, len(re.findall(r"[aeiouy]+", w.lower()))) + (0.8 if re.search(r"[.!?,;:]$", w) else 0) for w in ws]
    tot, t, out = sum(wt), t0, []
    for w, k in zip(ws, wt):
        d = (t1 - t0) * k / tot
        out.append([round(t, 3), round(t + d * 0.85, 3), w]); t += d
    return out


def make_local(i, paras, voice):
    wav = os.path.join(VO, "p%02d.wav" % (i + 1))
    txt = os.path.join(VO, "p%02d.txt" % (i + 1))
    open(txt, "w", encoding="utf-8").write(paras[i]["text"])
    r = subprocess.run(HF + ["tts", txt, "-o", wav, "-v", voice], cwd=ROOT, capture_output=True, text=True, shell=SHELL)
    if r.returncode or not os.path.exists(wav):
        raise SystemExit("the local voice failed:\n" + (r.stdout + r.stderr)[-1500:] +
                         "\nIt needs Python 3.10+ with: pip install kokoro-onnx soundfile")
    return wav, transcribe_words(wav, paras[i]["text"])


def _norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


def align(found, text):
    """Edge's word times -> the script's words (keeps the script's spelling); None if they can't be matched."""
    mine = text.split()
    if len(found) == len(mine):
        return [[a, b, w] for (a, b, _), w in zip(found, mine)]
    out, j = [], 0
    for w in mine:
        k = _norm(w)
        while j < len(found) and _norm(found[j][2]) != k and not k.startswith(_norm(found[j][2]) or "#"):
            j += 1
        if j >= len(found):
            return None
        out.append([found[j][0], found[j][1], w]); j += 1
    return out


# emotion -> (rate %, pitch Hz, volume %) added to the base settings: natural, never cartoonish
EMOTION = {"surprised": (10, 6, 0), "excited": (10, 5, 5), "happy": (5, 3, 0), "scared": (12, 7, -5),
           "angry": (4, -1, 10), "shout": (6, 1, 15), "sad": (-10, -3, -5), "whisper": (-6, -1, -30),
           "nervous": (12, 4, -5), "proud": (-2, 2, 5), "deadpan": (-4, -2, 0), "creepy": (-14, -8, -5)}

# Only these Edge voices are the new, natural-sounding generation; older ones (Guy, Jenny, Ana...) sound robotic.
NATURAL_MEN = ["en-US-AndrewMultilingualNeural", "en-AU-WilliamMultilingualNeural"]
NATURAL_WOMEN = ["en-US-AvaMultilingualNeural", "en-US-EmmaMultilingualNeural"]
OLD_MEN = ("Guy", "Christopher", "Eric", "Roger", "Steffan", "Ryan", "Thomas", "Davis", "Tony", "Jason", "Andrew", "William", "Brian")
OLD_KIDS = ("Ana", "Maisie")
_CAST = {}

def natural_voices(story):
    """Every speaking character -> a natural voice (dict name/rate/pitch), keeping its kind (man, woman, kid, elder,
    monster) and giving different characters different voices where possible."""
    key = id(story)
    if key in _CAST: return _CAST[key]
    want = dict(story.get("voices") or {})
    for p in story.get("paragraphs", []):
        sp = p.get("speaker")
        if sp and sp != "me" and sp not in want: want[sp] = ""
    men, women, out = list(NATURAL_MEN), list(NATURAL_WOMEN), {}
    for who, v in want.items():
        name = v.get("name", "") if isinstance(v, dict) else str(v or "")
        pitch = _num(v.get("pitch"), "Hz") if isinstance(v, dict) else 0
        rate = _num(v.get("rate"), "%") if isinstance(v, dict) else 0
        if "Multilingual" in name and "Brian" not in name:
            out[who] = {"name": name, "rate": rate, "pitch": pitch}; continue
        kid = any(k in name for k in OLD_KIDS) or who in ("theo", "boy", "girl", "kid", "kid1", "kid2")
        man = (not kid) and (any(m in name for m in OLD_MEN) or (not name and who in ("baker", "mayor", "doctor", "cop", "dad", "grandpa", "teacher_m")))
        if kid:
            out[who] = {"name": "en-US-EmmaMultilingualNeural", "rate": 6, "pitch": 10}
        elif man:
            nm = men[0] if men else NATURAL_MEN[0]
            if len(men) > 1: men.pop(0)
            out[who] = {"name": nm, "rate": max(-15, rate), "pitch": max(-18, min(pitch, 0))}
        else:
            nm = women[0] if women else NATURAL_WOMEN[0]
            if len(women) > 1: women.pop(0)
            out[who] = {"name": nm, "rate": max(-15, rate), "pitch": max(-12, min(pitch, 6))}
    _CAST[key] = out
    return out

def _num(v, unit):
    m = re.match(r"\s*([+-]?\d+(?:\.\d+)?)", str(v or "0"))
    return float(m.group(1)) if m else 0.0

def para_voice(story, p, voice, rate, pitch):
    """Voice, rate, pitch and volume for one paragraph: the speaker's own Edge voice (story "voices") plus its emotion."""
    sp = p.get("speaker")
    v = natural_voices(story).get(sp) if sp and sp != "me" else None
    r, ph, vol = _num(rate, "%"), _num(pitch, "Hz"), 0.0
    if v:  # characters: a natural voice of their own, a little calmer than the hyped narrator
        voice, r, ph = v["name"], r - 8 + v["rate"], v["pitch"]
    e = EMOTION.get(p.get("emotion"), (0, 0, 0))
    r, ph, vol = r + e[0], ph + e[1], vol + e[2]
    f = lambda x, u: f"{'+' if x >= 0 else '-'}{abs(int(round(x)))}{u}"
    return voice, f(r, "%"), f(ph, "Hz"), f(vol, "%")


def make_edge(i, paras, voice, rate, pitch, story=None):
    import asyncio
    import edge_tts
    text = paras[i]["text"]
    voice, rate, pitch, volume = para_voice(story or {}, paras[i], voice, rate, pitch)
    mp3 = os.path.join(VO, "p%02d.mp3" % (i + 1))
    found = []

    async def go():
        try:
            c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=volume, boundary="WordBoundary")
        except TypeError:  # older edge-tts: word boundaries are the default
            c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=volume)
        with open(mp3, "wb") as f:
            async for ch in c.stream():
                if ch["type"] == "audio":
                    f.write(ch["data"])
                elif ch["type"] == "WordBoundary":
                    found.append([ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]])
    for attempt in range(3):
        try:
            found.clear(); asyncio.run(go())
            if os.path.getsize(mp3) > 1000: break
        except Exception as e:
            print(f"  edge attempt {attempt + 1} failed: {str(e)[:120]}")
    else:
        raise RuntimeError("edge-tts failed")
    wav = os.path.join(VO, "p%02d.wav" % (i + 1))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", "44100", "-ac", "1", wav], check=True)
    os.remove(mp3)
    words = align(found, text) if found else None
    return wav, (words or spread_words(wav, text))


def speed_up(wav, words, speed):
    """Faster Kokoro take (pitch kept) with its word times scaled to match."""
    if not speed or abs(speed - 1) < 0.01:
        return wav, words
    tmp = wav + ".fast.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-af", f"atempo={speed:.3f}", tmp], check=True)
    os.replace(tmp, wav)
    return wav, [[round(a / speed, 3), round(b / speed, 3), w] for a, b, w in words]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="eleven", choices=["eleven", "local", "files", "edge"])
    ap.add_argument("--edge-voice", default="en-US-BrianMultilingualNeural")
    ap.add_argument("--rate", default="+15%")
    ap.add_argument("--pitch", default="+8Hz")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--voice", default="am_michael")
    a = ap.parse_args()
    story = json.load(open(os.path.join(ROOT, "story.json"), encoding="utf-8"))
    paras = story["paragraphs"]
    os.makedirs(VO, exist_ok=True)
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    made, chars = 0, 0
    for i, p in enumerate(paras):
        pid = "p%02d" % (i + 1)
        meta = os.path.join(VO, pid + ".json")
        old = json.load(open(meta, encoding="utf-8")) if os.path.exists(meta) else None
        redo = a.force or pid in only or not old or old.get("text") != p["text"] or old.get("v") != repr(para_voice(story, p, a.edge_voice, a.rate, a.pitch))
        if only and pid not in only:
            redo = False if old else redo
        if redo:
            if a.engine == "eleven":
                f, words = make_eleven(i, paras, story); chars += len(p["text"])
            elif a.engine == "edge":
                try:
                    f, words = make_edge(i, paras, a.edge_voice, a.rate, a.pitch, story)
                except Exception as e:
                    print(f"  {pid}: Edge voice unavailable ({str(e)[:100]}), using Kokoro instead")
                    f, words = speed_up(*make_local(i, paras, a.voice), a.speed)
            elif a.engine == "local":
                f, words = speed_up(*make_local(i, paras, a.voice), a.speed)
            else:
                f = next((os.path.join(VO, pid + ext) for ext in (".wav", ".mp3", ".m4a") if os.path.exists(os.path.join(VO, pid + ext))), None)
                if not f:
                    raise SystemExit(f"missing your recording vo/{pid}.wav (one file per paragraph, in order)")
                words = transcribe_words(f, p["text"])
            if not words:
                raise SystemExit(f"{pid}: no words came back")
            keep = speech_end(f, words[-1][0])
            json.dump({"file": os.path.basename(f), "text": p["text"], "words": words, "keep": keep, "v": repr(para_voice(story, p, a.edge_voice, a.rate, a.pitch))}, open(meta, "w", encoding="utf-8"), indent=1)
            made += 1
        m = json.load(open(meta, encoding="utf-8"))
        w = m["words"]
        n = len(p["text"].split())
        flag = "" if len(w) == n else f"   <-- {len(w)} timed words for {n} written: check the text"
        span = max(0.1, w[-1][1] - w[0][0])
        print(f"{pid} {'new ' if redo else 'kept'} {m['keep']:6.2f}s  {round(len(w) / span * 60):3d} wpm  {p['text'][:56]}{flag}")
    print(f"{made} take(s) made" + (f", {chars} characters sent to ElevenLabs" if chars else "") + ". Next: python tools/timeline.py")


if __name__ == "__main__":
    main()
