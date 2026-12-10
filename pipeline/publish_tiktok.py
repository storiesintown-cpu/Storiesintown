"""TikTok via the Content Posting API.

mode "inbox" (default): the video is sent to your TikTok inbox as a draft (scope video.upload).
  Open TikTok, tap the inbox notification, paste the caption the bot sends you, publish.
mode "direct": posts directly (scope video.publish). Without TikTok's audit, posts are private only.

Secrets: TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN
(+ GH_PAT so the bot can store the refresh token TikTok rotates).
"""
import os, subprocess, time
import requests

API = "https://open.tiktokapis.com/v2"

def _store_secret(name, value):
    if os.environ.get("GH_PAT"):
        subprocess.run(["gh", "secret", "set", name, "--body", value],
                       env={**os.environ, "GH_TOKEN": os.environ["GH_PAT"]}, check=False, capture_output=True)

def exchange(params):
    r = requests.post(f"{API}/oauth/token/", timeout=60, headers={"Content-Type": "application/x-www-form-urlencoded"},
                      data={"client_key": os.environ["TIKTOK_CLIENT_KEY"].strip(),
                            "client_secret": os.environ["TIKTOK_CLIENT_SECRET"].strip(), **params})
    j = r.json()
    if r.status_code >= 400 or "access_token" not in j:
        raise RuntimeError(f"tiktok token: {j}")
    return j

def tokens():
    j = exchange({"grant_type": "refresh_token", "refresh_token": os.environ["TIKTOK_REFRESH_TOKEN"]})
    if j.get("refresh_token") and j["refresh_token"] != os.environ["TIKTOK_REFRESH_TOKEN"]:
        _store_secret("TIKTOK_REFRESH_TOKEN", j["refresh_token"])
    return j["access_token"]

def _send_file(url, path, size):
    with open(path, "rb") as f:
        u = requests.put(url, data=f, timeout=900, headers={
            "Content-Type": "video/mp4", "Content-Length": str(size), "Content-Range": f"bytes 0-{size - 1}/{size}"})
    if u.status_code >= 400: raise RuntimeError(f"tiktok upload: {u.status_code} {u.text[:200]}")

def _status(h, publish_id):
    for _ in range(30):
        s = requests.post(f"{API}/post/publish/status/fetch/", headers=h, json={"publish_id": publish_id}, timeout=60).json()
        st = s.get("data", {}).get("status", "")
        if st in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"): return st
        if st == "FAILED": raise RuntimeError(f"tiktok: {s.get('data', {}).get('fail_reason')}")
        time.sleep(6)
    return "PROCESSING"

def upload(path, caption, cfg):
    tc = cfg.get("tiktok", {})
    if tc.get("mode", "inbox") == "direct":
        try:
            return _upload(path, caption, tc, "direct")
        except Exception as e:  # no video.publish scope yet, or TikTok refuses: the inbox still works
            print("tiktok direct post failed, using the inbox:", e, flush=True)
            r = _upload(path, caption, tc, "inbox"); r["direct_error"] = str(e)[:300]; return r
    return _upload(path, caption, tc, "inbox")

def _upload(path, caption, tc, mode):
    tok = tokens(); h = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"}
    size = os.path.getsize(path)
    src = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}
    if mode == "inbox":
        r = requests.post(f"{API}/post/publish/inbox/video/init/", headers=h, timeout=60, json={"source_info": src})
    else:
        info = requests.post(f"{API}/post/publish/creator_info/query/", headers=h, timeout=60).json().get("data", {})
        want = tc.get("privacy_level", "PUBLIC_TO_EVERYONE"); opts = info.get("privacy_level_options", [want])
        r = requests.post(f"{API}/post/publish/video/init/", headers=h, timeout=60, json={
            "post_info": {"title": caption[:2200], "privacy_level": want if want in opts else opts[0],
                          "disable_duet": False, "disable_comment": False, "disable_stitch": False},
            "source_info": src})
    j = r.json()
    if r.status_code >= 400 or j.get("error", {}).get("code", "ok") != "ok":
        raise RuntimeError(f"tiktok init: {j.get('error', j)}")
    d = j["data"]
    _send_file(d["upload_url"], path, size)
    status = _status(h, d["publish_id"])
    return {"id": d["publish_id"], "url": "", "mode": mode, "status": status}
