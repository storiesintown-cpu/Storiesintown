"""Upload a video to YouTube (Shorts) with the Data API v3.

Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (scope youtube.upload).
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
