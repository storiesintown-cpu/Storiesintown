"""Blender plates: photoreal opening shots rendered once, keyed in under the captions of a kit film.

A story part opts in with  "story": {"plate": {"shots": 2, "file": "assets/plates/S0000.mp4"}}  : its first 2 shots are
replaced by the plate. Without the file the film renders as before. Run by .github/workflows/plate.yml:

  python -m pipeline.plate prep S0000              voice + timing, actor exported frame by frame, Poly Haven assets,
                                                   Blender scene built and explosion baked  -> out/plate_job
  python -m pipeline.plate render --chunk 3 --of 20   one slice of the frames (Cycles)     -> out/plate_job/frames
  python -m pipeline.plate assemble S0000          frames -> assets/plates/S0000.mp4 (+ preview to Telegram)
"""
import argparse, glob, json, os, shutil, subprocess, sys
import requests
from . import common as C, kit_render as K

JOB = os.path.join(C.OUT, "plate_job")
BLENDER = os.environ.get("BLENDER", "blender")
BL = os.path.join(C.ROOT, "pipeline", "blender")
PH = "https://api.polyhaven.com"
HDRI_PREF = ["kloofendal_48d_partly_cloudy_puresky", "kloppenheim_06_puresky", "qwantani_puresky"]  # sky only: no land above our mountains
UA = {"User-Agent": "stories-in-town-plate/1.0"}

# Poly Haven CC0 textures: first id that exists wins, else the most downloaded one with these tags
TEX = {"rock": (["rock_face", "rocky_terrain_02", "aerial_rocks_02", "rock_wall_08"], ["rock", "cliff"]),
       "snow": (["snow_02", "snow_field_aerial", "snow_03"], ["snow"]),
       "grass": (["aerial_grass_rock", "rocky_trail", "forrest_ground_01"], ["grass", "ground"])}


def story_part(sid, part=1):
    d = json.load(open(os.path.join(C.DATA, "stories", f"{sid}.json"), encoding="utf-8"))
    return d["parts"][part - 1]


def ph(path):
    r = requests.get(PH + path, headers=UA, timeout=60); r.raise_for_status(); return r.json()


def dl(url, dst):
    with requests.get(url, headers=UA, timeout=600, stream=True) as r:
        r.raise_for_status()
        with open(dst, "wb") as f:
            for c in r.iter_content(1 << 20): f.write(c)
    print("  ", os.path.basename(dst), os.path.getsize(dst) // 1024, "KB")


def assets(dst):
    os.makedirs(dst, exist_ok=True)
    hd = ph("/assets?t=hdris")
    def ok(v, strict):
        c = [x.lower() for x in v.get("categories", [])]; t = [x.lower() for x in v.get("tags", [])] + c
        if not any("mountain" in x for x in t) or "outdoor" not in c: return False
        if any(x in c for x in ("night", "sunrise-sunset", "overcast", "low contrast")): return False
        return not strict or any(x in c for x in ("partly cloudy", "clear", "high contrast"))
    cands = [(v.get("download_count", 0), k) for k, v in hd.items() if ok(v, True)] or \
            [(v.get("download_count", 0), k) for k, v in hd.items() if ok(v, False)]
    hid = next((h for h in HDRI_PREF if h in hd), None) or (sorted(cands, reverse=True)[0][1] if cands else "kloofendal_48d_partly_cloudy_puresky")
    files = ph(f"/files/{hid}")["hdri"]
    res = next(r for r in ("8k", "4k", "2k") if r in files)
    print("HDRI:", hid, res); dl(files[res]["hdr"]["url"], os.path.join(dst, "hdri.hdr"))
    allt = None
    for key, (ids, tags) in TEX.items():
        tid = None
        for i in ids:
            try: f = ph(f"/files/{i}"); tid = i; break
            except Exception: pass
        if not tid:
            allt = allt or ph("/assets?t=textures")
            best = sorted([(v.get("download_count", 0), k) for k, v in allt.items() if any(t in v.get("tags", []) for t in tags)], reverse=True)
            tid = best[0][1]; f = ph(f"/files/{tid}")
        print("texture", key, "->", tid)
        for mine, theirs in (("diff", "Diffuse"), ("rough", "Rough"), ("nor", "nor_gl")):
            if theirs in f:
                r = "2k" if "2k" in f[theirs] else sorted(f[theirs])[0]
                fmt = "jpg" if "jpg" in f[theirs][r] else "png"
                dl(f[theirs][r][fmt]["url"], os.path.join(dst, f"{key}_{mine}.jpg" if fmt == "jpg" else f"{key}_{mine}.png"))
    json.dump({"hdri": hid}, open(os.path.join(dst, "credits.json"), "w"))


def blender(args, cwd=None, timeout=5 * 3600):
    cmd = ["xvfb-run", "-a", BLENDER, "--python-exit-code", "1"] + args
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd or C.ROOT, check=True, timeout=timeout)


def prep(sid, part_no):
    part = story_part(sid, part_no)
    pl = part["story"].get("plate") or {"shots": 2}
    os.environ["PLATE_EXPORT"] = "1"  # the export page must draw the real film, not the green key
    if os.path.exists(JOB): shutil.rmtree(JOB)
    os.makedirs(JOB)
    proj = os.path.join(C.OUT, f"proj_plate_{sid}")
    K.prepare(part, proj)
    K.stage(part, proj)
    subprocess.run(["npm", "i", "--no-save", "--no-audit", "--no-fund", "puppeteer@24", "three@0.159.0"], cwd=proj, check=True)
    subprocess.run(["node", "tools/plate_export.mjs", "--who", pl.get("who", "me"), "--out", "plate"], cwd=proj, check=True, timeout=3600)
    shutil.move(os.path.join(proj, "plate"), os.path.join(JOB, "plate"))
    meta = json.load(open(os.path.join(JOB, "plate", "meta.json")))
    meta["hdri_rot"] = pl.get("hdri_rot", 200); meta["cam_back"] = pl.get("cam_back", 1.9)
    json.dump(meta, open(os.path.join(JOB, "meta.json"), "w"), indent=1)
    assets(os.path.join(JOB, "assets"))
    blender(["-b", "--factory-startup", "-P", os.path.join(BL, "plate_scene.py"), "--", JOB])


def render(chunk, of, samples=None, test=False):
    n = json.load(open(os.path.join(JOB, "meta.json")))["frames"]
    per = -(-n // of); f0 = chunk * per; f1 = min(n, f0 + per) - 1
    if chunk >= n and not test: print("nothing to do"); return
    mine = [f for f in range(n) if f % of == chunk]  # interleaved: the slow explosion frames are shared by all servers
    rng = [f"0,{n // 2},{max(0, n - 9)}", "-"] if test else [",".join(map(str, mine)) + ",", "-"]
    args = ["-b", os.path.join(JOB, "scene.blend"), "-P", os.path.join(BL, "plate_render.py"), "--", JOB] + rng
    if samples: args.append(str(samples))
    blender(args)


def assemble(sid, part_no):
    part = story_part(sid, part_no)
    pl = part["story"].get("plate") or {}
    meta = json.load(open(os.path.join(JOB, "meta.json")))
    n, fps = meta["frames"], meta["fps"]
    frames = sorted(glob.glob(os.path.join(JOB, "frames", "f_*.png")))
    print(len(frames), "of", n, "frames")
    if len(frames) < n:
        have = {int(os.path.basename(f)[2:6]) for f in frames}
        for f in range(n):  # a missing frame repeats the one before (should not happen)
            if f not in have:
                prev = max([h for h in have if h < f] or [min(have)])
                shutil.copy(os.path.join(JOB, "frames", f"f_{prev:04d}.png"), os.path.join(JOB, "frames", f"f_{f:04d}.png"))
    dst = os.path.join(C.ROOT, pl.get("file", f"assets/plates/{sid}.mp4"))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    flash = max(0, (n - 6) / fps)
    look = meta.get("look", {})
    vf = []
    if look.get("vig"): vf.append(f"vignette=angle={0.25 + 0.6 * look['vig']:.2f}")
    vf.append(f"fade=t=out:st={flash:.3f}:d={6 / fps:.3f}:color=white")
    if look.get("bars"):  # after the flash, so the cinema bars stay black
        b = int(round(look["bars"] * 1920))
        vf.append(f"drawbox=x=0:y=0:w=iw:h={b}:color=black:t=fill,drawbox=x=0:y=ih-{b}:w=iw:h={b}:color=black:t=fill")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", os.path.join(JOB, "frames", "f_%04d.png"),
                    "-vf", ",".join(vf), "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", dst], check=True)
    print("plate:", dst, os.path.getsize(dst) // 1024, "KB")
    if os.environ.get("TELEGRAM_BOT_TOKEN"):
        tok, chat = os.environ["TELEGRAM_BOT_TOKEN"].strip(), os.environ["TELEGRAM_CHAT_ID"].strip()
        cr = json.load(open(os.path.join(JOB, "assets", "credits.json"))) if os.path.exists(os.path.join(JOB, "assets", "credits.json")) else {}
        with open(dst, "rb") as f:
            r = requests.post(f"https://api.telegram.org/bot{tok}/sendVideo", timeout=300, files={"video": f},
                              data={"chat_id": chat, "supports_streaming": True, "width": 1080, "height": 1920,
                                    "caption": f"🏔️ Scena Blender del pilota {sid}: sfondo realistico + esplosione ({n} frame, Cycles). "
                                               f"Senza voce e sottotitoli: nel video finale ci vanno sopra. Cielo: Poly Haven {cr.get('hdri', '')} (CC0)."})
        print("telegram:", r.status_code, r.text[:120])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prep", "render", "assemble"])
    ap.add_argument("story", nargs="?", default="S0000"); ap.add_argument("--part", type=int, default=1)
    ap.add_argument("--chunk", type=int, default=0); ap.add_argument("--of", type=int, default=1); ap.add_argument("--samples", type=int); ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.cmd == "prep": prep(a.story, a.part)
    elif a.cmd == "render": render(a.chunk, a.of, a.samples, a.test)
    else: assemble(a.story, a.part)


if __name__ == "__main__":
    main()
