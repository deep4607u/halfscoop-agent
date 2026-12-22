"""Notion client + property helpers. Logging never silently fails: after retries an entry is
appended to logs/pending_notion.jsonl and replayed at the start of the next run."""
import datetime as dt
import json
import time

from . import notion_schema as S
from .config import ROOT, env
from .http import request

API = "https://api.notion.com/v1"
PENDING = ROOT / "logs" / "pending_notion.jsonl"


def now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _chunks(s, n=2000):
    return [s[i:i + n] for i in range(0, len(s), n)] or [""]


def title(s): return {"title": [{"text": {"content": str(s)[:2000]}}]}
def rich(s): return {"rich_text": [{"text": {"content": c}} for c in _chunks(str(s or ""))[:90]]}
def select(s): return {"select": {"name": str(s).replace(",", ";")[:100]} if s else None}
def number(n): return {"number": None if n is None else float(n)}
def urlp(u): return {"url": u or None}
def date(iso=None): return {"date": {"start": iso or now_iso()}}
def checkbox(b): return {"checkbox": bool(b)}


def get_text(page, name):
    p = page["properties"].get(name, {})
    return "".join(x.get("plain_text", "") for x in (p.get("rich_text") or p.get("title") or []))


def get_select(page, name):
    s = page["properties"].get(name, {}).get("select")
    return s["name"] if s else None


def get_number(page, name):
    return page["properties"].get(name, {}).get("number")


def paragraphs(text, limit=90):
    blocks = []
    for line in str(text).splitlines():
        if line.strip():
            blocks.append({"object": "block", "type": "paragraph",
                           "paragraph": {"rich_text": [{"text": {"content": line[:2000]}}]}})
    return blocks[:limit]


class Notion:
    def __init__(self, enabled=True):
        self.enabled = enabled and bool(env("NOTION_TOKEN"))
        self.token = env("NOTION_TOKEN")
        self.db = {k: env(f"NOTION_DB_{k.upper()}") for k in S.SCHEMAS}

    # --- low level ------------------------------------------------------
    def _call(self, method, path, body=None):
        time.sleep(0.35)  # stay under Notion's ~3 req/s limit
        r = request(method, API + path, json=body, headers={
            "Authorization": f"Bearer {self.token}", "Notion-Version": "2022-06-28",
            "Content-Type": "application/json"})
        if r.status_code >= 400:
            raise RuntimeError(f"Notion {method} {path} -> {r.status_code}: {r.text[:300]}")
        return r.json()

    def create(self, key, props, children=None):
        body = {"parent": {"database_id": self.db[key]}, "properties": props}
        if children:
            body["children"] = children
        return self._call("POST", "/pages", body)

    def update(self, page_id, props):
        return self._call("PATCH", f"/pages/{page_id}", {"properties": props})

    def query(self, key, filter=None, limit=0):
        if not self.enabled or not self.db.get(key):
            return []
        out, cursor = [], None
        while True:
            body = {"page_size": 100}
            if filter:
                body["filter"] = filter
            if cursor:
                body["start_cursor"] = cursor
            r = self._call("POST", f"/databases/{self.db[key]}/query", body)
            out += r["results"]
            if limit and len(out) >= limit:
                return out[:limit]
            if not r.get("has_more"):
                return out
            cursor = r["next_cursor"]

    def find_by_title(self, key, text):
        res = self.query(key, {"property": S.SCHEMAS[key]["title"], "title": {"equals": text}}, limit=1)
        return res[0] if res else None

    def create_database(self, parent_page_id, key):
        sc = S.SCHEMAS[key]
        return self._call("POST", "/databases", {
            "parent": {"type": "page_id", "page_id": parent_page_id},
            "title": [{"type": "text", "text": {"content": sc["name"]}}],
            "properties": sc["props"]})

    # --- safe logging ---------------------------------------------------
    def safe_create(self, key, props, children=None):
        if not self.enabled or not self.db.get(key):
            return None
        for i in range(3):
            try:
                return self.create(key, props, children)
            except Exception as e:
                err = str(e)
                time.sleep(2 ** (i + 1))
        PENDING.parent.mkdir(exist_ok=True)
        with open(PENDING, "a") as f:
            f.write(json.dumps({"key": key, "props": props, "children": children, "error": err}) + "\n")
        print(f"WARNING: Notion logging failed, saved to {PENDING}: {err}")
        return None

    def replay_pending(self):
        if not self.enabled or not PENDING.exists():
            return 0
        lines = PENDING.read_text().splitlines()
        PENDING.unlink()
        ok = 0
        for ln in lines:
            e = json.loads(ln)
            if self.safe_create(e["key"], e["props"], e.get("children")):
                ok += 1
        return ok

    # --- convenience loggers -------------------------------------------
    def changelog(self, product, woo_id, change_type, old, new, source_url, reason, result):
        return self.safe_create("changelog", {
            "Product": title(product), "Woo ID": number(woo_id), "When": date(),
            "Change type": select(change_type), "Previous value": rich(old), "New value": rich(new),
            "Source URL": urlp(source_url), "Reason": rich(reason), "Result": select(result)})

    def notify(self, ntype, ttl, details="", link=None, attention=True):
        return self.safe_create("notifications", {
            "Title": title(ttl), "Type": select(ntype), "When": date(), "Details": rich(details),
            "Link": urlp(link), "Needs attention": checkbox(attention)})
