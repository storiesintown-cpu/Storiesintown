"""Publish a Reel with the Instagram API (Instagram Login), resumable upload of the local file.

Secrets: IG_USER_ID, IG_ACCESS_TOKEN (long-lived, refreshed monthly by refresh-tokens.yml).
Needs an Instagram professional account (Creator or Business).
"""
import os, time
import requests

def base(cfg): return f"https://graph.instagram.com/{cfg.get('instagram', {}).get('graph_version', 'v25.0')}"

def upload(path, caption, cfg):
    tok, uid = os.environ["IG_ACCESS_TOKEN"], os.environ["IG_USER_ID"]
    ic = cfg.get("instagram", {})
    r = requests.post(f"{base(cfg)}/{uid}/media", timeout=60, data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption[:2200],
        "share_to_feed": str(ic.get("share_to_feed", True)).lower(), "access_token": tok})
    r.raise_for_status(); j = r.json(); cid = j["id"]
    uri = j.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{ic.get('graph_version', 'v25.0')}/{cid}"
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        u = requests.post(uri, data=f, timeout=900, headers={
            "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)})
    u.raise_for_status()
    for _ in range(60):  # wait for processing (max ~10 min)
        s = requests.get(f"{base(cfg)}/{cid}", params={"fields": "status_code,status", "access_token": tok}, timeout=60).json()
        if s.get("status_code") == "FINISHED": break
        if s.get("status_code") == "ERROR": raise RuntimeError(f"instagram processing error: {s}")
        time.sleep(10)
    p = requests.post(f"{base(cfg)}/{uid}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60)
    p.raise_for_status(); mid = p.json()["id"]
    link = requests.get(f"{base(cfg)}/{mid}", params={"fields": "permalink", "access_token": tok}, timeout=60).json()
    return {"id": mid, "url": link.get("permalink", "")}

def refresh_token():
    r = requests.get("https://graph.instagram.com/refresh_access_token", timeout=60,
                     params={"grant_type": "ig_refresh_token", "access_token": os.environ["IG_ACCESS_TOKEN"]})
    r.raise_for_status(); return r.json()["access_token"]

if __name__ == "__main__":
    print(refresh_token())  # used by refresh-tokens.yml (output piped into `gh secret set`)
