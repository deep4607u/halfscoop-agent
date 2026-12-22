"""WooCommerce REST client. Deliberately has NO delete method: only GET/POST/PUT are allowed."""
from .config import CFG, env
from .http import request


class Woo:
    def __init__(self, dry_run=True):
        base = env("WOO_URL", required=True).rstrip("/")
        if not base.startswith("https://"):
            raise RuntimeError("WOO_URL must be https:// (API keys are sent with basic auth)")
        self.base = base + "/wp-json/wc/v3"
        self.auth = (env("WOO_KEY", required=True), env("WOO_SECRET", required=True))
        self.dry_run = dry_run

    def _req(self, method, path, params=None, body=None):
        method = method.upper()
        if method not in ("GET", "POST", "PUT"):
            raise PermissionError(f"{method} is not authorised - the agent never deletes anything")
        r = request(method, self.base + path, auth=self.auth, params=params, json=body)
        if r.status_code >= 400:
            raise RuntimeError(f"WooCommerce {method} {path} -> {r.status_code}: {r.text[:300]}")
        return r

    def get(self, path, params=None):
        return self._req("GET", path, params).json()

    def paginate(self, path, params=None, limit=0):
        params = dict(params or {})
        params["per_page"] = CFG["woo"]["page_size"]
        page, n = 1, 0
        while True:
            params["page"] = page
            r = self._req("GET", path, params)
            for item in r.json():
                yield item
                n += 1
                if limit and n >= limit:
                    return
            if page >= int(r.headers.get("X-WP-TotalPages", 1)):
                return
            page += 1

    def write(self, method, path, body):
        if self.dry_run:
            return {"dry_run": True, "path": path, "body": body}
        return self._req(method, path, body=body).json()

    # --- products -------------------------------------------------------
    def products(self, limit=0, status="publish"):
        return self.paginate("/products", {"status": status}, limit)

    def product(self, pid):
        return self.get(f"/products/{pid}")

    def variations(self, pid):
        return list(self.paginate(f"/products/{pid}/variations"))

    def update_product(self, pid, data):
        return self.write("PUT", f"/products/{pid}", data)

    def update_variation(self, pid, vid, data):
        return self.write("PUT", f"/products/{pid}/variations/{vid}", data)

    def create_product(self, data):
        return self.write("POST", "/products", data)

    def batch_variations(self, pid, create):
        return self.write("POST", f"/products/{pid}/variations/batch", {"create": create})

    # --- categories -----------------------------------------------------
    def categories(self):
        return list(self.paginate("/products/categories"))

    def create_category(self, data):
        return self.write("POST", "/products/categories", data)

    def update_category(self, cid, data):
        return self.write("PUT", f"/products/categories/{cid}", data)

    # --- reviews --------------------------------------------------------
    def reviews(self, after_iso):
        return list(self.paginate("/products/reviews", {"after": after_iso, "status": "all"}, limit=300))

    # --- helpers --------------------------------------------------------
    @staticmethod
    def get_meta(obj, key, default=None):
        for m in obj.get("meta_data", []):
            if m.get("key") == key:
                return m.get("value")
        return default
