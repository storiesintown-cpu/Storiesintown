"""Minimal Telegram Bot API client (approval chat)."""
import json, os
import requests

API = "https://api.telegram.org/bot{token}/{method}"

def _call(method, files=None, **params):
    url = API.format(token=os.environ["TELEGRAM_BOT_TOKEN"].strip(), method=method)
    data = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in params.items() if v is not None}
    import time
    for k in range(4):   # Telegram sometimes drops the connection ("Connection reset by peer"): try again, then give up
        try:
            for f in (files or {}).values():
                fo = f[1] if isinstance(f, tuple) else f
                if hasattr(fo, "seek"): fo.seek(0)
            r = requests.post(url, data=data, files=files, timeout=300)
            break
        except (requests.ConnectionError, requests.Timeout) as e:
            if k == 3: raise
            print(f"telegram {method}: {e}, retry {k + 1}"); time.sleep(3 * (k + 1))
    j = r.json()
    if not j.get("ok"): raise RuntimeError(f"telegram {method}: {j}")
    return j["result"]

def chat_id(): return os.environ["TELEGRAM_CHAT_ID"].strip()

def buttons(vid):
    try:
        from . import common as C
        ok = "✅ Approva" if C.saga_mode() else "✅ Pubblica"   # saga: ✅ books the video for its publishing time
    except Exception: ok = "✅ Pubblica"
    return {"inline_keyboard": [[{"text": ok, "callback_data": f"ok:{vid}"},
                                 {"text": "🔁 Rifai", "callback_data": f"redo:{vid}"},
                                 {"text": "❌ Scarta", "callback_data": f"no:{vid}"}]]}

def send_video(path, caption, vid):
    with open(path, "rb") as f:
        return _call("sendVideo", files={"video": f}, chat_id=chat_id(), caption=caption[:1024],
                     supports_streaming=True, width=1080, height=1920, reply_markup=buttons(vid))

def send_photo(path, caption):
    with open(path, "rb") as f:
        return _call("sendPhoto", files={"photo": f}, chat_id=chat_id(), caption=caption[:1000])
def send_buttons(text, rows): return _call("sendMessage", chat_id=chat_id(), text=text[:4000], reply_markup={"inline_keyboard": rows})
def send(text): return _call("sendMessage", chat_id=chat_id(), text=text[:4000], disable_web_page_preview=True)
def edit_caption(msg_id, text):
    try: _call("editMessageCaption", chat_id=chat_id(), message_id=msg_id, caption=text[:1024])
    except RuntimeError: pass
def answer(cb_id, text=""):
    try: _call("answerCallbackQuery", callback_query_id=cb_id, text=text[:190])
    except RuntimeError: pass
def updates(offset, wait=0): return _call("getUpdates", offset=offset, timeout=wait, allowed_updates=["callback_query", "message"])

def send_clip(path, caption):
    """A video without approval buttons (calibration samples)."""
    with open(path, "rb") as f:
        return _call("sendVideo", files={"video": f}, chat_id=chat_id(), caption=caption[:1024], supports_streaming=True,
                     width=1080, height=1920)

def download(file_id, dst):
    """A file the user sent to the bot (up to 20 MB) saved at dst."""
    info = _call("getFile", file_id=file_id)
    tok = os.environ["TELEGRAM_BOT_TOKEN"].strip()
    r = requests.get(f"https://api.telegram.org/file/bot{tok}/{info['file_path']}", timeout=300)
    r.raise_for_status()
    open(dst, "wb").write(r.content)
    return dst
