"""Publish a Reel on Instagram, resumable upload of the local file.

Works with both kinds of token Meta's dashboard can give:
  - "EAA..." (Facebook Login for Business / unified login)  -> graph.facebook.com
  - "IG..."  (Instagram Login)                               -> graph.instagram.com
Secrets: IG_USER_ID, IG_ACCESS_TOKEN. Optional for automatic renewal of EAA tokens:
META_APP_ID, META_APP_SECRET (App settings -> Basic in the Meta developer dashboard).
Needs an Instagram professional account (Creator or Business).
"""
import os, time
import requests

def _ver(cfg): return cfg.get("instagram", {}).get("graph_version", "v25.0")

def _host(tok): return "graph.facebook.com" if tok.startswith("EAA") else "graph.instagram.com"

def base(cfg, tok): return f"https://{_host(tok)}/{_ver(cfg)}"

def _check(r, what):
    if r.status_code >= 400:
        raise RuntimeError(f"instagram {what}: {r.status_code} {r.text[:300]}")
    return r.json()

def _container(B, uid, tok, caption, ic):
    return _check(requests.post(f"{B}/{uid}/media", timeout=60, data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption[:2200],
        "share_to_feed": str(ic.get("share_to_feed", True)).lower(), "access_token": tok}), "create container")

def upload(path, caption, cfg):
    tok, uid = os.environ["IG_ACCESS_TOKEN"].strip(), os.environ["IG_USER_ID"].strip()
    ic = cfg.get("instagram", {}); B = base(cfg, tok)
    with open(path, "rb") as f:
        body = f.read()
    last = None
    for attempt in range(3):  # Meta's upload host fails randomly now and then: new container, try again
        j = _container(B, uid, tok, caption, ic); cid = j["id"]
        uri = j.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{_ver(cfg)}/{cid}"
        r = requests.post(uri, data=body, timeout=900, headers={
            "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(len(body)),
            "Content-Type": "application/octet-stream"})
        if r.status_code < 400:
            break
        last = f"{r.status_code} {r.text[:300]}"; print(f"instagram upload attempt {attempt + 1} failed: {last}")
        time.sleep(15)
    else:
        raise RuntimeError(f"instagram upload: {last}")
    for _ in range(60):  # wait for processing (max ~10 min)
        s = requests.get(f"{B}/{cid}", params={"fields": "status_code,status", "access_token": tok}, timeout=60).json()
        if s.get("status_code") == "FINISHED": break
        if s.get("status_code") == "ERROR": raise RuntimeError(f"instagram processing error: {s}")
        time.sleep(10)
    mid = _check(requests.post(f"{B}/{uid}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60),
                 "publish")["id"]
    link = requests.get(f"{B}/{mid}", params={"fields": "permalink", "access_token": tok}, timeout=60).json()
    return {"id": mid, "url": link.get("permalink", "")}

def refresh_token():
    """Return a renewed long-lived token, or '' if it cannot be renewed automatically."""
    tok = os.environ["IG_ACCESS_TOKEN"]
    if tok.startswith("EAA"):
        app_id, secret = os.environ.get("META_APP_ID"), os.environ.get("META_APP_SECRET")
        if not (app_id and secret): return ""
        r = requests.get("https://graph.facebook.com/v25.0/oauth/access_token", timeout=60, params={
            "grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": secret, "fb_exchange_token": tok})
    else:
        r = requests.get("https://graph.instagram.com/refresh_access_token", timeout=60,
                         params={"grant_type": "ig_refresh_token", "access_token": tok})
    r.raise_for_status(); return r.json()["access_token"]

if __name__ == "__main__":
    print(refresh_token())  # used by refresh-tokens.yml (output piped into `gh secret set`)
