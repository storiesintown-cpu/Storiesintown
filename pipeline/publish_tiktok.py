"""Post a video with TikTok's Content Posting API (Direct Post).

Until your TikTok developer app passes TikTok's audit, posts can only be private
(and the account must be private). Keep "tiktok": false in config.json until then:
the Telegram bot will remind you to upload by hand instead.
Secrets: TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN.
"""
import os, subprocess
import requests

API = "https://open.tiktokapis.com/v2"

def tokens():
    r = requests.post(f"{API}/oauth/token/", timeout=60, headers={"Content-Type": "application/x-www-form-urlencoded"},
                      data={"client_key": os.environ["TIKTOK_CLIENT_KEY"], "client_secret": os.environ["TIKTOK_CLIENT_SECRET"],
                            "grant_type": "refresh_token", "refresh_token": os.environ["TIKTOK_REFRESH_TOKEN"]})
    r.raise_for_status(); j = r.json()
    new_rt = j.get("refresh_token")
    if new_rt and new_rt != os.environ["TIKTOK_REFRESH_TOKEN"] and os.environ.get("GH_PAT"):
        subprocess.run(["gh", "secret", "set", "TIKTOK_REFRESH_TOKEN", "--body", new_rt],
                       env={**os.environ, "GH_TOKEN": os.environ["GH_PAT"]}, check=False)
    return j["access_token"]

def upload(path, title, cfg):
    tok = tokens(); h = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"}
    info = requests.post(f"{API}/post/publish/creator_info/query/", headers=h, timeout=60).json().get("data", {})
    want = cfg.get("tiktok", {}).get("privacy_level", "PUBLIC_TO_EVERYONE")
    opts = info.get("privacy_level_options", [want])
    privacy = want if want in opts else opts[0]
    size = os.path.getsize(path)
    r = requests.post(f"{API}/post/publish/video/init/", headers=h, timeout=60, json={
        "post_info": {"title": title[:2200], "privacy_level": privacy, "disable_duet": False,
                      "disable_comment": False, "disable_stitch": False},
        "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}})
    r.raise_for_status(); d = r.json()["data"]
    with open(path, "rb") as f:
        u = requests.put(d["upload_url"], data=f, timeout=900, headers={
            "Content-Type": "video/mp4", "Content-Length": str(size), "Content-Range": f"bytes 0-{size - 1}/{size}"})
    u.raise_for_status()
    return {"id": d["publish_id"], "url": "", "privacy": privacy}
