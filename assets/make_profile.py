import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine.render as R
S = 2160
R.W = R.H = S; R.FOCAL = (S/2)/math.tan(math.radians(34)/2)
def grad(top, bot):
    a = np.zeros((S,S,3),np.uint8)
    for y in range(S):
        t=y/S; a[y]=(np.array(top)*(1-t)+np.array(bot)*t).astype(np.uint8)
    return Image.fromarray(a)
def hero_boxes(t=0.0):
    objs = R.character(0, 0, 0.55, t, "me", "wave", "smug")
    base = R.T(0,0,0) @ R.Ry(0.55)
    objs.append(R.Box(base @ R.T(-0.32, 4.86, 0.68), (0.18, 0.07, 0.02), "#ffffff", glow=True))  # shades shine
    return objs
def render(kind):
    if kind == "town":
        env = R.Env("day","clear","street"); env.sky = grad((90,170,245),(190,225,255))
        img = env.sky.copy(); dr = ImageDraw.Draw(img)
        cam = R.Camera((1.5, 3.4, 11.0), (0.45, 3.85, 0))
        static = R.build_static(7, "street", False)
        R.draw_ground(dr, env, cam)
        bg = img.copy(); dr2 = ImageDraw.Draw(bg)
        R.draw_boxes(dr2, env, cam, [b for b in static])
        bg = bg.filter(ImageFilter.GaussianBlur(10))
        dr = ImageDraw.Draw(bg)
        R.draw_boxes(dr, env, cam, hero_boxes(0.15))
        img = bg
    else:
        env = R.Env("day","clear","street")
        img = grad((255,214,102),(255,170,51)) if kind=="orange" else grad((72,202,228),(0,150,199))
        dr = ImageDraw.Draw(img)
        # soft sunburst rays
        cx, cy = S/2, S*0.42
        for i in range(16):
            a0 = i*2*math.pi/16; a1 = a0 + math.pi/16
            pts=[(cx,cy),(cx+3*S*math.cos(a0),cy+3*S*math.sin(a0)),(cx+3*S*math.cos(a1),cy+3*S*math.sin(a1))]
            ov = Image.new("L",(S,S),0); ImageDraw.Draw(ov).polygon(pts, fill=28)
            img = Image.composite(Image.new("RGB",(S,S),(255,255,255)), img, ov)
        dr = ImageDraw.Draw(img)
        cam = R.Camera((1.5, 3.4, 11.0), (0.45, 3.85, 0))
        R.draw_boxes(dr, env, cam, hero_boxes(0.15))
    return img.resize((1080,1080), Image.LANCZOS)
outs = {k: render(k) for k in ("town","teal","orange")}
for k,v in outs.items(): v.save(f"/tmp/avatar_{k}.png")
# preview with circle crop
prev = Image.new("RGB",(3*540+40,560),"white")
for i,(k,v) in enumerate(outs.items()):
    sm = v.resize((540,540)); m = Image.new("L",(540,540),0); ImageDraw.Draw(m).ellipse((0,0,539,539),fill=255)
    prev.paste(sm,(i*560+10,10),m)
prev.save("/tmp/avatar_preview.png")
