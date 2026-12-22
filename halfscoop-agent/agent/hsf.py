"""Reads supplier / official product pages. Works on schema.org JSON-LD first (portable),
then OpenGraph meta tags. Search and category discovery try several common storefront layouts.
Run `python -m agent probe-hsf` to see which strategies work against the live site."""
import json
import re
import time
from dataclasses import dataclass, field
from urllib.parse import quote_plus, urljoin

from bs4 import BeautifulSoup

from .config import CFG
from .http import request

UA = {"User-Agent": "Mozilla/5.0 (compatible; HalfScoopAgent/1.0; store-owner automation)",
      "Accept": "text/html,application/json"}


@dataclass
class Variant:
    name: str
    price: float | None
    available: bool | None
    sku: str = ""
    url: str = ""


@dataclass
class Page:
    status: str  # ok | not_found | error
    url: str
    name: str = ""
    variants: list = field(default_factory=list)
    images: list = field(default_factory=list)
    text: str = ""
    evidence: str = ""


def _num(x):
    try:
        s = re.sub(r"[^\d.]", "", str(x).replace(",", ""))
        return float(s) if s else None
    except ValueError:
        return None


def _avail(a):
    if a is None:
        return None
    s = str(a).lower().replace(" ", "")
    if "outofstock" in s or "soldout" in s or "discontinued" in s:
        return False
    if "instock" in s or "limitedavailability" in s:
        return True
    return None


def _as_list(x):
    return x if isinstance(x, list) else ([] if x is None else [x])


def _walk(node, out):
    if isinstance(node, list):
        for n in node:
            _walk(n, out)
    elif isinstance(node, dict):
        t = node.get("@type")
        if any(x in ("Product", "ProductGroup") for x in _as_list(t)):
            out.append(node)
        for k in ("@graph", "itemListElement", "mainEntity"):
            if k in node:
                _walk(node[k], out)


def _offer(prod, o):
    price = o.get("price")
    spec = o.get("priceSpecification")
    if price is None and isinstance(spec, dict):
        price = spec.get("price")
    if price is None:
        price = o.get("lowPrice")
    return Variant(
        name=str(o.get("name") or prod.get("name") or ""),
        price=_num(price),
        available=_avail(o.get("availability")),
        sku=str(o.get("sku") or prod.get("sku") or ""),
        url=str(o.get("url") or prod.get("url") or ""),
    )


def _variants_from(prod):
    out = []
    for v in _as_list(prod.get("hasVariant")):
        if isinstance(v, dict):
            out += _variants_from(v)
    for o in _as_list(prod.get("offers")):
        if not isinstance(o, dict):
            continue
        inner = [i for i in _as_list(o.get("offers")) if isinstance(i, dict)]
        if inner:
            out += [_offer(prod, i) for i in inner]
        else:
            out.append(_offer(prod, o))
    return out


def _images(prod):
    imgs = []
    for i in _as_list(prod.get("image")):
        if isinstance(i, dict):
            i = i.get("url")
        if isinstance(i, str):
            imgs.append(i)
    return imgs


def _meta(soup, key):
    tag = soup.find("meta", attrs={"property": key}) or soup.find("meta", attrs={"name": key})
    return tag.get("content") if tag and tag.get("content") else None


def parse_page(html, url):
    soup = BeautifulSoup(html, "html.parser")
    prods = []
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            _walk(json.loads(s.string or s.get_text() or ""), prods)
        except Exception:
            continue
    name, variants, images = "", [], []
    if prods:
        p = prods[0]
        name, variants, images = p.get("name", "") or "", _variants_from(p), _images(p)
    title = _meta(soup, "og:title") or (soup.title.string.strip() if soup.title and soup.title.string else "")
    if not variants:
        price = _meta(soup, "product:price:amount") or _meta(soup, "og:price:amount")
        if price:
            avail = _meta(soup, "product:availability") or _meta(soup, "og:availability")
            variants = [Variant(name or title, _num(price), _avail(avail), url=url)]
    name = name or title
    if not images and _meta(soup, "og:image"):
        images = [_meta(soup, "og:image")]
    for t in soup(["script", "style", "nav", "footer", "header", "noscript", "form"]):
        t.decompose()
    text = re.sub(r"\s+", " ", (soup.find("main") or soup).get_text(" ", strip=True))[:8000]
    return Page("ok", url, name, variants, images, text, f"{len(variants)} variant(s) parsed from page")


def _product_links(html, base):
    soup = BeautifulSoup(html, "html.parser")
    seen, out = set(), []
    for a in soup.find_all("a", href=True):
        href = a["href"].split("#")[0]
        if not re.search(r"/(products?|shop|p)/[^/?#]+", href):
            continue
        full = urljoin(base, href.split("?")[0])
        text = a.get_text(" ", strip=True) or a.get("title") or (a.find("img") or {}).get("alt", "")
        if full in seen or not text:
            continue
        seen.add(full)
        out.append((text[:150], full))
    return out


class Reader:
    def __init__(self):
        self.base = CFG["hsf"]["base_url"].rstrip("/")
        self.delay = CFG["hsf"]["request_delay_seconds"]

    def _get(self, url):
        time.sleep(self.delay)
        return request("GET", url, headers=UA)

    def fetch(self, url) -> Page:
        try:
            r = self._get(url)
        except Exception as e:  # network failure
            return Page("error", url, evidence=str(e))
        if r.status_code in (404, 410):
            return Page("not_found", url, evidence=f"HTTP {r.status_code} on {url}")
        if r.status_code >= 400:
            return Page("error", url, evidence=f"HTTP {r.status_code}")
        return parse_page(r.text, url)

    def search(self, query, limit=5):
        """-> [(title, url)]. Searches HSF catalogue by trying category browsing first,
        then falls back to HTML search. This avoids the broken suggest API and ensures
        products are matched to the correct category/page."""
        b = self.base
        q = quote_plus(query)

        # --- Strategy 1: Browse categories to find matching product ---
        try:
            cats = self.categories()
            for cat_name, cat_url in cats:
                try:
                    r = self._get(f"{cat_url}?s={q}")
                    if r.ok:
                        links = _product_links(r.text, b)
                        if links:
                            # Return only links matching the query
                            matched = [(t, u) for t, u in links if q.lower() in t.lower()]
                            if matched:
                                return matched[:limit]
                except Exception:
                    continue
        except Exception:
            pass

        # --- Strategy 2: HTML search on home page ---
        for path in (f"/?s={q}", f"/search?q={q}", f"/shop?search={q}"):
            try:
                r = self._get(b + path)
                if r.ok:
                    links = _product_links(r.text, b)
                    if links:
                        matched = [(t, u) for t, u in links if q.lower() in t.lower()]
                        if matched:
                            return matched[:limit]
            except Exception:
                continue

        # --- Strategy 3: Category browsing with sub-page search ---
        try:
            cats = self.categories()
            for cat_name, cat_url in cats:
                try:
                    r = self._get(cat_url)
                    if r.ok:
                        # Check if this category has a search or product list
                        links = _product_links(r.text, b)
                        if links:
                            matched = [(t, u) for t, u in links if q.lower() in t.lower()]
                            if matched:
                                return matched[:limit]
                except Exception:
                    continue
        except Exception:
            pass

        return []

    def categories(self):
        """-> [(name, url)] from /collections.json or navigation links."""
        b = self.base
        try:
            r = self._get(f"{b}/collections.json?limit=250")
            if r.ok and "json" in r.headers.get("content-type", ""):
                return [(c["title"], f"{b}/collections/{c['handle']}") for c in r.json().get("collections", [])]
        except Exception:
            pass
        try:
            r = self._get(b)
            soup = BeautifulSoup(r.text, "html.parser")
            seen, out = set(), []
            for a in soup.find_all("a", href=True):
                if re.search(r"/(collections|product-category|category)/[^/?#]+", a["href"]):
                    full = urljoin(b, a["href"].split("?")[0])
                    txt = a.get_text(" ", strip=True)
                    if txt and full not in seen:
                        seen.add(full)
                        out.append((txt[:80], full))
            return out
        except Exception:
            return []
