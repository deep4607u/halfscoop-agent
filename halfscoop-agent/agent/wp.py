"""WordPress bridge: Yoast SEO fields (via wordpress/halfscoop-yoast-rest.php) and media uploads."""
import re

from .config import env
from .http import request

_EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:80]


class WP:
    def __init__(self, dry_run=True):
        self.base = env("WOO_URL", required=True).rstrip("/") + "/wp-json"
        self.auth = (env("WP_USER", required=True), env("WP_APP_PASSWORD", required=True))
        self.dry_run = dry_run

    def _req(self, method, path, **kw):
        r = request(method, self.base + path, auth=self.auth, **kw)
        if r.status_code >= 400:
            raise RuntimeError(f"WordPress {method} {path} -> {r.status_code}: {r.text[:300]}")
        return r

    # --- Yoast ----------------------------------------------------------
    def product_seo(self, pid):
        return self._req("GET", f"/halfscoop/v1/seo/product/{pid}").json()

    def term_seo(self, tid):
        return self._req("GET", f"/halfscoop/v1/seo/term/{tid}").json()

    def set_product_seo(self, pid, **fields):  # title, metadesc, focuskw
        body = {k: v for k, v in fields.items() if v}
        if self.dry_run or not body:
            return {"dry_run": True, "body": body}
        return self._req("POST", f"/halfscoop/v1/seo/product/{pid}", json=body).json()

    def set_term_seo(self, tid, **fields):
        body = {k: v for k, v in fields.items() if v}
        if self.dry_run or not body:
            return {"dry_run": True, "body": body}
        return self._req("POST", f"/halfscoop/v1/seo/term/{tid}", json=body).json()

    # --- media ----------------------------------------------------------
    def upload_image(self, src_url, name, alt):
        """Download an image and upload it with an SEO-friendly filename. Returns media id."""
        if self.dry_run:
            return None
        img = request("GET", src_url, timeout=60)
        if img.status_code >= 400:
            raise RuntimeError(f"Image download failed {img.status_code}: {src_url}")
        ctype = img.headers.get("content-type", "image/jpeg").split(";")[0]
        filename = slugify(name) + _EXT.get(ctype, ".jpg")
        r = self._req("POST", "/wp/v2/media", data=img.content, headers={
            "Content-Disposition": f'attachment; filename="{filename}"', "Content-Type": ctype})
        mid = r.json()["id"]
        self._req("POST", f"/wp/v2/media/{mid}", json={"alt_text": alt, "title": name})
        return mid
