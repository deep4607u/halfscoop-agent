"""Publish a Reel with the Instagram Graph API: create container, wait until processed, publish.
Needs a professional Instagram account, an access token with content publishing permission, and the IG user id.
NOT tested against the live API in this build (no network where it was written). The first live run is yours to watch."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request


class InstagramError(Exception):
    pass


def _http(method, url, token, data=None, timeout=60):
    body = None
    headers = {"Authorization": "Bearer " + token}
    if data is not None:
        body = urllib.parse.urlencode(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode())
        except Exception:
            detail = {"error": str(e)}
        raise InstagramError("HTTP %s: %s" % (e.code, json.dumps(detail)[:600]))


def publish_reel(video_url, caption, ig_user_id, token, host="graph.facebook.com", version="v25.0",
                 wait_seconds=600, share_to_feed=True, http=_http, sleep=time.sleep):
    base = "https://%s/%s" % (host, version)
    c = http("POST", "%s/%s/media" % (base, ig_user_id), token,
             {"media_type": "REELS", "video_url": video_url, "caption": caption,
              "share_to_feed": "true" if share_to_feed else "false"})
    cid = c.get("id")
    if not cid:
        raise InstagramError("no container id in response: %r" % (c,))
    waited, status = 0, None
    while waited <= wait_seconds:
        s = http("GET", "%s/%s?fields=status_code,status" % (base, cid), token)
        status = s.get("status_code")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise InstagramError("container %s: %s" % (status, s.get("status")))
        sleep(10)
        waited += 10
    else:
        raise InstagramError("video was not processed within %d s (last status %s)" % (wait_seconds, status))
    p = http("POST", "%s/%s/media_publish" % (base, ig_user_id), token, {"creation_id": cid})
    mid = p.get("id")
    if not mid:
        raise InstagramError("publish returned no media id: %r" % (p,))
    return mid


def publishing_quota_ok(ig_user_id, token, host="graph.facebook.com", version="v25.0", http=_http):
    """Instagram caps API posts per 24 h. Returns (ok, detail). A failed check does not block, it only warns."""
    try:
        r = http("GET", "https://%s/%s/%s/content_publishing_limit?fields=quota_usage,config" %
                 (host, version, ig_user_id), token)
        d = (r.get("data") or [{}])[0]
        used, cfg = d.get("quota_usage", 0), (d.get("config") or {}).get("quota_total", 50)
        return used < cfg, "%s of %s used" % (used, cfg)
    except InstagramError as e:
        return True, "quota check failed: %s" % e
