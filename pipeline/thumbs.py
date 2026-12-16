"""Automatic cover: picks a sharp, steady, well-lit frame from the hook part of the finished video.

pick(video) -> seconds; frame(video, t, out) -> jpg (1080x1920, < 2 MB, as YouTube asks)."""
import subprocess
import numpy as np

W, H = 108, 192

def _dur(video):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                                capture_output=True, text=True).stdout.strip() or 0)

def pick(video, first=0.8, last=14.0, fps=4):
    """Best frame in the first seconds (the hook: the frame people decide on). Score = detail + colour,
    minus motion (cuts, blur, mid-move) and minus too dark/too bright frames; a small bonus for earlier frames."""
    d = _dur(video); last = min(last, max(first + 1, d - 1))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{first}", "-t", f"{last - first}", "-i", video,
                          "-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32)
    if len(fr) < 3: return max(first, 1.0)
    g = fr.mean(3)
    detail = np.abs(np.diff(g, axis=1)).mean((1, 2)) + np.abs(np.diff(g, axis=2)).mean((1, 2))
    r, gg, b = fr[..., 0], fr[..., 1], fr[..., 2]
    colour = (np.abs(r - gg) + np.abs(0.5 * (r + gg) - b)).mean((1, 2))
    motion = np.zeros(len(g))
    dif = np.abs(np.diff(g, axis=0)).mean((1, 2))
    motion[1:] += dif; motion[:-1] += dif; motion[1:-1] /= 2
    light = g.mean((1, 2)); bad_light = np.clip(np.abs(light - 120) - 50, 0, None)
    t = first + np.arange(len(g)) / fps
    def z(a): return (a - a.mean()) / (a.std() + 1e-6)
    score = z(detail) + 0.6 * z(colour) - 1.3 * z(motion) - 0.05 * bad_light - 0.04 * t
    score[0] -= 5; score[-1] -= 5   # never the very edges of the window
    return round(float(t[int(score.argmax())]), 2)

def frame(video, t, out):
    for q in (2, 4, 7):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t}", "-i", video, "-frames:v", "1",
                        "-vf", "scale=1080:1920", "-q:v", str(q), out], check=True)
        import os
        if os.path.getsize(out) < 1_900_000: break
    return out
