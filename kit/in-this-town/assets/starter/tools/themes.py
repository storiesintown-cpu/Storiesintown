"""The channel's music library: 3 families x (1 main theme + 2 alternates) = 9 tracks.

Every main theme carries the HERO MOTIF (five notes: da-da-DAA da-da), so the channel's fixed narrator gets a sound
people remember. The alternates share the family's feel and keep the mains from getting old.

  tense : anxious, hammering, repetitive (scary stories, stories that must feel like they need to end)
  calm  : soft, ambient, airy (serene stories with a happy ending)
  fun   : bouncy and playful (comedy, chaos with a laugh)

story.json may set "music": "tense" | "calm" | "fun" (family; the track is picked from the story id: main about half the
time, each alternate a quarter) or a track name ("tense_main", "calm_alt2", ...). Without it the family comes from the
paragraph moods.
"""
import hashlib
import numpy as np
import snd as S

SR = S.SR


def square(m, d, decay=5.0):
    t = S.tt(d)
    return (np.sign(np.sin(2 * np.pi * S.mtof(m) * t)) * np.exp(-t * decay)).astype(np.float32)


HERO = [(0, 0), (0.5, 1), (1, 2), (2, 3), (2.5, 4)]          # (beat, motif index)
MINOR, MAJOR = [0, 3, 7, 5, 3], [0, 4, 7, 5, 4]


def hero(buf, t0, t1, beat, root, scale, voice, gain, every_bars=4, start_bar=1, pan=0.1):
    """The hero motif every few bars."""
    bar = 4 * beat
    k = start_bar
    while t0 + k * bar < t1 - 1.0:
        bs = t0 + k * bar
        for b, i in HERO:
            n = root + scale[i]
            d = beat * (1.4 if i == 2 else 0.45)
            S.put(buf, voice(n, d) * gain, bs + b * beat, pan=pan)
        k += every_bars


def loop(t0, t1, beat, fn, sub=2):
    """Calls fn(i, t) on every 1/sub beat."""
    i, t = 0, t0
    while t < t1 - 0.03:
        fn(i, t)
        i += 1
        t = t0 + i * beat / sub


# ------------------------------------------------------------------ tense
def tense_main(buf, t0, t1):
    """The channel's first sound: square bass hammering A-Bb-A-G#, kick and hats (from the first episode), hero motif on top."""
    beat = 60 / 120
    roots = [33, 34, 33, 32]
    def f(i, t):
        if i % 2 == 0: S.put(buf, S.kick(0.25, 145, 55) * 0.55, t)
        S.put(buf, S.hat() * 0.09, t, pan=0.3)
        S.put(buf, square(roots[(i // 8) % 4] + 12, beat * 0.45) * 0.07, t)
        if i % 8 == 4: S.put(buf, S.snare() * 0.08, t, pan=-0.1)
    loop(t0, t1, beat, f)
    hero(buf, t0, t1, beat, 69, MINOR, lambda n, d: S.pluck(n, d + 0.2, 0.6), 0.18)


def tense_alt1(buf, t0, t1):
    """The clock: ticking sixteenths, low tom ostinato, dark drone."""
    beat = 60 / 128
    S.put(buf, S.pad([38, 45, 50], t1 - t0 + 0.5, 1.0, 0.8, 500) * 0.22, t0)
    def f(i, t):
        S.put(buf, S.tick(i % 4 == 0) * (0.16 if i % 4 == 0 else 0.08), t, pan=0.35)
        if i % 4 == 0: S.put(buf, S.tom([38, 38, 41, 37][(i // 16) % 4], 0.3) * 0.25, t, pan=-0.2)
        if i % 8 == 0: S.put(buf, S.kick() * 0.3, t)
        if i % 32 == 28: S.put(buf, S.rise(0.9, 200, 2500) * 0.05, t)
    loop(t0, t1, beat, f, sub=4)


def tense_alt2(buf, t0, t1):
    """The heartbeat: double kick, semitone pluck ostinato, dissonant pad."""
    beat = 60 / 100
    bar = 4 * beat
    b = 0
    while t0 + b * bar < t1 - 0.05:
        bs = t0 + b * bar
        S.put(buf, S.pad([45, 46, 52] if b % 2 == 0 else [44, 45, 51], min(bar, t1 - bs) + 0.3, 0.3, 0.4, 600) * 0.2, bs)
        for k in (0, 2):
            if bs + k * beat < t1 - 0.1:
                S.put(buf, S.kick(0.28, 80, 40) * 0.45, bs + k * beat); S.put(buf, S.kick(0.24, 80, 40) * 0.3, bs + k * beat + 0.24)
        for k, n in enumerate([57, 58, 57, 58, 57, 58, 60, 58]):
            if bs + k * beat / 2 < t1 - 0.05:
                S.put(buf, S.pluck(n, 0.25, 0.5) * 0.14, bs + k * beat / 2, pan=0.25)
        b += 1


# ------------------------------------------------------------------ calm
def calm_main(buf, t0, t1):
    """Breeze: long warm pads F-C-Dm-Bb, a soft mallet arpeggio, the hero motif on glockenspiel."""
    beat = 60 / 84
    bar = 4 * beat
    chords = [[53, 57, 60, 65], [48, 52, 55, 64], [50, 53, 57, 62], [46, 50, 53, 62]]
    b = 0
    while t0 + b * bar < t1 - 0.05:
        bs = t0 + b * bar; ch = chords[b % 4]
        S.put(buf, S.pad(ch, min(bar, t1 - bs) + 0.8, 0.8, 1.0, 1100) * 0.2, bs)
        S.put(buf, S.bass(ch[0] - 12, 1.2) * 0.12, bs)
        for k, p in enumerate([0, 2, 3, 2, 1, 2, 3, 2]):
            if bs + k * beat / 2 < t1 - 0.05:
                S.put(buf, S.mallet(ch[p] + 12, 0.8, 0.6) * 0.07, bs + k * beat / 2, pan=-0.3 + 0.6 * (k % 2))
        if b % 2 == 1: S.put(buf, S.shaker() * 0.03, bs + 2.5 * beat, pan=0.4)
        b += 1
    hero(buf, t0, t1, beat, 77, MAJOR, lambda n, d: S.glock(n, d + 0.6), 0.14, every_bars=4, start_bar=2)


def calm_alt1(buf, t0, t1):
    """Glass: an airy drone with sparse glass notes, no drums."""
    S.put(buf, S.pad([52, 59, 64, 71], t1 - t0 + 1.0, 2.0, 1.5, 1500) * 0.2, t0)
    notes = [83, 79, 76, 81, 78, 74, 76, 71]
    t, k = t0 + 0.6, 0
    while t < t1 - 0.5:
        S.put(buf, S.glock(notes[k % 8], 1.6) * 0.09, t, pan=-0.5 + (k % 5) * 0.25)
        t += 1.05 + 0.35 * (k % 3); k += 1


def calm_alt2(buf, t0, t1):
    """Music box: a gentle three-four lullaby with a soft shaker."""
    beat = 60 / 132
    bar = 3 * beat
    chords = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]
    tune = [76, 79, 84, 83, 79, 76, 74, 77, 81, 79, 76, 72]
    b = 0
    while t0 + b * bar < t1 - 0.05:
        bs = t0 + b * bar; ch = chords[(b // 2) % 4]
        S.put(buf, S.bass(ch[0] - 12, 0.9) * 0.09, bs)
        for k in range(3):
            tk = bs + k * beat
            if tk < t1 - 0.05:
                S.put(buf, S.mallet(tune[(b * 3 + k) % 12], 0.9, 1.2) * 0.09, tk, pan=0.15)
                if k: S.put(buf, S.mallet(ch[k] + 12, 0.5, 0.5) * 0.04, tk, pan=-0.3)
        S.put(buf, S.shaker() * 0.025, bs + 1.5 * beat, pan=0.4)
        b += 1


# ------------------------------------------------------------------ fun
def fun_main(buf, t0, t1):
    """Bounce: C-G-Am-F mallets, kick and clap, a whistled hero motif."""
    beat = 60 / 116
    bar = 4 * beat
    chords = [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]]
    b = 0
    while t0 + b * bar < t1 - 0.05:
        bs = t0 + b * bar; ch = chords[b % 4]
        for k, p in enumerate([0, 1, 2, 1, 0, 2, 1, 2]):
            tk = bs + k * beat / 2
            if tk < t1 - 0.03:
                S.put(buf, S.mallet((ch + [ch[0] + 12])[p] + 12, 0.45) * (0.14 if k % 2 == 0 else 0.1), tk, pan=-0.25 + 0.5 * (k % 2))
        for k in range(4):
            tk = bs + k * beat
            if tk < t1 - 0.03:
                if k in (0, 2): S.put(buf, S.kick() * 0.24, tk); S.put(buf, S.bass(ch[0] - 24 + (7 if k == 2 else 0), 0.4) * 0.22, tk)
                else: S.put(buf, S.clap() * 0.09, tk, pan=0.1)
            S.put(buf, S.shaker() * 0.04, tk + beat / 2, pan=0.35)
        b += 1
    hero(buf, t0, t1, beat, 72, MAJOR, lambda n, d: S.whistle(n, d), 0.11, every_bars=4, start_bar=1)


def fun_alt1(buf, t0, t1):
    """Skip: staccato plucks and claps, faster, light."""
    beat = 60 / 126
    prog = [[65, 69, 72], [60, 64, 67], [62, 65, 69], [58, 62, 65]]
    def f(i, t):
        ch = prog[(i // 8) % 4]
        S.put(buf, S.pluck([ch[0], ch[2], ch[1], ch[2]][i % 4] + 12, 0.2, 0.7) * 0.13, t, pan=-0.2 + 0.4 * (i % 2))
        if i % 2 == 0: S.put(buf, S.bass(ch[0] - 24 + (0 if i % 4 == 0 else 7), 0.25) * 0.18, t)
        if i % 4 == 0: S.put(buf, S.kick() * 0.2, t)
        if i % 4 == 2: S.put(buf, S.clap() * 0.08, t, pan=0.15)
    loop(t0, t1, beat, f)


def fun_alt2(buf, t0, t1):
    """Toy box: a sneaky bass walk, glockenspiel answers, little boings."""
    beat = 60 / 108
    walk = [45, 48, 52, 48, 47, 50, 53, 50]
    def f(i, t):
        S.put(buf, S.pluck(walk[i % 8] + 12, 0.3, 0.4) * 0.2, t, pan=-0.2)
        if i % 4 == 3: S.put(buf, S.glock([76, 79, 81, 79][(i // 4) % 4], 0.5) * 0.09, t, pan=0.4)
        if i % 8 == 0: S.put(buf, S.kick(0.25, 90, 45) * 0.16, t)
        if i % 32 == 30: S.put(buf, S.boing(0.3) * 0.05, t, pan=0.3)
    loop(t0, t1, beat, f)


TRACKS = {n: f for n, f in globals().items() if n.split("_")[0] in ("tense", "calm", "fun") and callable(f)}
FAMILY_OF_MOOD = {"trouble": "tense", "chaos": "tense", "night": "tense", "sneaky": "tense",
                  "wonder": "calm", "love": "calm", "hush": "calm", "light": "calm", "flashback": None, "ending": None,
                  "playful": "fun"}


def pick(story, sid=""):
    """Track name for a story: its "music" field, else the family its moods lean to; main ~50%, alternates ~25% each."""
    m = story.get("music")
    if m in TRACKS:
        return m
    fam = m if m in ("tense", "calm", "fun") else None
    if not fam:
        votes = {"tense": 0, "calm": 0, "fun": 0.5}
        for p in story.get("paragraphs", []):
            f = FAMILY_OF_MOOD.get(p.get("mood") or "playful")
            if f: votes[f] += 1
        fam = max(votes, key=votes.get)
    h = int(hashlib.md5((sid or story.get("rule", "")).encode()).hexdigest(), 16) % 4
    return f"{fam}_{['main', 'main', 'alt1', 'alt2'][h]}"
