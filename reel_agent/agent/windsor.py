"""Publish a Reel through Windsor.ai's MCP server using a Windsor API key (Bearer token). This is the same
connection the chat used to post your earlier reels: Windsor holds the Instagram login, so no Meta app or Instagram
token is needed here. Protocol: MCP over HTTP (JSON-RPC 2.0): initialize, notifications/initialized, tools/call.
NOT tested against the live server in this build (no network where it was written). Mock-tested only."""
import json
import re
import urllib.error
import urllib.request

URL = "https://mcp.windsor.ai/"


class WindsorError(Exception):
    pass


def _post(url, headers, body, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict((k.lower(), v) for k, v in r.headers.items()), r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, {}, e.read().decode(errors="replace")


def _parse(text):
    """The server answers with plain JSON or with a server-sent event stream ("data: {...}" lines)."""
    text = text.strip()
    if text.startswith("{"):
        return json.loads(text)
    last = None
    for line in text.splitlines():
        if line.startswith("data:"):
            payload = line[5:].strip()
            if payload.startswith("{"):
                last = json.loads(payload)
    if last is None:
        raise WindsorError("unreadable answer from Windsor: " + text[:200])
    return last


class Client:
    def __init__(self, api_key, url=URL, http=_post):
        self.url, self.http, self.sid, self.n = url, http, None, 0
        self.headers = {"Authorization": "Bearer " + api_key, "Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream"}

    def _rpc(self, method, params=None, notify=False):
        body = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            body["params"] = params
        if not notify:
            self.n += 1
            body["id"] = self.n
        h = dict(self.headers)
        if self.sid:
            h["Mcp-Session-Id"] = self.sid
        status, rh, text = self.http(self.url, h, body)
        if status in (401, 403):
            raise WindsorError("Windsor refused the API key (HTTP %d). Check the WINDSOR_API_KEY secret." % status)
        if status >= 400:
            raise WindsorError("Windsor HTTP %d: %s" % (status, text[:300]))
        if rh.get("mcp-session-id"):
            self.sid = rh["mcp-session-id"]
        if notify or not text.strip():
            return None
        msg = _parse(text)
        if "error" in msg:
            raise WindsorError("Windsor error: %s" % json.dumps(msg["error"])[:300])
        return msg.get("result")

    def start(self):
        self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                 "clientInfo": {"name": "reel-agent", "version": "1.0"}})
        self._rpc("notifications/initialized", notify=True)

    def call(self, tool, arguments):
        res = self._rpc("tools/call", {"name": tool, "arguments": arguments})
        text = " ".join(c.get("text", "") for c in (res or {}).get("content", []) if c.get("type") == "text")
        if (res or {}).get("isError"):
            raise WindsorError("Windsor tool error: " + text[:400])
        return text


def publish_reel(video_url, caption, account_id, api_key, share_to_feed=True, http=_post):
    c = Client(api_key, http=http)
    c.start()
    text = c.call("execute_action", {"connector": "instagram", "action": "create_video_post", "account": account_id,
                                     "params": {"video_url": video_url, "caption": caption,
                                                "share_to_feed": share_to_feed}})
    m = re.search(r"Media id:\s*(\d+)", text)
    if not m:
        raise WindsorError("Windsor did not report a published media id. Answer was: " + text[:400])
    return m.group(1)
