"""Publish a Reel on Instagram, resumable upload of the local file.

Works with both kinds of token Meta's dashboard can give:
  - "EAA..." (Facebook Login for Business / unified login)  -> graph.facebook.com
  - "IG..."  (Instagram Login)                               -> graph.instagram.com
Secrets: IG_USER_ID, IG_ACCESS_TOKEN. Optional for automatic renewal of EAA tokens:
META_APP_ID, META_APP_SECRET (App settings -> Basic in the Meta developer dashboard).
Needs an Instagram professional account (Creator or Business).
"""
import json, os, time
import requests

def _ver(cfg): return cfg.get("instagram", {}).get("graph_version", "v25.0")

def _host(tok): return "graph.facebook.com" if tok.startswith("EAA") else "graph.instagram.com"

def base(cfg, tok): return f"https://{_host(tok)}/{_ver(cfg)}"

def _check(r, what):
    if r.status_code >= 400:
        raise RuntimeError(f"instagram {what}: {r.status_code} {r.text[:300]}")
    return r.json()

def _container(B, uid, tok, caption, ic):
    data = {"media_type": "REELS", "upload_type": "resumable", "caption": caption[:2200],
            "share_to_feed": str(ic.get("share_to_feed", True)).lower(), "access_token": tok}
    if ic.get("thumb_offset") is not None: data["thumb_offset"] = str(int(ic["thumb_offset"]))   # cover frame, ms
    return _check(requests.post(f"{B}/{uid}/media", timeout=60, data=data), "create container")

def _send(B, uid, tok, caption, ic, body, ver, how="file", url="", audio=None):
    """New container + upload; returns the container id.
    how: "file" sends the bytes, "hosted" lets Meta fetch the public GitHub copy (file_url),
         "video_url" makes a plain (non-resumable) container from that same public URL."""
    if how == "video_url":
        data = {"media_type": "REELS", "video_url": url, "caption": caption[:2200],
                "share_to_feed": str(ic.get("share_to_feed", True)).lower(), "access_token": tok}
        if audio: data["audio_configuration"] = json.dumps(audio)  # a sound from Instagram's library on top of the video
        if ic.get("thumb_offset") is not None: data["thumb_offset"] = str(int(ic["thumb_offset"]))   # cover frame, ms
        return _check(requests.post(f"{B}/{uid}/media", timeout=120, data=data), "create container")["id"]
    j = _container(B, uid, tok, caption, ic); cid = j["id"]
    uri = j.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{ver}/{cid}"
    if how == "hosted":
        r = requests.post(uri, timeout=300, headers={"Authorization": f"OAuth {tok}", "file_url": url})
    else:
        r = requests.post(uri, data=body, timeout=900, headers={
            "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(len(body)),
            "Content-Type": "application/octet-stream"})
    if r.status_code >= 400:
        raise RuntimeError(f"upload {r.status_code} {r.text[:300]}")
    return cid

def _wait(B, cid, tok, minutes=20):
    """Waits for Meta to finish processing the video. Returns '' when ready, otherwise the reason."""
    last = {}
    for _ in range(minutes * 6):
        try:
            last = requests.get(f"{B}/{cid}", params={"fields": "status_code,status", "access_token": tok}, timeout=60).json()
        except Exception as e:
            last = {"error": str(e)}
        code = last.get("status_code")
        if code in ("FINISHED", "PUBLISHED"): return ""
        if code in ("ERROR", "EXPIRED"): return f"processing {code}: {last.get('status', '')}"
        time.sleep(10)
    return f"processing still not finished after {minutes} min: {last}"

def upload(path, caption, cfg, audio=None, hosted=True, cover_s=None):
    tok, uid = os.environ["IG_ACCESS_TOKEN"].strip(), os.environ["IG_USER_ID"].strip()
    ic = dict(cfg.get("instagram", {})); B = base(cfg, tok)
    if cover_s is not None: ic["thumb_offset"] = int(cover_s * 1000)
    with open(path, "rb") as f:
        body = f.read()
    errors = []
    repo = os.environ.get("GITHUB_REPOSITORY", "storiesintown-cpu/Storiesintown")
    url = f"https://github.com/{repo}/releases/download/videos/{os.path.basename(path)}"
    # Meta's upload host sometimes refuses the bytes (ProcessingFailedError): then let it fetch the public copy
    ways = ["video_url", "video_url"] if audio else (["file", "hosted", "video_url"] if hosted else ["file", "file"])
    for attempt, how in enumerate(ways):
        try:
            cid = _send(B, uid, tok, caption, ic, body, _ver(cfg), how, url, audio)
            why = _wait(B, cid, tok)
            if why: raise RuntimeError(why)
            for k in range(6):  # "media not ready" right after FINISHED happens: give it a moment
                r = requests.post(f"{B}/{uid}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60)
                if r.status_code < 400: break
                time.sleep(20)
            mid = _check(r, "publish")["id"]
            link = requests.get(f"{B}/{mid}", params={"fields": "permalink", "access_token": tok}, timeout=60).json()
            out = {"id": mid, "url": link.get("permalink", "")}
            if errors: out["retried"] = errors
            return out
        except Exception as e:
            errors.append(f"{how}: {str(e)[:250]}"); print(f"instagram attempt {attempt + 1} ({how}) failed: {e}", flush=True)
            if "5258005" in str(e) or "API access blocked" in str(e):
                raise RuntimeError("Meta ha bloccato l'accesso API dell'app (API access blocked): serve un controllo nel pannello sviluppatori Meta")
            time.sleep(30)
    raise RuntimeError(" | ".join(errors))

def comment(media_id, text, cfg):
    """First comment under the Reel (needs instagram_manage_comments / instagram_business_manage_comments)."""
    tok = os.environ["IG_ACCESS_TOKEN"].strip()
    return _check(requests.post(f"{base(cfg, tok)}/{media_id}/comments", timeout=60,
                                data={"message": text, "access_token": tok}), "comment")["id"]

def has_comment(media_id, text, cfg):
    """True if a comment starting like `text` is already under the Reel (Instagram sometimes posts it and still
    answers with an error, so this is checked before saying it failed or trying again)."""
    tok = os.environ["IG_ACCESS_TOKEN"].strip()
    try:
        r = requests.get(f"{base(cfg, tok)}/{media_id}/comments", timeout=60,
                         params={"fields": "text", "limit": 50, "access_token": tok}).json()
    except Exception:
        return False
    key = " ".join(text.split())[-60:]   # the hashtags at the end (a retry may add a line before them)
    return any(key in " ".join((c.get("text") or "").split()) for c in r.get("data", []))

def refresh_token():
    """Return a renewed long-lived token, or '' if it cannot be renewed automatically."""
    tok = os.environ["IG_ACCESS_TOKEN"].strip()   # secrets pasted with a trailing newline broke the request (400)
    if tok.startswith("EAA"):
        app_id, secret = (os.environ.get("META_APP_ID") or "").strip(), (os.environ.get("META_APP_SECRET") or "").strip()
        if not (app_id and secret): return ""
        r = requests.get("https://graph.facebook.com/v25.0/oauth/access_token", timeout=60, params={
            "grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": secret, "fb_exchange_token": tok})
    else:
        r = requests.get("https://graph.instagram.com/refresh_access_token", timeout=60,
                         params={"grant_type": "ig_refresh_token", "access_token": tok})
    r.raise_for_status(); return r.json()["access_token"]

if __name__ == "__main__":
    print(refresh_token())  # used by refresh-tokens.yml (output piped into `gh secret set`)
