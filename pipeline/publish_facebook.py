"""Facebook Reels on the channel's Page (Graph API, video_reels).
Secrets: FB_PAGE_ID and FB_PAGE_TOKEN (a Page access token with pages_manage_posts, pages_read_engagement,
publish_video; a token made from a long-lived user token does not expire)."""
import os, time
import requests


def _check(r, what):
    try: j = r.json()
    except Exception: j = {"raw": r.text[:300]}
    if r.status_code >= 400 or "error" in j:
        raise RuntimeError(f"{what}: {r.status_code} {str(j)[:400]}")
    return j


def upload(path, caption, cfg):
    ver = cfg.get("facebook", {}).get("graph_version", "v25.0")
    pid, tok = os.environ["FB_PAGE_ID"].strip(), os.environ["FB_PAGE_TOKEN"].strip()
    B = f"https://graph.facebook.com/{ver}/{pid}/video_reels"
    vid = _check(requests.post(B, timeout=60, data={"upload_phase": "start", "access_token": tok}), "start")["video_id"]
    body = open(path, "rb").read()
    r = requests.post(f"https://rupload.facebook.com/video-upload/{ver}/{vid}", data=body, timeout=900, headers={
        "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(len(body))})
    _check(r, "upload")
    _check(requests.post(B, timeout=120, data={"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                                              "description": caption[:2200], "access_token": tok}), "finish")
    status = {}
    for _ in range(60):   # up to 10 minutes of processing
        time.sleep(10)
        status = requests.get(f"https://graph.facebook.com/{ver}/{vid}", timeout=60,
                              params={"fields": "status", "access_token": tok}).json().get("status", {})
        if status.get("video_status") in ("ready", "published") or (status.get("publishing_phase") or {}).get("status") == "complete":
            break
        if status.get("video_status") == "error":
            raise RuntimeError(f"processing: {status}")
    return {"id": vid, "url": f"https://www.facebook.com/reel/{vid}", "status": status.get("video_status")}
