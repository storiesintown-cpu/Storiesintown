"""YouTube banner 2560x1440 for Stories-In-Town (safe area 1546x423 in the centre)."""
import math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine.render as R
K = 2                                   # supersampling
BW, BH = 2560, 1440
R.W, R.H = BW * K, BH * K
R.FOCAL = (R.H / 2) / math.tan(math.radians(30) / 2)
env = R.Env("day", "clear", "street")
sky = np.zeros((R.H, R.W, 3), np.uint8)
for y in range(R.H):
    t = y / R.H; sky[y] = (np.array([80, 165, 245]) * (1 - t) + np.array([200, 232, 255]) * t).astype(np.uint8)
env.sky = Image.fromarray(sky)
cam = R.Camera((0.0, 3.9, 48.0), (0.0, 3.1, 0))
static = R.build_static(11, "street", False)
img = env.sky.copy(); dr = ImageDraw.Draw(img)
R.draw_ground(dr, env, cam)
R.quad(dr, env, cam, -400, 400, 8.8, 80, 0.012, "#d9cbb4")          # plaza instead of empty grass
for zz in range(12, 46, 6):
    R.quad(dr, env, cam, -400, 400, zz, zz + 0.25, 0.015, "#c4b59c")  # paving lines
props = []
for x in range(-60, 61, 12):
    for zz in (19.0, 31.0):
        xx = x + (6 if zz > 25 else 0)
        props.append(R.Box(R.T(xx, 0.7, zz), (3.2, 1.4, 1.6), "#9c6644"))
        props.append(R.Box(R.T(xx, 1.6, zz), (2.8, 0.6, 1.2), ["#ff70a6", "#ffd166", "#f77f00", "#9d4edd"][(x // 12 + int(zz)) % 4]))
        props.append(R.Box(R.T(xx, 1.35, zz), (3.0, 0.3, 1.4), "#52b788"))
R.draw_boxes(dr, env, cam, static + props)
img = img.filter(ImageFilter.GaussianBlur(3 * K))
dr = ImageDraw.Draw(img)
cast = (R.character(4.9, -0.5, -0.3, 0.4, "grandma", "idle", "smug") +
        R.character(11.4, -0.5, -0.45, 1.1, "cop", "idle", "neutral") +
        R.character(13.4, 2.2, -0.7, 0.0, "dog", "idle") +
        R.character(8.1, 1.6, -0.25, 0.15, "me", "wave", "smug"))
R.draw_boxes(dr, env, cam, cast)
img = img.resize((BW, BH), Image.LANCZOS)
# darken left side slightly so the title pops
grad = Image.linear_gradient("L").rotate(90).resize((BW, BH))
img = Image.composite(img, Image.new("RGB", (BW, BH), (20, 40, 80)), grad.point(lambda v: 150 + v * 105 // 255))
dr = ImageDraw.Draw(img)
font_path = subprocess.run(["fc-match", "-f", "%{file}", "Anton"], capture_output=True, text=True).stdout.strip()
big = ImageFont.truetype(font_path, 150); mid = ImageFont.truetype(font_path, 50)
x0, y0 = 548, 548
dr.text((x0, y0), "STORIES", font=big, fill="white", stroke_width=10, stroke_fill=(17, 24, 39))
w = dr.textlength("STORIES ", font=big)
dr.text((x0 + w, y0), "IN TOWN", font=big, fill=(247, 127, 0), stroke_width=10, stroke_fill=(17, 24, 39))
dr.text((x0 + 6, y0 + 200), "A NEW TOWN RULE EVERY DAY", font=mid, fill="white", stroke_width=5, stroke_fill=(17, 24, 39))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "banner_youtube.png")
img.save(out)
# preview with the mobile safe area marked
pv = img.copy(); d2 = ImageDraw.Draw(pv)
sx, sy = (BW - 1546) // 2, (BH - 423) // 2
d2.rectangle([sx, sy, sx + 1546, sy + 423], outline=(255, 0, 80), width=6)
pv.resize((1280, 720)).save("/tmp/banner_preview.png")
print(out)
