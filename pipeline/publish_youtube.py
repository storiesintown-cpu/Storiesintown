"""Upload a video to YouTube (Shorts) with the Data API v3.

Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (scopes youtube.upload + youtube.force-ssl; the second is needed for the automatic hashtag comment).
"""
import json, os
import requests

def access_token():
    r = requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    r.raise_for_status(); return r.json()["access_token"]

def upload(path, title, description, tags, cfg):
    yc = cfg.get("youtube", {})
    tok = access_token()
    meta = {"snippet": {"title": title[:100], "description": description[:4900], "tags": tags[:30],
                        "categoryId": yc.get("category_id", "23")},
            "status": {"privacyStatus": yc.get("privacy", "public"),
                       "selfDeclaredMadeForKids": bool(yc.get("made_for_kids", False))}}
    size = os.path.getsize(path)
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos",
                      params={"uploadType": "resumable", "part": "snippet,status",
                              "notifySubscribers": str(yc.get("notify_subscribers", True)).lower()},
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"},
                      data=json.dumps(meta), timeout=60)
    r.raise_for_status()
    with open(path, "rb") as f:
        r2 = requests.put(r.headers["Location"], data=f, timeout=900,
                          headers={"Authorization": f"Bearer {tok}", "Content-Type": "video/mp4", "Content-Length": str(size)})
    r2.raise_for_status()
    j = r2.json()
    status = j.get("status", {}).get("privacyStatus")
    return {"id": j["id"], "url": f"https://youtube.com/shorts/{j['id']}", "privacy": status}


def comment(video_id, text):
    """First comment under the video (needs the youtube.force-ssl scope in the refresh token)."""
    tok = access_token()
    r = requests.post("https://www.googleapis.com/youtube/v3/commentThreads?part=snippet", timeout=60,
                      headers={"Authorization": f"Bearer {tok}"},
                      json={"snippet": {"videoId": video_id, "topLevelComment": {"snippet": {"textOriginal": text}}}})
    if r.status_code >= 400:
        raise RuntimeError(f"youtube comment {r.status_code}: {r.text[:200]}")
    return r.json()["id"]


def set_thumbnail(video_id, jpg, wait_min=20):
    """Custom cover for a Short: only after YouTube has finished processing (else it may not stick).
    The channel must be verified (phone) for custom thumbnails."""
    import time
    tok = access_token(); end = time.time() + wait_min * 60
    while time.time() < end:
        j = requests.get("https://www.googleapis.com/youtube/v3/videos", timeout=60, headers={"Authorization": f"Bearer {tok}"},
                         params={"part": "processingDetails", "id": video_id}).json()
        st = ((j.get("items") or [{}])[0].get("processingDetails") or {}).get("processingStatus")
        if st == "succeeded": break
        if st in ("failed", "terminated"): raise RuntimeError(f"processing {st}")
        time.sleep(30)
    with open(jpg, "rb") as f:
        r = requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set", timeout=120,
                          params={"videoId": video_id, "uploadType": "media"},
                          headers={"Authorization": f"Bearer {access_token()}", "Content-Type": "image/jpeg"}, data=f.read())
    if r.status_code >= 400:
        raise RuntimeError(f"thumbnail {r.status_code}: {r.text[:200]}")
    return True
