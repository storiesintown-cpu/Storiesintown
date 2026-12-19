"""Render comparison on one story (run by .github/workflows/render-compare.yml).

Three moments of the story, each rendered three ways and put side by side:
  A  the approved Three.js look            B  Three.js + TOWN_FX (supersampling, ambient occlusion, bloom, finer shadows)
  C  Blender EEVEE on the same exported 3D scene (bounced light, soft contact shadows, fog, bloom)
Sends one sheet per moment to Telegram, with the time per frame and what a whole video would take.

  python -m pipeline.render_compare S0000 [--part 1] [--moments 3] [--engine EEVEE|CYCLES]
"""
import argparse, json, os, re, shutil, subprocess, sys, time
import requests
from PIL import Image, ImageDraw, ImageFont
from . import common as C, kit_render as K

BLENDER = os.environ.get("BLENDER", "blender")


def moments(proj, n):
    shots = json.load(open(os.path.join(proj, "shots_times.json"), encoding="utf-8"))
    data = json.load(open(os.path.join(proj, "shots.json"), encoding="utf-8"))
    # prefer longer shots with people in them, spread over the story
    pick = [t for t, s in zip(shots, data) if s.get("cast") and t["end"] - t["start"] > 0.8] or shots
    idx = [round((i + 0.5) * len(pick) / n - 0.5) for i in range(n)]
    return [round((pick[i]["start"] + pick[i]["end"]) / 2, 2) for i in idx]


def film_grade(png, info):
    """The film's vignette and cinema bars (same formula as the post shader) on a Blender still."""
    import numpy as np
    im = np.asarray(Image.open(png).convert("RGB")).astype(np.float32) / 255
    h, w = im.shape[:2]
    y, x = np.mgrid[0:h, 0:w]; u = (x + 0.5) / w - 0.5; v = 1 - (y + 0.5) / h - 0.5
    r = np.sqrt((u * 0.62) ** 2 + v ** 2); t = np.clip((r - 0.18) / (0.62 - 0.18), 0, 1); t = t * t * (3 - 2 * t)
    im *= (1 - info["post"]["vig"] * t)[..., None]
    b = info["post"].get("bars", 0)
    if b > 0: im[: int(round(b * h))] = 0; im[h - int(round(b * h)):] = 0
    Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8")).save(png)


def sheet(paths, labels, out):
    ims = [Image.open(p).convert("RGB").resize((540, 960)) for p in paths]
    W = 540 * len(ims) + 10 * (len(ims) - 1)
    S = Image.new("RGB", (W, 1030), "#111")
    d = ImageDraw.Draw(S)
    try: font = ImageFont.truetype(os.path.expanduser("~/.fonts/Anton-Regular.ttf"), 34)
    except Exception: font = ImageFont.load_default()
    for i, (im, lab) in enumerate(zip(ims, labels)):
        x = i * 550; S.paste(im, (x, 70)); d.text((x + 14, 14), lab, fill="#ffd24a", font=font)
    S.save(out, quality=90)


def tg_photo(path, caption):
    tok, chat = os.environ["TELEGRAM_BOT_TOKEN"].strip(), os.environ["TELEGRAM_CHAT_ID"].strip()
    with open(path, "rb") as f:
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendDocument", files={"document": f}, timeout=300,
                          data={"chat_id": chat, "caption": caption[:1024]})
    print("telegram:", r.status_code, r.text[:120])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story"); ap.add_argument("--part", type=int, default=1)
    ap.add_argument("--moments", type=int, default=3); ap.add_argument("--engine", default="EEVEE")
    a = ap.parse_args()
    d = json.load(open(os.path.join(C.DATA, "stories", f"{a.story}.json"), encoding="utf-8"))
    part = d["parts"][a.part - 1]
    proj = os.path.join(C.OUT, f"proj_cmp_{a.story}")
    K.prepare(part, proj, fake=True)
    times = moments(proj, a.moments)
    end = json.load(open(os.path.join(proj, "shots_times.json"), encoding="utf-8"))[-1]["end"]
    print("moments:", times, "film length", end)
    subprocess.run(["npm", "i", "--no-save", "--no-audit", "--no-fund", "puppeteer@24", "three@0.159.0"], cwd=proj, check=True)
    subprocess.run(["node", "tools/compare.mjs", "--times", ",".join(map(str, times)), "--out", "cmp"], cwd=proj, check=True, timeout=3600)
    tb = json.load(open(os.path.join(proj, "cmp", "timing_browser.json")))
    frames = end * C.config().get("kit", {}).get("fps", 30)
    title = (part.get("story") or {}).get("title") or a.story
    for i, t in enumerate(times):
        png = os.path.join(proj, "cmp", f"C_{i}.png")
        cmd = ["xvfb-run", "-a", BLENDER, "-b", "--factory-startup", "-P", "tools/blender_still.py", "--",
               f"cmp/C_{i}.glb", f"cmp/C_{i}.json", f"cmp/C_{i}.png", a.engine, "64"]
        t0 = time.time(); r = subprocess.run(cmd, cwd=proj, capture_output=True, text=True, timeout=3600)
        out = r.stdout + r.stderr
        m = re.search(r"RENDER_SECONDS=([\d.]+) ENGINE=(\S+)", out)
        print(out[-2500:])
        if not os.path.exists(png):
            Image.new("RGB", (1080, 1920), "#300").save(png)
        else:
            film_grade(png, json.load(open(os.path.join(proj, "cmp", f"C_{i}.json"))))
        sec = float(m.group(1)) if m else time.time() - t0
        eng = m.group(2) if m else "Blender (errore)"
        cap = (f"🎬 {title} · momento {i + 1}/{len(times)} ({t:.1f}s)\n"
               f"A attuale: {tb[f'A_{i}']:.1f}s/frame · B potenziato: {tb[f'B_{i}']:.1f}s/frame · C {eng}: {sec:.0f}s/frame\n"
               f"Video intero ({frames:.0f} frame): A ≈{frames * tb[f'A_{i}'] / 60:.0f} min · B ≈{frames * tb[f'B_{i}'] / 60:.0f} min · "
               f"C ≈{frames * sec / 3600:.1f} h su 1 server, ≈{frames * sec / 36000:.1f} h su 10 in parallelo, ≈{frames * sec / 72000:.1f} h su 20")
        out_jpg = os.path.join(proj, "cmp", f"sheet_{i}.jpg")
        sheet([os.path.join(proj, "cmp", f"{x}_{i}.png") for x in "ABC"], ["A · ATTUALE", "B · THREE.JS +", f"C · BLENDER"], out_jpg)
        print(cap)
        if os.environ.get("TELEGRAM_BOT_TOKEN"):
            tg_photo(out_jpg, cap)
    shutil.copytree(os.path.join(proj, "cmp"), os.path.join(C.OUT, "cmp"), dirs_exist_ok=True)


if __name__ == "__main__":
    main()
