"""In This Town - blocky story video engine (v2).

Renders a story-part JSON into a vertical 1080x1920 MP4 of at least ~62 seconds:
hook -> (recap for parts 2+) -> beats -> end card. Pure Python (numpy + Pillow),
voice via Piper (if installed) or ffmpeg's flite, subtitles via libass, encode via ffmpeg.

Usage: python -m engine.render <part.json> <out.mp4> [--prev prev1.json prev2.json] [--seed N]
"""
import argparse, json, math, os, shutil, subprocess, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw

W, H, FPS = 540, 960, 24
FOV = math.radians(52)
FOCAL = (H / 2) / math.tan(FOV / 2)
NEAR = 0.3
MIN_TOTAL = 62.0          # TikTok Creator Rewards pays only videos longer than 1 minute
END_CARD = 2.6

# ======================= math / raster =======================
def T(x, y, z):
    m = np.eye(4); m[:3, 3] = [x, y, z]; return m
def S(x, y, z):
    return np.diag([x, y, z, 1.0])
def Ry(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4)
    m[0, 0] = c; m[0, 2] = s; m[2, 0] = -s; m[2, 2] = c; return m
def Rx(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4)
    m[1, 1] = c; m[1, 2] = -s; m[2, 1] = s; m[2, 2] = c; return m
def Rz(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4)
    m[0, 0] = c; m[0, 1] = -s; m[1, 0] = s; m[1, 1] = c; return m

CUBE = np.array([[x, y, z, 1.0] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])
FACES = [((4, 6, 7, 5), (1, 0, 0)), ((0, 1, 3, 2), (-1, 0, 0)),
         ((2, 6, 7, 3), (0, 1, 0)), ((0, 4, 5, 1), (0, -1, 0)),
         ((1, 5, 7, 3), (0, 0, 1)), ((0, 4, 6, 2), (0, 0, -1))]

def rgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)

class Box:
    __slots__ = ("M", "col", "rad", "glow")
    def __init__(self, parent, size, col, glow=False):
        self.M = parent @ S(*size)
        self.col = rgb(col) if isinstance(col, str) else np.asarray(col, float)
        self.rad = 0.5 * math.sqrt(size[0] ** 2 + size[1] ** 2 + size[2] ** 2)
        self.glow = glow

class Camera:
    def __init__(self, pos, target):
        self.pos = np.array(pos, float)
        f = np.array(target, float) - self.pos; f /= np.linalg.norm(f)
        r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r)
        self.R = np.stack([r, np.cross(r, f), f])
    def to_cam(self, p):
        return (p - self.pos) @ self.R.T

def clip_near(poly):
    out, n = [], len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ain, bin_ = a[2] >= NEAR, b[2] >= NEAR
        if ain: out.append(a)
        if ain != bin_:
            out.append(a + (NEAR - a[2]) / (b[2] - a[2]) * (b - a))
    return out

def project(poly):
    return [(W / 2 + FOCAL * p[0] / p[2], H / 2 - FOCAL * p[1] / p[2]) for p in poly]

class Env:
    """Lighting / sky for a setting."""
    SKIES = {"day": ((110, 180, 245), (200, 230, 255), 1.0),
             "sunset": ((70, 60, 140), (255, 160, 110), 0.85),
             "night": ((12, 18, 52), (48, 60, 110), 0.64)}
    def __init__(self, time="day", weather="clear", location="street"):
        self.time = time if time in self.SKIES else "day"
        self.weather = weather; self.location = location
        top, bot, self.light = self.SKIES[self.time]
        if weather in ("rain", "snow"):
            top = tuple(int(c * 0.6 + 90) for c in top); bot = tuple(int(c * 0.6 + 80) for c in bot)
            self.light *= 0.85
        sky = np.zeros((H, W, 3), np.uint8)
        for y in range(H):
            t = y / H; sky[y] = (np.array(top) * (1 - t) + np.array(bot) * t).astype(np.uint8)
        self.sky = Image.fromarray(sky)
        L = np.array([-0.45, 1.0, 0.65]); self.L = L / np.linalg.norm(L)

def draw_poly(dr, env, cam_pts, col, outline=True, glow=False):
    pts = clip_near(cam_pts)
    if len(pts) < 3: return
    k = 1.0 if glow else env.light
    c = tuple(int(v) for v in np.clip(col * k, 0, 255))
    dr.polygon(project(pts), fill=c, outline=tuple(int(v * 0.55) for v in c) if outline else None)

def draw_boxes(dr, env, cam, boxes):
    items = []
    for b in boxes:
        cc = cam.to_cam(b.M[:3, 3])
        if cc[2] < -b.rad: continue
        if cc[2] > 0.1 and ((abs(cc[0]) - b.rad) / cc[2] * FOCAL > W * 0.75 or
                            (abs(cc[1]) - b.rad) / cc[2] * FOCAL > H * 0.75): continue
        items.append((cc[2], id(b), b))
    items.sort(key=lambda t: -t[0])
    for _, _, b in items:
        V = (b.M @ CUBE.T).T[:, :3]; Vc = cam.to_cam(V); R3 = b.M[:3, :3]
        for idx, n in FACES:
            nw = R3 @ np.array(n, float); nw /= np.linalg.norm(nw)
            if np.dot(nw, cam.pos - V[list(idx)].mean(0)) <= 0: continue
            shade = 0.62 + 0.38 * max(0.0, float(np.dot(nw, env.L)))
            if n[1] == 1: shade = min(1.08, shade + 0.06)
            draw_poly(dr, env, [Vc[i] for i in idx], b.col * shade, glow=b.glow)

def quad(dr, env, cam, x0, x1, z0, z1, y, col):
    pts = [np.array(p, float) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]
    draw_poly(dr, env, [cam.to_cam(p) for p in pts], rgb(col), outline=False)

# ======================= world =======================
PASTEL = ["#f2a65a", "#8ecae6", "#e5989b", "#b5e48c", "#ffd166", "#cdb4db", "#90be6d", "#f4978e", "#a8dadc"]

def build_static(seed, location, night):
    rng = np.random.default_rng(seed)
    out = []
    win_col = lambda: "#ffd166" if (night and rng.random() < 0.55) else "#3d5a80"
    if location == "park":
        for x in np.arange(-200, 201, 9):
            for z in (-9, -15, 9.5):
                if rng.random() < 0.7:
                    h = rng.uniform(2, 3.5)
                    out.append(Box(T(x + rng.uniform(-2, 2), h / 2, z), (0.8, h, 0.8), "#7f5539"))
                    out.append(Box(T(x, h + 1.2, z), (3.2, 2.6, 3.2), ["#52b788", "#40916c", "#74c69d"][int(rng.integers(3))]))
        for x in np.arange(-195, 196, 26):
            out.append(Box(T(x, 0.5, -6.2), (3.2, 0.3, 1.0), "#9c6644"))
            out.append(Box(T(x, 1.1, -6.7), (3.2, 1.0, 0.2), "#9c6644"))
        out.append(Box(T(0, 0.6, -14), (6, 1.2, 6), "#adb5bd"))
        out.append(Box(T(0, 1.3, -14), (5, 0.3, 5), "#4cc9f0"))
        out.append(Box(T(0, 2.2, -14), (0.8, 2.6, 0.8), "#adb5bd"))
        return out
    for i, x in enumerate(np.arange(-220, 221, 11.5)):
        h = float(rng.uniform(11, 24)); col = PASTEL[int(rng.integers(len(PASTEL)))]
        out.append(Box(T(x, h / 2, -12.5), (10.4, h, 9), col))
        out.append(Box(T(x, h + 0.3, -12.5), (10.8, 0.6, 9.4), "#6c757d"))
        for r in range(int((h - 3) // 3.4)):
            for cx in (-3, 0, 3):
                wc = win_col()
                out.append(Box(T(x + cx, 3.6 + r * 3.4, -8.0), (1.7, 2.0, 0.12), wc, glow=(wc == "#ffd166")))
        out.append(Box(T(x - 1.2, 1.3, -8.0), (1.8, 2.6, 0.14), "#5c3d2e"))
        if rng.random() < 0.3:  # shop awning
            out.append(Box(T(x + 2, 3.0, -7.4), (4.5, 0.3, 1.4), ["#e63946", "#2a9d8f", "#f4a261"][int(rng.integers(3))]))
    for x in np.arange(-210, 211, 15):
        out.append(Box(T(x + 7.5, 1.2, -6.9), (0.7, 2.4, 0.7), "#7f5539"))
        out.append(Box(T(x + 7.5, 3.4, -6.9), (2.6, 2.2, 2.6), "#52b788"))
        out.append(Box(T(x, 3, -6.5), (0.3, 6, 0.3), "#495057"))
        out.append(Box(T(x, 6.1, -6.0), (0.6, 0.35, 1.2), "#ffe066", glow=night))
    return out

def draw_ground(dr, env, cam):
    snow = env.weather == "snow"
    quad(dr, env, cam, -400, 400, -60, 80, 0, "#e9f5f9" if snow else ("#7cc46a" if env.location != "park" else "#6fbf5c"))
    if env.location == "park":
        quad(dr, env, cam, -400, 400, -5, 5, 0.02, "#d4a373" if not snow else "#f1f1f1")
        return
    quad(dr, env, cam, -400, 400, -8, 8.8, 0.01, "#c9c9c9")
    quad(dr, env, cam, -400, 400, -5, 5, 0.02, "#4a4e57" if not env.weather == "rain" else "#3b3f47")
    quad(dr, env, cam, -400, 400, 4.6, 4.8, 0.03, "#f1f1f1")
    quad(dr, env, cam, -400, 400, -4.8, -4.6, 0.03, "#f1f1f1")
    x0 = math.floor((cam.pos[0] - 90) / 8) * 8
    for x in range(int(x0), int(x0 + 190), 8):
        quad(dr, env, cam, x, x + 4, -0.15, 0.15, 0.03, "#ffd43b")

def draw_weather(dr, env, t):
    if env.weather == "rain":
        rng = np.random.default_rng(int(t * 24) % 997)
        for _ in range(140):
            x, y = rng.uniform(0, W + 60), rng.uniform(0, H)
            dr.line([(x, y), (x - 6, y + 22)], fill=(170, 190, 215), width=1)
    elif env.weather == "snow":
        rng = np.random.default_rng(3)
        for i in range(160):
            x0, y0, sp = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(25, 60)
            x = (x0 + 12 * math.sin(t * 1.3 + i)) % W; y = (y0 + sp * t) % H
            r = 1.5 + (i % 3)
            dr.ellipse([x - r, y - r, x + r, y + r], fill=(250, 250, 255))

# ======================= characters =======================
STYLES = {
    "me":      dict(skin="#f1c27d", shirt="#f77f00", arms="#f77f00", legs="#343a40", extra="shades", voice="male"),
    "mailman": dict(skin="#e0ac69", shirt="#1d4e89", arms="#1d4e89", legs="#1d3557", extra="mail", voice="male2"),
    "grandma": dict(skin="#f1c27d", shirt="#9d4edd", arms="#f1c27d", legs="#5a189a", extra="grandma", voice="female"),
    "jogger":  dict(skin="#c68642", shirt="#e63946", arms="#c68642", legs="#1d3557", extra=None, voice="male2"),
    "chef":    dict(skin="#f1c27d", shirt="#f8f9fa", arms="#f8f9fa", legs="#212529", extra="chef", voice="male2"),
    "kid":     dict(skin="#8d5524", shirt="#2a9d8f", arms="#2a9d8f", legs="#264653", extra=None, voice="male"),
    "biz":     dict(skin="#e0ac69", shirt="#343a40", arms="#343a40", legs="#343a40", extra="tie", voice="male2"),
    "cop":     dict(skin="#c68642", shirt="#14213d", arms="#14213d", legs="#14213d", extra="cop", voice="male2"),
    "doctor":  dict(skin="#f1c27d", shirt="#f8f9fa", arms="#f8f9fa", legs="#90e0ef", extra="doctor", voice="female"),
    "mayor":   dict(skin="#e0ac69", shirt="#212529", arms="#212529", legs="#212529", extra="mayor", voice="male2"),
    "teacher": dict(skin="#8d5524", shirt="#588157", arms="#588157", legs="#3a5a40", extra="glasses", voice="female"),
    "girl":    dict(skin="#f1c27d", shirt="#ff70a6", arms="#f1c27d", legs="#5390d9", extra="ponytail", voice="female"),
    "dog":     dict(voice="male2"),
}
MOVING = {"walk": 3.0, "run": 11.0, "panic": 12.0, "sneak": 2.0, "skate": 9.0}
ACTIONS = ["idle", "talk", "walk", "run", "panic", "sneak", "dance", "jump", "wave", "sleep", "skate"]
EMOTIONS = ["neutral", "shock", "smug", "sad", "angry"]

def face(base, out, style, emotion):
    st = STYLES[style]
    if st["extra"] == "shades":
        out.append(Box(base @ T(0, 4.8, 0.64), (1.1, 0.3, 0.06), "#111111"))
    else:
        big = 1.5 if emotion == "shock" else 1.0
        for ex in (-0.27, 0.27):
            out.append(Box(base @ T(ex, 4.8, 0.64), (0.16 * big, 0.26 * big, 0.05), "#111111"))
            if emotion == "angry":
                out.append(Box(base @ T(ex, 5.02, 0.65) @ Rz(0.5 if ex < 0 else -0.5), (0.34, 0.07, 0.05), "#111111"))
            if emotion == "sad":
                out.append(Box(base @ T(ex, 5.0, 0.65) @ Rz(-0.4 if ex < 0 else 0.4), (0.3, 0.06, 0.05), "#111111"))
        if st["extra"] == "glasses":
            out.append(Box(base @ T(0, 4.8, 0.67), (1.0, 0.06, 0.04), "#6c757d"))
    if emotion == "shock":
        out.append(Box(base @ T(0, 4.32, 0.64), (0.34, 0.3, 0.05), "#3a0d0d"))
    elif emotion == "smug":
        out.append(Box(base @ T(0, 4.36, 0.64), (0.44, 0.08, 0.05), "#111111"))
        out.append(Box(base @ T(0.25, 4.43, 0.64), (0.1, 0.12, 0.05), "#111111"))
        out.append(Box(base @ T(-0.25, 4.43, 0.64), (0.1, 0.12, 0.05), "#111111"))
    elif emotion == "sad":
        out.append(Box(base @ T(0, 4.36, 0.64), (0.44, 0.08, 0.05), "#111111"))
        out.append(Box(base @ T(0.25, 4.3, 0.64), (0.1, 0.12, 0.05), "#111111"))
        out.append(Box(base @ T(-0.25, 4.3, 0.64), (0.1, 0.12, 0.05), "#111111"))
    else:
        out.append(Box(base @ T(0, 4.38, 0.64), (0.5, 0.08, 0.05), "#111111"))

def character(x, z, facing, t, style, action="idle", emotion="neutral", y=0.0):
    if style == "dog":
        return dog(x, z, facing, t, action)
    st = STYLES[style]
    act = action
    speed_phase = {"walk": 5, "run": 9, "panic": 10, "sneak": 3.5, "dance": 6, "jump": 4, "skate": 0}.get(act, 0)
    ph = t * speed_phase
    amp = {"walk": 0.55, "run": 1.05, "panic": 1.1, "sneak": 0.4, "dance": 0.35}.get(act, 0.0)
    bob = abs(math.sin(ph)) * 0.25 * (amp / 0.9) if amp else 0.0
    yy = y + bob
    pre = np.eye(4)
    if act == "jump":
        yy += abs(math.sin(t * 4)) * 1.6
    if act == "sneak":
        yy -= 0.35
    if act == "dance":
        pre = Ry(0.35 * math.sin(t * 6))
    if act == "talk":
        yy += 0.05 * abs(math.sin(t * 9))
    if act == "idle":
        yy += 0.03 * math.sin(t * 2.5)
    base = T(x, yy, z) @ Ry(facing) @ pre
    if act == "sleep":
        base = T(x, 0.55, z) @ Ry(facing) @ Rx(-math.pi / 2) @ T(0, -0.5, 0)
    if act == "skate":
        base = T(x, 0.35, z) @ Ry(facing)
    sw = amp * math.sin(ph)
    out = []
    for side, s in ((-1, sw), (1, -sw)):
        out.append(Box(base @ T(side * 0.5, 2, 0) @ Rx(s) @ T(0, -1, 0), (0.95, 2, 0.95), st["legs"]))
        if act in ("panic", "jump"):
            arm = Rz(side * (2.7 + 0.2 * math.sin(t * 14 + side)))
        elif act == "dance":
            arm = Rz(side * (1.6 + 1.0 * math.sin(t * 6 + (0 if side < 0 else math.pi))))
        elif act == "wave" and side == 1:
            arm = Rz(2.6 + 0.35 * math.sin(t * 10))
        elif act == "skate":
            arm = Rz(side * 1.2)
        else:
            arm = Rx(-s * 0.9)
        out.append(Box(base @ T(side * 1.5, 3.95, 0) @ arm @ T(0, -0.95, 0), (0.95, 1.95, 0.95), st["arms"]))
    out.append(Box(base @ T(0, 3.0, 0), (2, 2, 1), st["shirt"]))
    out.append(Box(base @ T(0, 4.65, 0), (1.25, 1.25, 1.25), st["skin"]))
    face(base, out, style, "neutral" if act == "sleep" else emotion)
    e = st["extra"]
    if act == "skate":
        out.append(Box(T(x, 0.2, z) @ Ry(facing) @ T(0, 0, 0), (1.3, 0.15, 3.0), "#e76f51"))
    if e == "mail":
        out.append(Box(base @ T(0, 5.4, 0), (1.35, 0.35, 1.35), "#1d4e89"))
        out.append(Box(base @ T(0, 5.27, 0.75), (1.0, 0.1, 0.5), "#1d4e89"))
        out.append(Box(base @ T(0, 3.1, 1.0), (1.4, 1.0, 1.0), "#b08968"))
    elif e == "grandma":
        out.append(Box(base @ T(0, 5.35, -0.1), (1.4, 0.4, 1.4), "#dee2e6"))
        out.append(Box(base @ T(0, 5.75, -0.35), (0.7, 0.6, 0.7), "#dee2e6"))
        out.append(Box(base @ T(0, 4.8, 0.67), (1.0, 0.08, 0.04), "#6c757d"))
    elif e == "chef":
        out.append(Box(base @ T(0, 5.7, 0), (1.1, 1.0, 1.1), "#ffffff"))
    elif e == "tie":
        out.append(Box(base @ T(0, 3.2, 0.52), (0.3, 1.5, 0.05), "#d62828"))
    elif e == "cop":
        out.append(Box(base @ T(0, 5.4, 0), (1.4, 0.4, 1.4), "#14213d"))
        out.append(Box(base @ T(0, 5.28, 0.75), (1.1, 0.1, 0.5), "#111111"))
        out.append(Box(base @ T(0.5, 3.5, 0.52), (0.3, 0.35, 0.05), "#ffd166"))
    elif e == "doctor":
        out.append(Box(base @ T(0, 5.4, 0), (1.3, 0.3, 1.3), "#f8f9fa"))
        out.append(Box(base @ T(0, 3.6, 0.53), (0.5, 0.15, 0.05), "#adb5bd"))
    elif e == "mayor":
        out.append(Box(base @ T(0, 5.5, 0), (1.5, 0.12, 1.5), "#111111"))
        out.append(Box(base @ T(0, 6.1, 0), (1.0, 1.2, 1.0), "#111111"))
        out.append(Box(base @ T(0, 3.0, 0.52) @ Rz(0.7), (0.35, 2.6, 0.05), "#e63946"))
    elif e == "ponytail":
        out.append(Box(base @ T(0, 5.35, -0.05), (1.35, 0.35, 1.35), "#6f4518"))
        out.append(Box(base @ T(0, 4.7, -0.85), (0.45, 1.2, 0.45), "#6f4518"))
    return out

def dog(x, z, facing, t, action="run"):
    moving = action in MOVING or action == "run"
    ph = t * (11 if moving else 0)
    base = T(x, abs(math.sin(ph)) * 0.2, z) @ Ry(facing)
    if action == "sleep":
        base = T(x, -0.6, z) @ Ry(facing)
    c, d = "#c08552", "#895737"
    out = [Box(base @ T(0, 1.4, 0), (1.0, 0.9, 2.2), c),
           Box(base @ T(0, 2.0, 1.3), (0.9, 0.9, 0.9), c),
           Box(base @ T(0, 1.8, 1.85), (0.5, 0.4, 0.35), d),
           Box(base @ T(0, 2.0, 2.04), (0.2, 0.15, 0.06), "#111111"),
           Box(base @ T(0, 1.6, -1.2) @ Rx(-0.7 + 0.4 * math.sin(t * 12)) @ T(0, 0.35, 0), (0.2, 0.8, 0.2), d)]
    for ex in (-0.25, 0.25):
        out.append(Box(base @ T(ex, 2.2, 1.76), (0.12, 0.18, 0.04), "#111111"))
        out.append(Box(base @ T(ex * 1.6, 2.55, 1.2), (0.25, 0.4, 0.2), d))
    s = 0.8 * math.sin(ph)
    for lx, lz, k in ((-0.3, 0.8, 1), (0.3, 0.8, -1), (-0.3, -0.8, -1), (0.3, -0.8, 1)):
        out.append(Box(base @ T(lx, 1.0, lz) @ Rx(k * s) @ T(0, -0.5, 0), (0.3, 1.0, 0.3), d))
    return out

def vehicle(kind, x, z, rider=False):
    base = T(x, 0, z)
    if kind == "car":
        out = [Box(base @ T(0, 1.5, 0), (7, 1.8, 3.6), "#4361ee"),
               Box(base @ T(-0.5, 3.0, 0), (4, 1.4, 3.3), "#4361ee"),
               Box(base @ T(-0.5, 3.0, 1.66), (3.4, 1.0, 0.06), "#a8dadc")]
        for wx in (-2.3, 2.3):
            out.append(Box(base @ T(wx, 0.7, 1.7), (1.4, 1.4, 0.5), "#111111"))
        if rider:
            hb = base @ T(-0.5, 3.0, 1.45)
            out.append(Box(hb, (1.0, 1.0, 0.3), "#f1c27d"))
            out.append(Box(hb @ T(0, 0.12, 0.17), (0.9, 0.25, 0.06), "#111111"))
        return out
    out = [Box(base @ T(0, 3.6, 0), (15, 5.4, 4.6), "#d62828"),
           Box(base @ T(0, 6.4, 0), (14.6, 0.3, 4.3), "#f1f1f1")]
    for wx in np.arange(-5.4, 5.5, 2.7):
        out.append(Box(base @ T(wx, 4.4, 2.31), (2.2, 1.7, 0.06), "#a8dadc"))
    out.append(Box(base @ T(7.51, 4.2, 0), (0.06, 2.4, 3.6), "#a8dadc"))
    out.append(Box(base @ T(5.9, 2.6, 2.31), (1.6, 3.6, 0.07), "#264653"))
    for wx in (-4.5, 4.5):
        out.append(Box(base @ T(wx, 0.9, 2.2), (1.9, 1.9, 0.7), "#111111"))
        out.append(Box(base @ T(wx, 0.9, 2.56), (0.8, 0.8, 0.05), "#adb5bd"))
    out.append(Box(base @ T(0, 2.3, 2.31), (14, 0.35, 0.05), "#ffd166"))
    out.append(Box(base @ T(-7.51, 4.3, 0), (0.06, 2.2, 3.4), "#a8dadc"))
    if rider:
        hb = base @ T(-7.75, 4.2, 0) @ Ry(-math.pi / 2)
        out.append(Box(hb, (1.25, 1.25, 0.3), "#f1c27d"))
        out.append(Box(hb @ T(0, 0.15, 0.17), (1.1, 0.3, 0.06), "#111111"))
    return out

def wrap(v, lo=-34, hi=34):
    return (v - lo) % (hi - lo) + lo

CROWD_NAMES = ["jogger", "chef", "kid", "biz", "mailman", "grandma", "girl", "cop", "teacher", "doctor"]

def crowd(t, action="run", cx=0.0, zs=(-6.2, -2.5, 2.5, 6.2), n=10, exclude=()):
    out = []
    names = [c for c in CROWD_NAMES if c not in exclude] or CROWD_NAMES
    sp = MOVING.get(action, 0.0)
    for i in range(n):
        d = 1 if i % 2 == 0 else -1
        z = zs[i % len(zs)] + ((i * 13) % 3) * 0.4
        nm = names[i % len(names)]
        if sp:
            v = sp * (1 + ((i * 37) % 5) * 0.08)
            x = cx + wrap(-30 + i * 7.3 + d * v * t)
            out += character(x, z, d * math.pi / 2, t + i * 0.37, nm, action)
        else:
            x = cx - 22 + i * (44 / max(1, n - 1))
            facing = 0.0 if action != "sleep" else (math.pi / 2 if i % 2 else -math.pi / 2)
            out += character(x, z, facing, t + i * 0.37, nm, action)
    return out

# ======================= shots =======================
def ease(t): return 1 - (1 - min(1, max(0, t))) ** 3

def shot(beat, cast, t, d):
    """Return (camera, objects) for a beat at local time t of duration d."""
    k = beat.get("shot", "wide")
    who = beat.get("who")
    style = lambda key: cast.get(key, key) if isinstance(key, str) else "me"
    act = beat.get("action", "idle")
    emo = beat.get("emotion", "neutral")
    c_act = beat.get("crowd", None)
    if k == "establishing":
        x = -20 + 3 * t
        objs = crowd(t, c_act or "walk", n=10) if c_act != "none" else []
        return Camera((x, 30 - t, 44), (x + 10, 2, -6)), objs
    if k == "wide":
        cam = Camera((0, 12 - t * 0.4, 33 - t * 1.5), (0, 4.2, -2))
        objs = crowd(t, c_act or act, n=12, exclude=[style(who)] if who else ())
        if who:
            objs += character(0, 3.5, 0.0, t, style(who), beat.get("hero_action", "idle"), emo)
        return cam, objs
    if k == "track":
        sp = MOVING.get(act, 3.0)
        x = -6 + sp * t
        st = style(who or "hero")
        if st == "dog":
            return Camera((x + 4, 3.2, 12), (x, 1.8, 1)), dog(x, 1.5, math.pi / 2, t, act)
        objs = character(x, 1.5, math.pi / 2, t, st, act, emo)
        if c_act:
            objs += crowd(t, c_act, cx=x, zs=(-6.0, -3.0), n=6, exclude=[st])
        return Camera((x + 4.5, 6.2, 17), (x, 3.4, 1)), objs
    if k == "closeup":
        st = style(who or "hero")
        cam = Camera((0, 5.6, 14 - 4.5 * ease(t / d)), (0, 4.1 if st != "dog" else 2.0, 0))
        objs = character(0, 3.2, 0.0, t, st, act if act in ("idle", "talk", "dance", "jump", "wave") else "idle", emo)
        if c_act and c_act != "none":
            objs += crowd(t * 1.3, c_act, zs=(-3.5, -1.0), n=8, exclude=[st])
        return cam, objs
    if k == "two":
        a, b = (who if isinstance(who, list) and len(who) == 2 else ["hero", "a"])
        spk = beat.get("speaker", a)
        sa, sb = style(a), style(b)
        cam = Camera((0.8 * math.sin(t * 0.3), 5.4, 15 - 1.5 * ease(t / d)), (0, 3.8, 0))
        objs = character(-2.4, 2.5, math.pi / 2 - 0.35, t, sa, "talk" if spk == a else beat.get("action_a", "idle"),
                         emo if spk == a else beat.get("emotion_other", "neutral"))
        objs += character(2.4, 2.5, -math.pi / 2 + 0.35, t + 1, sb, "talk" if spk == b else beat.get("action_b", "idle"),
                          emo if spk == b else beat.get("emotion_other", "neutral"))
        if c_act and c_act != "none":
            objs += crowd(t, c_act, zs=(-4.0, -1.5), n=6, exclude=[sa, sb])
        return cam, objs
    if k == "hero_vs_crowd":
        st = style(who or "hero")
        cam = Camera((0, 5.6, 16 - 5 * ease(t / d)), (0, 3.9, 0))
        return cam, character(0, 3.2, 0, t, st, beat.get("hero_action", "idle"), emo) + \
            crowd(t * 1.4, c_act or "run", zs=(-3.5, -1.0), n=8, exclude=[st])
    if k == "vehicle":
        kind = beat.get("vehicle", "bus"); mode = beat.get("mode", "arrive")
        st = style(who) if who else None
        if mode == "arrive":
            q = ease(t / (d * 0.9)); bx = -70 + 70 * q
            objs = vehicle(kind, bx - 6.5, 2.4)
            if st: objs += character(0.5, 6.6, -math.pi / 2, t, st, "idle", emo)
            return Camera((9, 5.2, 19), (-7, 3.3, 2)), objs
        if mode == "leave":
            bx = 10.0 * t
            objs = vehicle(kind, bx, 2.4, rider=bool(st))
            if c_act and c_act != "none":
                for i, nm in enumerate(["jogger", "chef", "biz", "grandma", "kid", "mailman"]):
                    rx = bx - 9 - i * 1.6 - t * (0.25 + 0.1 * i)
                    objs += character(rx, (-1.0, 2.6, 0.6, 4.0, -2.8, 1.8)[i], math.pi / 2, t + i, nm, c_act)
            return Camera((bx - 25, 7.5, 3.5), (bx - 6, 3.6, 1.5)), objs
        bx = -40 + 30 * t  # pass
        return Camera((0, 6, 26), (0, 3, 0)), vehicle(kind, bx, 2.4, rider=bool(st)) + crowd(t, c_act or "idle", zs=(-6.0,), n=6)
    # fallback
    return Camera((0, 12, 33), (0, 4, -2)), crowd(t, "walk")

def render_frame(env, static, beat, cast, t, d, tint=None):
    img = env.sky.copy(); dr = ImageDraw.Draw(img)
    cam, objs = shot(beat, cast, t, d)
    draw_ground(dr, env, cam)
    draw_boxes(dr, env, cam, static + objs)
    draw_weather(dr, env, t)
    if tint == "recap":
        a = np.asarray(img).astype(np.float32)
        g = a.mean(axis=2, keepdims=True)
        a = (0.35 * a + 0.65 * g) * np.array([1.08, 0.98, 0.82])
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return img

# ======================= audio =======================
PIPER_VOICES = {"narrator": "en_US-ryan-medium", "male": "en_US-joe-medium", "male2": "en_US-bryce-medium",
                "female": "en_US-amy-medium"}
FLITE_VOICES = {"narrator": "kal16", "male": "rms", "male2": "awb", "female": "slt"}

def tts(text, path, voice="narrator"):
    piper = shutil.which("piper"); vdir = os.environ.get("PIPER_VOICES_DIR", "")
    model = os.path.join(vdir, PIPER_VOICES.get(voice, PIPER_VOICES["narrator"]) + ".onnx")
    raw = path + ".raw.wav"
    if piper and os.path.exists(model):
        subprocess.run([piper, "--model", model, "--output_file", raw, "--length_scale", "1.05"],
                       input=text.encode(), check=True, capture_output=True)
        af = "aresample=44100"
    else:
        safe = text.replace("'", "").replace(":", " ").replace(",", " ,").replace("\\", " ")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"flite=text='{safe}':voice={FLITE_VOICES.get(voice, 'kal16')}", raw], check=True)
        af = "atempo=0.95,aresample=44100"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", af, "-ac", "1", path], check=True)
    os.remove(raw)
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate()

def read_wav(path):
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

MOODS = {"upbeat": (104, [55, 55, 65.4, 49]), "mystery": (84, [55, 51.9, 49, 46.2]),
         "chill": (90, [65.4, 61.7, 55, 49]), "tense": (120, [55, 58.3, 55, 51.9])}

def music(seconds, mood="upbeat", sr=44100):
    bpm, notes = MOODS.get(mood, MOODS["upbeat"])
    n = int(seconds * sr); out = np.zeros(n, np.float32); beat = 60 / bpm
    tt = np.arange(int(0.25 * sr)) / sr
    kick = np.sin(2 * np.pi * (55 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12)
    hl = int(0.05 * sr)
    hat = np.random.default_rng(1).normal(0, 1, hl) * np.exp(-np.arange(hl) / sr * 90)
    i, t = 0, 0.0
    def add(sig, s, g):
        seg = sig[: max(0, min(len(sig), n - s))]; out[s:s + len(seg)] += seg * g
    while t < seconds:
        s = int(t * sr)
        if i % 2 == 0: add(kick, s, 0.8)
        add(hat, s, 0.10)
        f = notes[(i // 8) % 4]; bl = int(beat * sr * 0.45); bt = np.arange(bl) / sr
        add(np.sign(np.sin(2 * np.pi * f * bt)) * np.exp(-bt * 5), s, 0.10)
        if mood in ("mystery", "chill") and i % 4 == 0:
            pl = int(beat * sr * 1.8); pt = np.arange(pl) / sr
            add(np.sin(2 * np.pi * f * 4 * pt) * np.exp(-pt * 1.5), s, 0.06)
        i += 1; t += beat / 2
    return out

# ======================= subtitles =======================
def ass_time(s):
    cs = int(round(max(0, s) * 100)); h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); sec, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{sec:02d}.{cs:02d}"

ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Anton,112,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,8,3,5,60,60,0,1
Style: Char,Anton,112,&H0066E0FF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,8,3,5,60,60,0,1
Style: Tag,Anton,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,2,0,3,10,0,8,60,60,90,1
Style: Big,Anton,150,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,2,0,1,10,4,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def chunk_words(text, max_words=4):
    words = text.split(); chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or w.endswith((".", "!", "?", ",", "...")):
            chunks.append(" ".join(cur)); cur = []
    if cur: chunks.append(" ".join(cur))
    return chunks

def sub_events(start, dur, text, style):
    chunks = chunk_words(text); total = sum(len(c) for c in chunks) or 1
    t = start; ev = []
    for c in chunks:
        d = dur * len(c) / total
        ev.append((t, t + d, style, "{\\pos(540,1260)\\t(0,90,\\fscx110\\fscy110)\\t(90,180,\\fscx100\\fscy100)}" + c.upper()))
        t += d
    return ev

# ======================= main render =======================
def plan_timeline(part, prev_parts, work):
    """Synthesize voice for every line and return segments with durations."""
    cast = part.get("cast", {})
    segs = []
    def voice_for(b):
        v = b.get("voice", "narrator")
        if v == "narrator": return "narrator"
        return STYLES.get(cast.get(v, v), {}).get("voice", "male")
    n = 0
    if part.get("part", 1) > 1 and prev_parts:
        keys = []
        for j, pp in enumerate(prev_parts):
            bs = [b for b in pp["beats"] if b.get("key")] or [pp["beats"][0], pp["beats"][len(pp["beats"]) // 2], pp["beats"][-1]]
            take = bs[-2:] if j == len(prev_parts) - 1 else bs[:1]
            keys += [(b, pp.get("cast", cast), pp.get("setting", {})) for b in take]
        recap_lines = part.get("recap") or ["Previously, in this town..."]
        audio = []
        for line in recap_lines:
            p = os.path.join(work, f"a{n}.wav"); n += 1; audio.append((line, p, tts(line, p, "narrator")))
        rd = max(sum(a[2] for a in audio) + 0.3 * len(audio), 1.8 * len(keys))
        per = rd / max(1, len(keys))
        segs.append({"type": "recap", "beats": keys, "dur": rd + 0.4, "per": per, "audio": audio})
    for b in part["beats"]:
        line = b.get("line", "")
        audio = []
        if line:
            p = os.path.join(work, f"a{n}.wav"); n += 1
            audio.append((line, p, tts(line, p, voice_for(b))))
        need = (audio[0][2] if audio else 0) + 0.45
        segs.append({"type": "beat", "beat": b, "dur": max(b.get("min", 2.0), need), "audio": audio,
                     "style": "Main" if b.get("voice", "narrator") == "narrator" else "Char"})
    pi, pn = part.get("part", 1), part.get("parts", 1)
    if pi < pn:  # series: ask viewers to comment for the next part
        line = part.get("cta_line") or f"Want part {pi + 1}? Comment PART {pi + 1} and I'll post it!"
        p = os.path.join(work, f"a{n}.wav"); n += 1
        d = tts(line, p, "narrator")
        cta = {"shot": "closeup", "who": "hero" if "hero" in cast else next(iter(cast), "hero"),
               "action": "wave", "emotion": "smug", "crowd": "none"}
        segs.append({"type": "beat", "beat": cta, "dur": max(2.6, d + 0.6), "audio": [(line, p, d)],
                     "style": "Main", "cta": True})
    segs.append({"type": "end", "dur": END_CARD, "audio": []})
    total = sum(s["dur"] for s in segs)
    if total < MIN_TOTAL:  # stretch beats (not recap/end) to reach the minimum length
        extra = MIN_TOTAL - total
        beats = [s for s in segs if s["type"] == "beat" and not s.get("cta")]
        for s in beats: s["dur"] += extra / len(beats)
    return segs

def render_part(part, out_path, prev_parts=(), seed=0):
    setting = part.get("setting", {})
    env = Env(setting.get("time", "day"), setting.get("weather", "clear"), setting.get("location", "street"))
    static = build_static(seed + 7, env.location, env.time == "night")
    cast = part.get("cast", {"hero": "me"})
    work = tempfile.mkdtemp(prefix="itt_")
    segs = plan_timeline(part, list(prev_parts), work)
    total = sum(s["dur"] for s in segs)
    sr = 44100
    mix = music(total + 1, part.get("mood", "upbeat"), sr) * 0.5
    events = []
    n_parts, pi = part.get("parts", 1), part.get("part", 1)
    if n_parts > 1:
        events.append((0, total, "Tag", f"PART {pi}/{n_parts}"))
    t0 = 0.0
    for s in segs:
        if s["type"] == "recap":
            events.append((t0, t0 + 1.4, "Big", "{\\pos(540,620)\\fad(80,200)}PREVIOUSLY..."))
            cur = t0 + 0.3
            for line, p, d in s["audio"]:
                a = read_wav(p); i0 = int(cur * sr); mix[i0:i0 + len(a)] += a[: max(0, len(mix) - i0)]
                events += sub_events(cur, d + 0.1, line, "Main"); cur += d + 0.3
        elif s["type"] == "beat":
            cur = t0 + 0.15
            for line, p, d in s["audio"]:
                a = read_wav(p); i0 = int(cur * sr); mix[i0:i0 + len(a)] += a[: max(0, len(mix) - i0)]
                events += sub_events(cur, d + 0.1, line, s["style"])
        else:
            if pi >= n_parts:
                card = part.get("end_card") or "THE END"
                events.append((t0 + 0.1, t0 + s["dur"], "Big", "{\\pos(540,880)\\fad(150,0)}" + card.upper()))
                events.append((t0 + 0.4, t0 + s["dur"], "Main", "{\\pos(540,1100)\\fs70}FOLLOW FOR MORE TOWNS"))
            else:
                events.append((t0 + 0.1, t0 + s["dur"], "Main", "{\\pos(540,760)\\fs80\\fad(150,0)}COMMENT"))
                events.append((t0 + 0.1, t0 + s["dur"], "Big", f"{{\\pos(540,900)\\fad(150,0)\\c&H0066E0FF&}}\"PART {pi + 1}\""))
                events.append((t0 + 0.4, t0 + s["dur"], "Main", "{\\pos(540,1080)\\fs64}FOR THE NEXT PART"))
        t0 += s["dur"]
    mix = mix[: int(total * sr)]
    mix = np.clip(mix / max(1.0, float(np.abs(mix).max()) / 0.95), -1, 1)
    apath = os.path.join(work, "mix.wav")
    with wave.open(apath, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    spath = os.path.join(work, "subs.ass")
    with open(spath, "w") as f:
        f.write(ASS_HEAD)
        for a, b, st, txt in events:
            f.write(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},{st},,0,0,0,,{txt}\n")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", apath, "-vf", f"scale=1080:1920:flags=lanczos,subtitles={spath}",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-maxrate", "2400k", "-bufsize", "4800k",
           "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", "-shortest", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    end_beat = {"shot": "establishing", "crowd": "walk"}
    for s in segs:
        nf = int(round(s["dur"] * FPS))
        for k in range(nf):
            t = k / FPS
            if s["type"] == "recap":
                j = min(len(s["beats"]) - 1, int(t / s["per"])) if s["beats"] else 0
                if s["beats"]:
                    b, c, st = s["beats"][j]
                    img = render_frame(env, static, b, c, (t - j * s["per"]) * 1.5 + 0.5, s["per"] * 1.5, tint="recap")
                else:
                    img = render_frame(env, static, end_beat, cast, t, s["dur"], tint="recap")
            elif s["type"] == "beat":
                img = render_frame(env, static, s["beat"], cast, t, s["dur"])
            else:
                img = render_frame(env, static, end_beat, cast, t, s["dur"])
            proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()
    shutil.rmtree(work, ignore_errors=True)
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg failed")
    return total

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part"); ap.add_argument("out")
    ap.add_argument("--prev", nargs="*", default=[]); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    part = json.load(open(a.part)); prev = [json.load(open(p)) for p in a.prev]
    d = render_part(part, a.out, prev, a.seed)
    print(f"rendered {a.out} ({d:.1f}s)")

if __name__ == "__main__":
    main()
