"""Threads video post (Threads API). Secrets: THREADS_USER_ID and THREADS_TOKEN (long-lived, 60 days;
refresh-tokens.yml renews it every month). The video must be at a public URL: the GitHub release copy."""
import os, sys, time
import requests

B = "https://graph.threads.net/v1.0"


def _check(r, what):
    try: j = r.json()
    except Exception: j = {"raw": r.text[:300]}
    if r.status_code >= 400 or "error" in j:
        raise RuntimeError(f"{what}: {r.status_code} {str(j)[:400]}")
    return j


def upload(path, caption, cfg):
    uid, tok = os.environ["THREADS_USER_ID"].strip(), os.environ["THREADS_TOKEN"].strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "storiesintown-cpu/Storiesintown")
    url = f"https://github.com/{repo}/releases/download/videos/{os.path.basename(path)}"
    text = caption if len(caption) <= 500 else caption[:497].rsplit(" ", 1)[0] + "…"
    cid = _check(requests.post(f"{B}/{uid}/threads", timeout=120, data={
        "media_type": "VIDEO", "video_url": url, "text": text, "access_token": tok}), "container")["id"]
    st = {}
    for _ in range(60):   # up to 10 minutes of processing
        time.sleep(10)
        st = requests.get(f"{B}/{cid}", timeout=60, params={"fields": "status,error_message", "access_token": tok}).json()
        if st.get("status") == "FINISHED": break
        if st.get("status") in ("ERROR", "EXPIRED"): raise RuntimeError(f"processing: {st}")
    pid = _check(requests.post(f"{B}/{uid}/threads_publish", timeout=120, data={"creation_id": cid, "access_token": tok}), "publish")["id"]
    link = ""
    try: link = requests.get(f"{B}/{pid}", timeout=60, params={"fields": "permalink", "access_token": tok}).json().get("permalink", "")
    except Exception: pass
    return {"id": pid, "url": link}


def refresh_token():
    r = requests.get("https://graph.threads.net/refresh_access_token", timeout=60,
                     params={"grant_type": "th_refresh_token", "access_token": os.environ["THREADS_TOKEN"].strip()})
    r.raise_for_status(); return r.json()["access_token"]


if __name__ == "__main__":
    print(refresh_token())   # used by refresh-tokens.yml (output piped into `gh secret set`)
