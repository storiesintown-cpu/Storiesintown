"""Sends a 20-second preview of each track of the music library (kit themes.py) to Telegram."""
import os, subprocess, sys, wave
import numpy as np, requests
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "kit", "in-this-town", "assets", "starter", "tools"))
import themes, snd as S

ABOUT = {
    "tense_main": "😰 ANSIA – principale (il basso martellante del primo episodio + motivo del protagonista)",
    "tense_alt1": "😰 ANSIA – alternativa 1: l'orologio (tic-tac, tamburi bassi, nota cupa)",
    "tense_alt2": "😰 ANSIA – alternativa 2: il battito (doppio colpo, nota che oscilla, accordo dissonante)",
    "calm_main": "😌 SERENA – principale: brezza (tappeti morbidi, arpeggio, motivo del protagonista al glockenspiel)",
    "calm_alt1": "😌 SERENA – alternativa 1: vetro (ambiente sospeso, note rade)",
    "calm_alt2": "😌 SERENA – alternativa 2: carillon (ninna nanna in tre quarti)",
    "fun_main": "😄 COMICA – principale: rimbalzo (marimba, battito di mani, motivo del protagonista fischiettato)",
    "fun_alt1": "😄 COMICA – alternativa 1: saltello (pizzicati veloci)",
    "fun_alt2": "😄 COMICA – alternativa 2: scatola dei giocattoli (basso furtivo, campanelli)",
}

def main():
    tok, chat = os.environ["TELEGRAM_BOT_TOKEN"].strip(), os.environ["TELEGRAM_CHAT_ID"].strip()
    os.makedirs("out", exist_ok=True)
    for name, f in themes.TRACKS.items():
        b = np.zeros((int(21 * S.SR), 2), np.float32); f(b, 0, 20.5)
        fade = np.clip((20.5 - np.arange(len(b)) / S.SR) / 1.5, 0, 1); b *= fade[:, None]
        x = (b / max(np.abs(b).max(), 1e-6) * 0.85 * 32767).astype(np.int16)
        wav, mp3 = f"out/{name}.wav", f"out/{name}.mp3"
        w = wave.open(wav, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(S.SR); w.writeframes(x.tobytes()); w.close()
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-b:a", "160k", mp3], check=True)
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendAudio", data={"chat_id": chat, "caption": ABOUT.get(name, name),
                          "title": name}, files={"audio": open(mp3, "rb")}, timeout=120)
        print(name, r.status_code)

if __name__ == "__main__":
    main()
