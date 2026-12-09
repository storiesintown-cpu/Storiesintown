"""A/B test of the sound effects on one story part (run by .github/workflows/sfx-test.yml).

Renders the film once, then mixes it twice: A = synth effects (as now), B = real recordings from assets/sfx.
earshot listens to B and writes timestamped notes. Both videos and the notes go to Telegram, without buttons.

  python -m pipeline.sfx_ab S0012 [--part 1] [--no-critique]
"""
import argparse, json, os, subprocess
import requests
from . import common as C, kit_render as K


def send_video(path, caption):
    tok, chat = os.environ["TELEGRAM_BOT_TOKEN"].strip(), os.environ["TELEGRAM_CHAT_ID"].strip()
    with open(path, "rb") as f:
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendVideo", files={"video": f}, timeout=300,
                          data={"chat_id": chat, "caption": caption[:1024], "supports_streaming": True, "width": 1080, "height": 1920})
    print("telegram:", r.status_code, r.text[:150])


def critique(path):
    try:
        r = subprocess.run(["earshot", "critique", path, "--video", path], capture_output=True, text=True, timeout=2400)
    except Exception as e:
        return f"earshot non ha girato: {e}"
    out = (r.stdout or "") + ("\n" + r.stderr[-1500:] if r.returncode else "")
    print(out)
    return out.strip() or "earshot: nessuna nota"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--part", type=int, default=1)
    ap.add_argument("--no-critique", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(os.path.join(K.SFX_LIB, "library.json")):
        raise SystemExit("libreria assets/sfx assente: lancia prima il workflow sfx-library")
    d = json.load(open(os.path.join(C.DATA, "stories", f"{a.story}.json"), encoding="utf-8"))
    part = d["parts"][a.part - 1]
    os.makedirs(C.OUT, exist_ok=True)
    base = os.path.join(C.OUT, f"{a.story}_p{a.part}_sfx")
    proj = K.film(part, base + ".mp4")
    va, vb = base + "_A_synth.mp4", base + "_B_real.mp4"
    K.sound(proj, part, va, real=False)
    K.sound(proj, part, vb, real=True)
    title = (part.get("story") or {}).get("title") or a.story
    send_video(va, f"🔈 A – effetti attuali (sintetici) · {title}")
    send_video(vb, f"🔊 B – effetti veri (Openverse CC0) · {title}\nQuale preferisci? Se B, metti \"real\": true in config.json > sfx.")
    if not a.no_critique:
        notes = critique(vb)
        tok, chat = os.environ["TELEGRAM_BOT_TOKEN"].strip(), os.environ["TELEGRAM_CHAT_ID"].strip()
        requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", timeout=60,
                      data={"chat_id": chat, "text": ("👂 Earshot ha ascoltato B:\n" + notes)[:4000]})


if __name__ == "__main__":
    main()
