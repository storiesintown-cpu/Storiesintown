"""The short's sound: the narration (takes whole, character lines pitched like the format's character voices), an original
score made in code that follows each paragraph's "mood", and sound effects on the actions, timed to the words.
Mix: fixed gain + look-ahead limiter to -14 LUFS, music ducked under the voice. Writes audio/voice.wav, music.wav, sfx.wav, mix.wav.

  python tools/audio.py

Moods (story.json, per paragraph): playful, light, sneaky, trouble, night, wonder, chaos, hush, love, flashback, ending.
Sound effects come from shots.json by themselves (each effect and action has its sound) plus any "sfx" a shot lists:
  "sfx": [{"at": "door", "s": "knock", "gain": -10}]   names: see SFX below.
"""
import json, os, re, subprocess, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snd as S

SR = S.SR
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "audio")
norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower())


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def has_rubberband():
    r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True)
    return "rubberband" in r.stdout


# ---------------------------------------------------------------- 1 voice
BLASTS = []   # explosion hits from covers: dead air just before, everything else pulled down while the blast roars
COVER = [None]   # the sounds over covered words, mixed on top after the effects are levelled
VOICE_FX = {}   # speaker -> "villain" (story.json "voices": {"nyx": {..., "fx": "villain"}}): darker, doubled an octave down, a cold echo


def build_voice(TL, N):
    v = np.zeros((N, 2), np.float32)
    rb = None
    for tk in TL["takes"]:
        src = os.path.join(ROOT, "vo", tk["file"])
        semis = tk.get("pitch") or 0
        if semis:
            rb = has_rubberband() if rb is None else rb
            ratio = 2 ** (semis / 12)
            out = os.path.join(OUT, tk["pid"] + "_pitch.wav")
            af = f"rubberband=pitch={ratio:.4f}:transients=crisp" if rb else f"asetrate={int(44100 * ratio)},aresample=44100,atempo={1 / ratio:.5f}"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", af, "-ar", str(SR), "-ac", "2", out], check=True)
            src = out
        if VOICE_FX.get(tk.get("speaker")) == "villain":
            out = os.path.join(OUT, tk["pid"] + "_villain.wav")
            low = "rubberband=pitch=0.5" if (rb if rb is not None else has_rubberband()) else "asetrate=22050,aresample=44100,atempo=2.0"
            fc = (f"[0:a]asplit=2[a][b];[b]{low},volume=0.42,lowpass=f=900[l];[a]equalizer=f=180:t=q:w=1:g=3,equalizer=f=3200:t=q:w=1.5:g=2[h];"
                  f"[h][l]amix=inputs=2:normalize=0,acompressor=threshold=0.12:ratio=3:attack=5:release=120,"
                  f"aecho=0.85:0.5:38|74:0.22|0.12,highpass=f=60")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-ar", str(SR), "-ac", "2", out], check=True)
            src = out
        a = decode(src)[: int(tk["keep"] * SR)]
        fi = int(0.006 * SR); a[:fi] *= np.linspace(0, 1, fi)[:, None]
        fo = int(0.02 * SR); a[-fo:] *= np.linspace(1, 0, fo)[:, None]
        i = int(round(tk["start"] * SR)); j = min(N, i + len(a))
        v[i:j] += a[: j - i]
    return v


# ---------------------------------------------------------------- 2 music (moods)
BPM = 116; BEAT = 60 / BPM; BAR = 4 * BEAT
CH = {"C": [60, 64, 67], "G": [55, 59, 62], "Am": [57, 60, 64], "F": [53, 57, 60], "Dm": [50, 53, 57], "Bb": [46, 50, 53], "E": [52, 56, 59], "A": [57, 61, 64], "Em": [52, 55, 59]}
MEL = [(0, 76, 1), (1, 79, 1), (2, 76, 1), (3, 72, 1), (4, 74, 1), (5, 79, 1), (6, 71, 1), (7, 74, 1), (8, 72, 1), (9, 76, 1), (10, 81, 1), (11, 79, 1),
       (12, 77, 1), (13, 76, 1), (14, 74, 2), (16, 79, 1), (17, 76, 1), (18, 79, 1), (19, 84, 1), (20, 83, 1), (21, 79, 1), (22, 74, 1), (23, 79, 1),
       (24, 81, 1), (25, 79, 1), (26, 76, 1), (27, 72, 1), (28, 74, 1.5), (29.5, 76, 0.5), (30, 74, 2)]


def section(buf, t0, t1, chords, *, arp=0.16, bassg=0.22, drums=0.0, clapg=0.0, shake=0.0, mel=None, melg=0.12, mel_from=0, transpose=0, padg=0.0, oct=12, glockg=0.0):
    nb = int(np.ceil((t1 - t0) / BAR))
    for b in range(nb):
        bs = t0 + b * BAR
        if bs >= t1 - 0.05:
            break
        ch = [n + transpose for n in CH[chords[b % len(chords)]]]
        if padg:
            S.put(buf, S.pad([c + oct - 12 for c in ch] + [ch[0] - 12], min(BAR, t1 - bs) + 0.3, 0.25, 0.4) * padg, bs)
        if arp:
            for k, p in enumerate([0, 1, 2, 1, 3, 2, 1, 2]):
                tk = bs + k * BEAT / 2
                if tk >= t1 - 0.03:
                    break
                S.put(buf, S.mallet((ch + [ch[0] + 12])[p] + oct, 0.5) * arp * (1.0 if k % 2 == 0 else 0.75), tk, pan=-0.25 + 0.5 * (k % 2))
        if bassg:
            for k, n in ((0, ch[0] - 24), (2, ch[2] - 24)):
                if bs + k * BEAT < t1 - 0.05:
                    S.put(buf, S.bass(n, 0.45) * bassg, bs + k * BEAT)
        if drums:
            for k in range(4):
                tk = bs + k * BEAT
                if tk >= t1 - 0.03:
                    break
                if k in (0, 2):
                    S.put(buf, S.kick() * drums, tk)
                if clapg and k in (1, 3):
                    S.put(buf, S.clap() * clapg, tk, pan=0.1)
        if shake:
            for k in range(8):
                if bs + k * BEAT / 2 < t1 - 0.03:
                    S.put(buf, S.shaker() * shake * (1.0 if k % 2 else 0.6), bs + k * BEAT / 2, pan=0.35)
        if glockg:
            for k in (1, 3):
                if bs + (k + 0.5) * BEAT < t1 - 0.05:
                    S.put(buf, S.glock(ch[(b + k) % 3] + 24, 0.6) * glockg, bs + (k + 0.5) * BEAT, pan=0.4)
    if mel:
        for beat, m, d in MEL:
            for rep in range(8):
                tr = t0 + (beat + mel_from * 4) * BEAT + rep * 32 * BEAT
                if t0 + mel_from * BAR <= tr < t1 - 0.1:
                    S.put(buf, S.whistle(m + transpose, min(d * BEAT, t1 - tr)) * melg, tr, pan=0.05)


def mood(buf, name, t0, t1, END):
    if t1 - t0 < 0.3:
        return
    if name == "playful":
        section(buf, t0, t1, ["C", "G", "Am", "F"], arp=0.16, drums=0.22, clapg=0.08, shake=0.05, mel=True, melg=0.10, mel_from=1)
    elif name == "light":
        section(buf, t0, t1, ["F", "C", "Dm", "Bb"], arp=0.13, drums=0.15, shake=0.04, mel=True, melg=0.08, mel_from=1)
    elif name == "love":
        section(buf, t0, t1, ["F", "C", "Dm", "Bb"], arp=0.12, bassg=0.18, drums=0.08, shake=0.03, mel=True, melg=0.09, mel_from=1, transpose=5, padg=0.14)
    elif name == "flashback":
        for beat, n, d in MEL[:16]:
            tk = t0 + 0.05 + beat * BEAT * 0.8
            if tk < t1 - 0.1:
                S.put(buf, S.glock(n + 12, 0.9) * 0.16, tk, pan=0.1)
    elif name == "sneaky":
        for b in range(int((t1 - t0) / BAR) + 1):
            bs = t0 + b * BAR
            notes = [45, 48, 52, 48, 45, 48, 52, 48] if b % 2 == 0 else [40, 44, 47, 44, 40, 44, 47, 44]
            for k, n in enumerate(notes):
                if bs + k * BEAT / 2 < t1 - 0.05:
                    S.put(buf, S.pluck(n + 12, 0.3, 0.4) * (0.26 if k % 2 == 0 else 0.18), bs + k * BEAT / 2, pan=-0.2)
            for k in (1, 3):
                if bs + (k + 0.5) * BEAT < t1 - 0.05:
                    S.put(buf, S.glock([76, 72, 79, 71][(b + k) % 4], 0.5) * 0.08, bs + (k + 0.5) * BEAT, pan=0.4)
            if bs < t1 - 0.05:
                S.put(buf, S.kick(0.25, 90, 45) * 0.12, bs)
    elif name == "trouble":
        for b in range(int((t1 - t0) / BAR) + 1):
            bs = t0 + b * BAR
            ch = ["Dm", "Bb", "C", "A"][b % 4]
            root = CH[ch][0] - 12
            third = root + 3 if ch == "Dm" else root + 4
            for k in range(8):
                tk = bs + k * BEAT / 2
                if tk >= t1 - 0.05:
                    break
                S.put(buf, S.pluck([root, root, third, root, root + 7, root, third, root][k], 0.25, 0.5) * 0.22, tk, pan=-0.15)
            if bs < t1 - 0.05:
                S.put(buf, S.pad([c - 12 for c in CH[ch]], min(BAR, t1 - bs) + 0.2, 0.3, 0.3, 700) * 0.18, bs)
                S.put(buf, S.kick() * 0.18, bs)
                if bs + 2 * BEAT < t1 - 0.05:
                    S.put(buf, S.kick() * 0.14, bs + 2 * BEAT)
                for k in (1, 3):
                    if bs + k * BEAT < t1 - 0.05:
                        S.put(buf, S.snare() * 0.07, bs + k * BEAT, pan=0.15)
        S.put(buf, S.brass([62, 65, 69, 74], 0.9) * 0.2, t0 + 0.02)
    elif name == "night":
        S.put(buf, S.pad([45, 52, 57, 60], t1 - t0 + 0.6, 0.6, 0.8, 600) * 0.32, t0)
        t = t0 + 0.3
        while t < t1 - 0.4:
            S.put(buf, S.kick(0.25, 70, 40) * 0.22, t); S.put(buf, S.kick(0.22, 70, 40) * 0.15, t + 0.26); t += 1.15
        for k, n in enumerate([81, 76, 84, 79, 72, 81, 76, 84]):
            tk = t0 + 0.8 + k * 1.3
            if tk < t1 - 0.3:
                S.put(buf, S.glock(n, 0.9) * 0.06, tk, pan=-0.4 + 0.12 * k)
    elif name == "wonder":
        for b in range(int((t1 - t0) / BAR) + 1):
            bs = t0 + b * BAR
            ch = ["Am", "F", "C", "G"][b % 4]
            if bs >= t1 - 0.6:
                break
            S.put(buf, S.pad(CH[ch] + [CH[ch][0] - 12], min(BAR, t1 - 0.5 - bs) + 0.4, 0.4, 0.5, 800) * (0.18 + 0.03 * b), bs)
            for k in range(4):
                if bs + k * BEAT < t1 - 0.6:
                    S.put(buf, S.mallet(([c + 12 for c in CH[ch]] + [CH[ch][0] + 24])[k], 0.9) * 0.12, bs + k * BEAT, pan=-0.2 + 0.13 * k)
        if t1 - t0 > 2.5:
            S.put(buf, S.rise(1.3, 300, 4000) * 0.12, t1 - 1.6)
    elif name == "chaos":
        for b in range(int((t1 - t0) / (BEAT / 2)) + 1):
            tk = t0 + 0.1 + b * BEAT / 2
            if tk >= t1 - 0.05:
                break
            S.put(buf, S.tom([45, 45, 50, 45, 52, 45, 50, 48][b % 8], 0.3) * 0.16, tk, pan=(-0.3 if b % 2 else 0.3))
            S.put(buf, S.bass(38 if (b // 8) % 2 == 0 else 41, 0.25) * 0.2, tk)
            if b % 4 == 0:
                S.put(buf, S.kick() * 0.2, tk)
            if b % 16 == 0:
                S.put(buf, S.brass([50, 53, 57, 62], 0.45) * 0.22, tk)
    elif name == "hush":
        S.put(buf, S.pad([69, 76], t1 - t0 + 0.3, 0.3, 0.3, 1500) * 0.10, t0)
    elif name == "ending":
        t_out = min(t1, END - 0.85)
        section(buf, t0, t_out, ["C", "G", "F", "C"], arp=0.15, drums=0.2, clapg=0.07, shake=0.05, mel=True, melg=0.09)
    else:
        mood(buf, "playful", t0, t1, END)


def build_music_theme(TL, N, END, story):
    """The channel's library (themes.py): one track under the whole film, quieter on hush/flashback paragraphs."""
    import themes
    name = themes.pick(story, story.get("id", ""))
    m = np.zeros((N, 2), np.float32)
    t_out = END - 0.85
    themes.TRACKS[name](m, 0.0, t_out + 0.4)
    env = np.ones(N, np.float32)
    for tk in TL["takes"]:
        g = {"hush": 0.45, "flashback": 0.65}.get(tk.get("mood"), 1.0)
        if g != 1.0:
            a = int(max(0, tk["first"] - 0.1) * SR); b = int((tk["start"] + tk["keep"]) * SR)
            env[a:b] = g
    k = int(0.15 * SR); env = np.convolve(env, np.ones(k) / k, mode="same").astype(np.float32)
    m *= env[:, None]
    for n in (48, 60, 64, 67, 72):
        S.put(m, S.mallet(n + 12, 1.0) * 0.12, t_out - 0.05)
    S.put(m, S.tom(52, 0.25) * 0.5, END - 0.78); S.put(m, S.tom(45, 0.3) * 0.55, END - 0.6); S.put(m, S.cymbal(1.0) * 0.35, END - 0.42)
    fade = np.clip((END - np.arange(N) / SR) / 0.25, 0, 1)
    return m * fade[:, None], [(name, 0.0, END)]


def build_music(TL, N, END):
    m = np.zeros((N, 2), np.float32)
    takes = TL["takes"]
    secs, cur, t0 = [], None, 0.0
    for tk in takes:
        md = tk.get("mood") or "playful"
        if md != cur:
            if cur is not None:
                secs.append((cur, t0, tk["first"] - 0.1))
            cur, t0 = md, (0.0 if cur is None else tk["first"] - 0.1)
    secs.append((cur or "playful", t0, END))
    for name, a, b in secs:
        mood(m, name, a, b, END)
    # the button: a final chord and a rimshot on the last frames
    t_out = END - 0.85
    for n in (48, 60, 64, 67, 72):
        S.put(m, S.mallet(n + 12, 1.0) * 0.12, t_out - 0.05)
    S.put(m, S.tom(52, 0.25) * 0.5, END - 0.78); S.put(m, S.tom(45, 0.3) * 0.55, END - 0.6); S.put(m, S.cymbal(1.0) * 0.35, END - 0.42)
    fade = np.clip((END - np.arange(N) / SR) / 0.25, 0, 1)
    return m * fade[:, None], secs


# ---------------------------------------------------------------- 3 effects
SFX = {
    "pop": lambda: S.pop(), "whoosh": lambda: S.whoosh(0.5, 400, 2500), "sparkle": lambda: S.sparkle(), "ding": lambda: S.ding(84, 1.0),
    "bell": lambda: S.bell(50, 4.5), "bikebell": lambda: S.bikebell(), "boing": lambda: S.boing(0.35), "womp": lambda: S.womp((55, 54, 53, 50), 0.2),
    "honk": lambda: S.honk((40, 44), 0.8), "beep": lambda: S.beep(93, 0.09), "kaching": lambda: S.kaching(), "scratch": lambda: S.scratch(1.0, 8),
    "squeak": lambda: S.squeak(1.0), "knock": lambda: S.knock(180, 0.3, 80) + 0.8 * S.knock(180, 0.3, 80), "slam": lambda: S.slam(), "click": lambda: S.click(),
    "clink": lambda: S.clink(92), "crowd": lambda: S.crowd(1.6, 1.0), "roar": lambda: S.roar(1.6), "crunch": lambda: S.crunch(), "chomp": lambda: S.chomp(),
    "tear": lambda: S.tear(0.9), "bark": lambda: S.bark(), "yip": lambda: S.yip(), "flap": lambda: S.flap(0.4), "fire": lambda: S.fire(1.4),
    "tick": lambda: S.tick(True), "crickets": lambda: S.crickets(1.8), "wind": lambda: S.wind(3.0), "swish": lambda: S.swish(0.4),
    "rise": lambda: S.rise(0.9, 300, 3500), "slidewhistle": lambda: S.slidewhistle(0.6, 84, 72), "slideup": lambda: S.slidewhistle(0.6, 72, 86),
    "heart": lambda: S.heart(), "question": lambda: S.question(), "hit": lambda: S.hit(40), "kick": lambda: S.kick(0.6, 80, 40), "clap": lambda: S.clap(),
    "splash": lambda: S.whoosh(0.4, 800, 6000) + 0.5 * S.pop(0.12),
    "charge": lambda: S.charge(), "zap": lambda: S.zap(), "beam": lambda: S.beam(), "blast": lambda: S.blast(), "impact": lambda: S.impact(), "explosion": lambda: S.explosion(), "suck": lambda: S.suck(), "revboom": lambda: S.revboom(), "shimmer": lambda: S.shimmer(),
}
# a covered word ("cover" on a paragraph): the sound that drowns it, loud and right on the word
# (sound, gain dB, offset s[, "e" = from the end of the covered word instead of its start])
# "cut" = from the next cut after the word: a Blender plate's blast hits 0.2 s before its last frame
COVER_SFX = {"explosion": [("revboom", -3, -0.95, "cut"), ("impact", 5, -0.2, "cut"), ("explosion", 6, -0.2, "cut"), ("crunch", -6, 0.05, "cut")], "roar": [("roar", 4, -0.05), ("hit", -2, -0.05)],
             "thunder": [("zap", -2, -0.03), ("blast", 2, 0.0)], "bell": [("bell", 4, -0.04), ("bell", 0, 0.25)], "horn": [("honk", 4, -0.04)],
             "crowd": [("crowd", 4, -0.05), ("clap", -2, 0.0)], "sneeze": [("pop", 2, -0.02), ("whoosh", 0, 0.0)],
             "impact": []}   # "impact": the shot's impact frame on that word makes the sound
# effect type -> [(sound, gain dB, offset s)]
FX_SFX = {
    "sparkle": [("sparkle", -9, -0.02), ("pop", -12, 0.0)], "twinkle": [("sparkle", -17, 0.0)], "puff": [("whoosh", -13, -0.03), ("pop", -14, 0.02)],
    "smoke": [("wind", -21, 0.0)], "hearts": [("heart", -11, 0.05)], "confetti": [("pop", -10, 0.0), ("pop", -13, 0.12), ("crowd", -15, 0.05)],
    "fire": [("fire", -14, 0.0)], "glow": [("sparkle", -13, -0.02)], "ring": [("ding", -13, 0.0)], "flash": [("hit", -10, 0.0)], "shake": [("hit", -8, 0.0)],
    "label": [("pop", -9, 0.0)], "bubble": [("pop", -10, 0.0)], "question": [("question", -10, 0.02)], "exclaim": [("pop", -9, 0.0), ("ding", -15, 0.03)],
    "grow": [("boing", -10, 0.0)], "shrink": [("slidewhistle", -11, 0.0)], "float": [("rise", -13, 0.0)], "spin": [("whoosh", -12, 0.0)],
    "vanish": [("pop", -9, 0.0), ("whoosh", -14, 0.02)], "appear": [("pop", -8, 0.0), ("sparkle", -13, 0.03)], "speed": [("whoosh", -12, 0.0)],
    # magic and fights
    "orb": [("charge", -12, 0.0)], "beam": [("whoosh", -12, -0.05), ("beam", -11, 0.0), ("blast", -10, 0.12)], "lightning": [("zap", -9, 0.0), ("blast", -13, 0.1)],
    "aura": [("rise", -15, 0.0), ("shimmer", -17, 0.05)], "pillar": [("fire", -11, 0.0), ("blast", -9, 0.0)], "shield": [("shimmer", -12, 0.0)],
    "portal": [("shimmer", -12, 0.0), ("rise", -16, 0.0)], "storm": [("zap", -14, 0.0), ("blast", -16, 0.2)], "glitch": [("scratch", -14, 0.0), ("hit", -12, 0.05)],
    "clash": [("beam", -11, 0.0), ("zap", -12, 0.1), ("blast", -9, 0.0)], "shockwave": [("blast", -10, 0.0), ("whoosh", -13, 0.0)],
    # saga extras (t_extra.js)
    "circle": [("shimmer", -12, 0.0), ("charge", -16, 0.05)], "ascend": [("rise", -10, 0.0), ("shimmer", -12, 0.1), ("bell", -18, 0.2)],
    "relic": [("shimmer", -13, 0.0)], "readrule": [("sparkle", -10, 0.0), ("shimmer", -14, 0.08)], "rocks": [("crunch", -8, 0.0), ("knock", -10, 0.1), ("blast", -14, 0.05)],
    "darkorb": [("charge", -10, 0.0), ("zap", -15, 0.3)], "breath": [("roar", -10, 0.0), ("fire", -9, 0.05)], "drop": [("knock", -13, 0.35)],
    "shock": [("whoosh", -10, 0.0), ("hit", -13, 0.0)], "air": [],
    "circles": [("shimmer", -11, 0.0), ("charge", -14, 0.1), ("sparkle", -14, 0.4)], "shield": [("whoosh", -12, 0.0), ("shimmer", -12, 0.05)],
    "tornado": [("whoosh", -8, 0.0), ("whoosh", -12, 0.5)], "cracks": [("crunch", -10, 0.0), ("charge", -14, 0.1)], "mana": [("sparkle", -13, 0.0)],
    "skycircle": [("charge", -10, 0.0), ("rise", -11, 0.3), ("blast", -9, 1.0)],
    # technical-art pass: cuts, crystal bursts, dashes (the "attack" effect has its own layered handler below)
    "shatter": [("suck", -12, -0.35), ("impact", -8, 0.0), ("crunch", -9, 0.05), ("revboom", -10, 0.02), ("sparkle", -16, 0.25)],
    "afterimage": [("whoosh", -12, 0.0)], "dash": [("whoosh", -9, 0.0), ("swish", -13, 0.05)], "mist": [("wind", -22, 0.0)],
    "pfx": [("impact", -12, 0.0)],
}
# attack layers (the way a heavy hit is built: swing, element, hit, boom, tail), by element
ATK_RELEASE = {"fire": [("fire", -13, 0.0)], "ice": [("sparkle", -15, 0.0)], "lightning": [("zap", -10, 0.0)], "holy": [("shimmer", -14, 0.0)],
               "shadow": [("suck", -13, -0.05)], "nature": [("crunch", -10, 0.0)], "arcane": [("shimmer", -16, 0.0)]}
ATK_TAIL = {"fire": [("fire", -14, 0.05), ("blast", -12, 0.0)], "ice": [("crunch", -11, 0.0), ("sparkle", -16, 0.08)], "lightning": [("blast", -10, 0.0), ("zap", -15, 0.1)],
            "holy": [("bell", -21, 0.05), ("blast", -13, 0.0)], "shadow": [("revboom", -11, 0.0)], "nature": [("crunch", -8, 0.0), ("knock", -12, 0.08)],
            "arcane": [("blast", -12, 0.0), ("shimmer", -18, 0.1)]}


def attack_element(f):
    if f.get("element"):
        return f["element"]
    if f.get("kind") == "bolt":
        return "lightning"
    import colorsys
    c = str(f.get("color") or "#9b5cff").lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, l, _ = colorsys.rgb_to_hls(r, g, b); d = h * 360
    if l < 0.25: return "shadow"
    if d < 40 or d > 345: return "fire"
    if d < 65: return "holy"
    if d < 160: return "nature"
    if d < 215: return "ice"
    return "arcane"


def attack_layers(f, t0, cast_do):
    """Sounds of one "attack" on the same events as the picture (t_auto.js A.atkTL): charge, release, travel, impact, sustain, end."""
    pw = max(1, min(3, int(f.get("power", 1) or 1))); w = f.get("weight") or [0.9, 1.15, 1.5][pw - 1]; kind = f.get("kind", "beam")
    W = {"spikes": 0.42, "meteor": 0.55, "rain": 0.55, "spiral": 0.42}.get(kind, 0.34) * w * (0.85 + 0.15 * pw); R = 0.1
    TR = f.get("travel", {"bolt": 0.25, "spikes": 0.45, "meteor": 0.7, "rain": 0.6, "jet": 0.28, "spiral": 0.55}.get(kind, 0.38))
    hold = f.get("hold", {"orb": 0, "spikes": 0, "meteor": 0, "spiral": 0, "rain": 0.9 + 0.3 * pw, "jet": 1.0}.get(kind, 0.85))
    tRel = t0 + W; tFire = tRel + R; tImp = tFire + TR; tEnd = tImp + hold
    el = attack_element(f); out = []; big = 3 * (pw - 1)   # louder with power
    add = lambda name, t, g: out.append((t, name, g, 0.0))
    add("charge" if el != "lightning" else "zap", t0, -16 + big); add("suck", tRel - 0.14, -17 + big)
    if pw >= 3: add("rise", t0, -14)
    add("whoosh", tRel, -10)
    for n, g, o in ATK_RELEASE.get(el, []): add(n, tRel + o, g)
    if kind == "spikes":
        add("slam", tFire, -8)
        for i in range(1, 8): add("knock" if i % 2 else "crunch", tFire + (tImp - tFire) * i / 7, -17 + i)
    if kind in ("meteor", "rain"):
        add("whoosh", tImp - 0.35, -8)   # the fall
    if kind == "jet":
        add("fire" if el == "fire" else "wind", tFire, -11)
    add("hit", tImp, -6); add("impact", tImp, -9 + big / 2)
    if f.get("defend") in ("block", "shield") or cast_do.get(f.get("to")) == "block":
        add("clink", tImp, -9); add("ding", tImp + 0.02, -20)
    if w >= 1.3 or pw >= 2 or kind in ("meteor", "rain"): add("revboom", tImp, -9 + big / 2)
    for n, g, o in ATK_TAIL.get(el, []): add(n, tImp + o, g)
    if kind == "rain":   # the other stones landing around
        for i in range(1, 3 + 3 * pw): add("blast" if i % 2 else "crunch", tImp + 0.15 + (hold - 0.1) * i / (3 + 3 * pw), -13)
    if str(f.get("to", "")).startswith("prop:"): add("roar", tImp + 0.2, -12)   # the creature growls after the hit
    if hold > 0 and kind in ("beam", "bolt"): add("beam", tImp, -15); add("blast", tEnd, -17)
    if el == "fire": add("fire", tEnd + 0.1, -21)
    return out, tImp


def blade_layers(f, t0, cast_do):
    out = [(t0 - 0.12, "swish", -9, 0.0), (t0, "hit", -6, 0.0)]
    if cast_do.get(f.get("to")) == "block":
        out += [(t0, "clink", -8, 0.0), (t0 + 0.02, "ding", -19, 0.0)]
    else:
        out += [(t0 + 0.01, "impact", -12, 0.0)]
    if f.get("big"):
        out += [(t0, "revboom", -10, 0.0)]
    out += [(t0 + 0.06, "sparkle", -19, 0.0)]
    return out
# on-screen titles (shot "hud") -> sound when they appear
HUD_SFX = {"counter": [("rise", -12, 0.0), ("ding", -10, 1.6)], "spell": [("shimmer", -13, 0.0)], "versus": [("slam", -10, 0.0)],
           "chapter": [("whoosh", -14, 0.0)], "end": [("slam", -9, 0.0), ("bell", -16, 0.05)],
           "letter": [("whoosh", -14, 0.0), ("ding", -14, 0.3)], "stamp": [("slam", -6, 0.05)]}
# action -> sound when a cast member starts it
DO_SFX = {"shock": [("pop", -13, 0.0)], "cheer": [("pop", -14, 0.0)], "jump": [("boing", -12, 0.05)], "fall": [("womp", -12, 0.0), ("knock", -12, 0.3)],
          "throw": [("whoosh", -12, 0.1)], "kick": [("knock", -10, 0.15)], "float": [("rise", -15, 0.0)], "clap": [("clap", -14, 0.0), ("clap", -14, 0.22), ("clap", -15, 0.44)],
          "angry": [("knock", -15, 0.0)], "cry": [("womp", -15, 0.0)], "scared": [("hit", -14, 0.0)], "facepalm": [("knock", -13, 0.15)]}


# Real recordings (assets/sfx/<name>/*.wav, see pipeline/sfx_library.py) replace the synthesized sound of the same name
# when ITT_SFX_LIB points at the library. Variants rotate, so the same pop never plays twice in a row.
# ITT_SFX_GAIN_DB trims all real sounds (recordings are denser than the synth ones); ITT_SFX_SYNTH="a,b" keeps those synth.
_REAL = {"lib": None, "turn": {}, "cache": {}}


def real(name):
    lib = os.environ.get("ITT_SFX_LIB")
    if not lib or name in os.environ.get("ITT_SFX_SYNTH", "").split(","):
        return None
    if _REAL["lib"] is None:
        try:
            _REAL["lib"] = json.load(open(os.path.join(lib, "library.json"), encoding="utf-8"))
        except Exception:
            _REAL["lib"] = {}
    files = [e["file"] for e in _REAL["lib"].get(name, [])]
    if not files:
        return None
    k = _REAL["turn"].get(name, 0); _REAL["turn"][name] = k + 1
    p = os.path.join(lib, name, files[k % len(files)])
    if p not in _REAL["cache"]:
        x, sr = sf.read(p, dtype="float32", always_2d=True)
        x = x.mean(1)
        if sr != SR:
            x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x).astype(np.float32)
        _REAL["cache"][p] = x * 10 ** (float(os.environ.get("ITT_SFX_GAIN_DB", "-3")) / 20)
    return _REAL["cache"][p]


IMPACTS = []   # hit times of "impact" effects: the whole mix ducks around them (see impact_layer)


def build_sfx(TL, N, shots, find, W, END):
    x = np.zeros((N, 2), np.float32)
    events = []; layered = []; IMPACTS.clear()   # layered: sounds built to sit on top of each other (not thinned)
    put = lambda name, t, g=-10.0, pan=0.0: events.append((t, name, g, pan))
    put("whoosh", 0.05, -14)
    for s in shots:
        wi = s["_wi"]

        def at(ph, nth=0):
            if ph in (None, "start"):
                return s["_start"]
            if isinstance(ph, (int, float)):
                return float(ph)
            j = find(ph, wi, nth or 0)
            return W[j][0] if j >= 0 else None
        if s.get("whoosh"):
            put("whoosh", s["_start"] - 0.12, -12)
        for f in s.get("fx", []):
            t = at(f.get("at"), f.get("nth"))
            if t is None:
                continue
            if f.get("type") == "impact":
                IMPACTS.append(t); continue
            cast_do = {c.get("who"): c.get("do") for c in s.get("cast", []) if isinstance(c, dict)}
            if f.get("type") == "attack":
                lay, ti = attack_layers(f, t, cast_do); layered.extend(lay); IMPACTS.append(ti); continue
            if f.get("type") == "blade":
                layered.extend(blade_layers(f, t, cast_do)); continue
            for name, g, off in FX_SFX.get(f.get("type"), []):
                put(name, t + off, g)
        for h in s.get("hud", []):
            t = at(h.get("at"), h.get("nth"))
            if t is None:
                continue
            for name, g, off in HUD_SFX.get(h.get("type"), []):
                put(name, t + off * (h.get("dur", 1.6) / 1.6 if name == "ding" else 1), g)
        for c in s.get("cast", []):
            if isinstance(c, str):
                continue
            moves = []
            if c.get("to") is not None:
                moves.append((at(c.get("go")) or s["_start"], at(c.get("stop"), c.get("stopNth")) or s["_end"] - 0.12, c.get("move", "walk")))
            for th in c.get("then", []):
                t = at(th.get("at"), th.get("nth"))
                if t is None:
                    continue
                for name, g, off in DO_SFX.get(th.get("do"), []):
                    put(name, t + off, g)
                if th.get("to") is not None:
                    moves.append((t, at(th.get("stop"), th.get("stopNth")) or s["_end"] - 0.12, th.get("move", "walk")))
            if c.get("do") in DO_SFX and s["_start"] > 0:
                for name, g, off in DO_SFX[c["do"]]:
                    put(name, s["_start"] + 0.12 + off, g - 2)
            for a, b, mv in moves:
                step = 0.17 if mv == "run" else 0.42
                k = 0
                while a + k * step < b and k < 40:
                    events.append((a + k * step, "_step", -20 if mv != "run" else -19, 0.0)); k += 1
        cr = s.get("crowd")
        if isinstance(cr, dict) and (cr.get("do") in ("cheer", "clap") or any(th.get("do") in ("cheer", "clap") for th in cr.get("then", []))):
            t = s["_start"] + 0.1
            for th in cr.get("then", []):
                if th.get("do") in ("cheer", "clap"):
                    t = at(th.get("at"), th.get("nth")) or t
            put("crowd", t, -13)
        for e in s.get("sfx", []):
            t = at(e.get("at"), e.get("nth"))
            if t is None or e.get("s") not in SFX:
                continue
            put(e["s"], t + e.get("offset", 0), e.get("gain", -10), e.get("pan", 0))
    # one sound at a time: of two within 0.1 s keep the louder
    events.sort()
    kept = []
    for ev in events:
        if kept and ev[1] != "_step" and kept[-1][1] != "_step" and ev[0] - kept[-1][0] < 0.1:
            if ev[2] > kept[-1][2]:
                kept[-1] = ev
            continue
        kept.append(ev)
    kept += layered
    for t, name, g, pan in kept:
        if t < 0 or t > END:
            continue
        sig = real("step" if name == "_step" else name)
        if sig is None:
            sig = S.steps([0.0], 240, 100) if name == "_step" else SFX[name]()
        S.put(x, sig * 10 ** (g / 20), t, pan=pan)
    return x, len(kept)


# ---------------------------------------------------------------- 4 mix
def lufs_file(path):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1])


def lufs_arr(a):
    p = os.path.join(OUT, "_tmp.wav"); sf.write(p, a, SR, subtype="FLOAT"); r = lufs_file(p); os.remove(p); return r


def limiter(x, ceil_db=-1.5, look_ms=5.0, rel_ms=140.0):
    ceil = 10 ** (ceil_db / 20); B = 24
    pk = np.abs(x).max(1)
    env = np.maximum.reduceat(pk, np.arange(0, len(pk), B))
    g = np.minimum(1.0, ceil / np.maximum(env, 1e-9))
    L = int(look_ms / 0.5)
    hold = np.lib.stride_tricks.sliding_window_view(np.pad(g, (L, L), mode="edge"), 2 * L + 1).min(1)
    a = np.exp(-0.5 / rel_ms); out = hold.tolist(); prev = 1.0
    for i, h in enumerate(out):
        v = min(h, a * prev + (1 - a)); out[i] = v; prev = v
    wdw = np.hanning(2 * L + 1); wdw /= wdw.sum()
    smooth = np.convolve(np.pad(np.array(out), (L, L), mode="edge"), wdw, "valid")
    gain = np.interp(np.arange(len(pk)), (np.arange(len(smooth)) + 0.5) * B, smooth)
    return x * gain[:, None], gain


def impact_duck(N, times, floor_db=-26.0, voice=False):
    """Gain curve around each hit: normal until the hit, then a drop to near silence (the "deaf" moment of an
    impact frame) for ~0.4 s, then everything fades back in over 0.5 s. The voice only dips a little."""
    g = np.ones(N, np.float32); fl = 10 ** ((-6.0 if voice else floor_db) / 20)
    for t in times:
        if not voice:   # dead air right before the hit: everything but the voice cuts out for a breath
            p0, p1 = int(max(0, t - 0.14) * SR), int(max(0, t - 0.01) * SR)
            g[p0:p1] = np.minimum(g[p0:p1], 10 ** (-40 / 20))
        a, b, c = int((t + 0.06) * SR), int((t + 0.8) * SR), int((t + 1.4) * SR)
        if a >= N: continue
        g[a:min(b, N)] = np.minimum(g[a:min(b, N)], fl)
        if b < N: g[b:min(c, N)] = np.minimum(g[b:min(c, N)], np.linspace(fl, 1, c - b)[: min(c, N) - b])
    return g


def impact_layer(N, times):
    """The sounds of the hit itself, never ducked: suck-in, the hit, the boom and the ear ring."""
    x = np.zeros((N, 2), np.float32)
    for t in times:
        S.put(x, S.suck(0.3) * 10 ** (-12 / 20), t - 0.44)
        S.put(x, S.impact() * 10 ** (-2 / 20), t)
        S.put(x, S.blast(1.6) * 10 ** (-6 / 20), t + 0.01)
        S.put(x, S.ring() * 10 ** (-18 / 20), t + 0.08)
    return x


def mix(voice, music, sfx):
    Lv, _ = lufs_arr(voice)
    Lm, _ = lufs_arr(music) if np.abs(music).max() > 0 else (-70.0, 0)   # no music: the platforms add a sound later
    Ls, _ = lufs_arr(sfx) if np.abs(sfx).max() > 0 else (-70.0, 0)
    gm = 10 ** ((Lv - 13.0 - Lm) / 20) if Lm > -69 else 0.0; gs = 10 ** ((Lv - 9.0 - Ls) / 20) if Ls > -69 else 0.0
    H = 480
    rms = np.sqrt(np.convolve((voice ** 2).mean(1), np.ones(H) / H, "same"))
    active = (20 * np.log10(rms + 1e-9) > -45).astype(np.float32)
    blk = 48; act_b = active[::blk]; out = np.empty(len(act_b), np.float32); prev = 0.0
    au, ad = np.exp(-blk / (0.08 * SR)), np.exp(-blk / (0.35 * SR))
    for i, v in enumerate(act_b):
        a = au if v > prev else ad
        prev = a * prev + (1 - a) * v; out[i] = prev
    sc = np.interp(np.arange(len(voice)), np.arange(len(out)) * blk, out).astype(np.float32)
    mixed = voice + music * gm * (10 ** (-4.0 * sc / 20))[:, None] + sfx * gs
    if IMPACTS:   # impact frames: everything drops out after the hit, the hit itself stays on top
        n = len(mixed)
        mixed = voice * impact_duck(n, IMPACTS, voice=True)[:, None] + (mixed - voice) * impact_duck(n, IMPACTS)[:, None] + impact_layer(n, IMPACTS) * gs * 1.6
    if BLASTS:
        n = len(mixed); tt_ = np.arange(n) / SR; g = np.ones(n, np.float32)
        for t in BLASTS:
            g = np.minimum(g, np.where((tt_ > t - 0.2) & (tt_ < t - 0.005), 10 ** (-40 / 20), 1.0))
            post = np.interp(tt_, [t - 0.005, t, t + 1.2, t + 2.2], [1.0, 10 ** (-18 / 20), 10 ** (-18 / 20), 1.0], left=1.0, right=1.0)
            g = np.minimum(g, post.astype(np.float32))
        mixed = voice + (mixed - voice) * g[:, None]
    if COVER[0] is not None and len(COVER[0]) == len(mixed):
        mixed = mixed + COVER[0] * (gs if gs > 0 else 1.0) * 1.5
    gain_db = -14.0 - lufs_arr(mixed)[0]
    for it in range(6):
        lim, curve = limiter(mixed * 10 ** (gain_db / 20))
        li, pk = lufs_arr(lim)
        if abs(li + 14.0) < 0.05:
            break
        gain_db += -14.0 - li
    print(f"mix: {li:.2f} LUFS, true peak {pk:.2f} dBFS (voice {Lv:.1f}, music {Lm:.1f}, effects {Ls:.1f} LUFS before levelling)")
    return lim


def main():
    os.makedirs(OUT, exist_ok=True)
    TL = json.load(open(os.path.join(ROOT, "timeline.json"), encoding="utf-8"))
    if TL.get("fake"):
        raise SystemExit("timeline.json has FAKE timing: make the voice first (tools/voice.py, tools/timeline.py)")
    shots = json.load(open(os.path.join(ROOT, "shots.json"), encoding="utf-8"))
    shots = shots.get("shots", shots) if isinstance(shots, dict) else shots
    END = TL["END"]; N = int(END * SR) + SR // 2
    W = TL["words"]; toks = [norm(w[2]) for w in W]

    def find(ph, frm=0, nth=0):
        p = [norm(x) for x in str(ph).split() if norm(x)]
        hit = 0
        for i in range(max(0, frm), len(toks) - len(p) + 1):
            if toks[i:i + len(p)] == p:
                if hit == nth:
                    return i
                hit += 1
        return -1
    cur = 0
    for i, s in enumerate(shots):
        at = s.get("at", 0 if i == 0 else None)
        if isinstance(at, (int, float)) or at is None:
            s["_wi"], s["_start"] = 0, float(at or 0)
        else:
            j = find(at, cur, s.get("nth", 0)); s["_wi"] = cur = max(0, j)
            s["_start"] = 0.0 if i == 0 else W[cur][0] - s.get("lead", 0.1) + s.get("shift", 0)
    for i, s in enumerate(shots):
        s["_end"] = shots[i + 1]["_start"] if i + 1 < len(shots) else END
    story = json.load(open(os.path.join(ROOT, "story.json"), encoding="utf-8"))
    VOICE_FX.update({k: v.get("fx") for k, v in (story.get("voices") or {}).items() if isinstance(v, dict) and v.get("fx")})
    v = build_voice(TL, N)
    for c in TL.get("covers", []):   # the covered word is never heard: the voice drops out under the sound
        i0, i1 = int(max(0, c["s"] - 0.03) * SR), int(min(END, c["e"] + 0.07) * SR); f = int(0.012 * SR)
        g = np.ones(N, np.float32); g[i0:i1] = 0.0
        g[max(0, i0 - f):i0] = np.linspace(1, 0, i0 - max(0, i0 - f)); g[i1:i1 + f] = np.linspace(0, 1, len(g[i1:i1 + f]))
        v *= g[:, None]
    sf.write(os.path.join(OUT, "voice.wav"), v, SR, subtype="FLOAT")
    if story.get("music") == "none":  # music added later (viral sounds on Instagram / YouTube mix)
        m, secs = np.zeros((N, 2), np.float32), []
    elif story.get("music") == "moods":  # the kit's original score that follows each paragraph's mood
        m, secs = build_music(TL, N, END)
    else:
        m, secs = build_music_theme(TL, N, END, story)
    sf.write(os.path.join(OUT, "music.wav"), m, SR, subtype="FLOAT")
    x, n = build_sfx(TL, N, shots, find, W, END)
    COVER[0] = np.zeros((N, 2), np.float32); BLASTS.clear()
    for c in TL.get("covers", []):
        cut = min([sh["_start"] for sh in shots if sh.get("_start", 0) > c["s"]] or [c["e"]])
        for name, g, off, *anc in COVER_SFX.get(c.get("sfx"), COVER_SFX["explosion"]):
            base = {"e": c["e"], "cut": cut}.get(anc[0] if anc else "", c["s"])
            S.put(COVER[0], SFX[name]() * 10 ** ((g - 10) / 20), max(0.0, base + off)); n += 1
            if name == "explosion": BLASTS.append(round(max(0.0, base + off), 3))
    sf.write(os.path.join(OUT, "sfx.wav"), x, SR, subtype="FLOAT")
    print("music:", ", ".join(f"{a:.1f}-{b:.1f} {name}" for name, a, b in secs))
    print(f"effects: {n} sounds")
    out = mix(v, m, x)
    json.dump({"impacts": IMPACTS + BLASTS}, open(os.path.join(OUT, "impacts.json"), "w"))   # the platform music ducks there too
    sf.write(os.path.join(OUT, "mix.wav"), out[: int(END * SR)], SR, subtype="PCM_24")
    print("wrote audio/mix.wav", round(END, 2), "s. Next: render, then python tools/finish.py")


if __name__ == "__main__":
    main()
