"""Publishes ONLY products whose Notion 'Approval status' is Approved."""
import json
from urllib.parse import quote_plus

from . import notion as N
from . import pricing
from .matcher import best_variant, containment, exists_in_catalogue, tokens
from .hsf import _product_links, Page, Variant


def _norm(s):
    return " ".join(sorted(tokens(s.replace("&amp;", "&"))))


def reverify(ctx, v):
    """Re-read the reference page; returns (price, available, margin) or None."""
    if not v.get("ref_url"):
        return None
    page = ctx.reader.fetch(v["ref_url"])
    if page.status != "ok" or not page.variants:
        return None
    text = v.get("match_text") or ""
    hv = best_variant(page.variants, text, page.name) if text else (page.variants[0] if len(page.variants) == 1 else None)
    if not hv or not hv.price:
        return None
    if v["rule"].startswith("A"):
        prop = pricing.propose(hsf_price=hv.price, hsf_url=v["ref_url"])
    else:
        prop = pricing.propose(official_price=hv.price, official_url=v["ref_url"])
    return prop.price, hv.available, prop.margin


def _find_hsf_page_direct(ctx, name):
    """Direct HSF page search with category fallback for publish flow."""
    brand = name.split()[0] if name.split() else ""
    want = tokens(name)
    base = ctx.reader.base

    # Try direct search
    for t, u in ctx.reader.search(name):
        tok_match = containment(want, tokens(t))
        if tok_match >= 0.5:
            pg = ctx.reader.fetch(u)
            if pg.status == "ok" and pg.variants:
                return pg

    # Try category-based paths
    for path in (f"/products/{quote_plus(name.lower().replace(' ', '-'))}",
                 f"/collections/all/products/{quote_plus(name.lower().replace(' ', '-'))}",
                 f"/product/{quote_plus(name.lower().replace(' ', '-'))}"):
        try:
            pg = ctx.reader.fetch(base + path)
            if pg.status == "ok":
                return pg
        except:
            pass

    return None


def _find_official_page_from_brand(ctx, name, brand):
    """Find official brand page for the product."""
    brand_lower = brand.lower()
    brand_urls = {
        "fast&up": "https://www.fastandup.in",
        "as-it-is": "https://asitisnutrition.com",
        "asitis": "https://asitisnutrition.com",
        "as-it-is nutrition": "https://asitisnutrition.com",
        "muscletech": "https://www.muscletech.com",
        "optimum nutrition": "https://www.onindia.com",
        "on": "https://www.onindia.com",
        "muscleblaze": "https://www.muscleblaze.com",
        "nakpro": "https://nakpro.com",
        "avvatar": "https://avvatar.com",
        "wellcore": "https://wellcore.in",
        "wellversed": "https://wellversed.in",
        "nutrabay": "https://nutrabay.com",
        "bigflex": "https://bigflex.in",
        "dna": "https://dnasupplements.in",
        "qnt": "https://qntsport.com",
        "pintola": "https://pintola.in",
        "alpino": "https://alpino.in",
        "black beast": "https://blackbeastnutrition.com",
        "blackbeast": "https://blackbeastnutrition.com",
        "gnc": "https://www.gnc.com",
        "myprotein": "https://www.myprotein.in",
        "healthkart": "https://www.healthkart.com",
        "creatine": None,  # Generic
    }

    base_url = brand_urls.get(brand_lower)
    if not base_url:
        return None

    try:
        search_url = f"{base_url}/search?q={quote_plus(name)}"
        resp = ctx.reader._get(search_url)
        if resp.ok:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(resp.text, 'html.parser')
            for a in soup.find_all('a', href=True):
                href = a['href'].split('#')[0]
                text = a.get_text(' ', strip=True)
                if not text:
                    continue
                if '/product' in href or '/products/' in href:
                    full_url = href if href.startswith('http') else base_url + href
                    tok_match = containment(tokens(name), tokens(text))
                    if tok_match >= 0.5:
                        pg = ctx.reader.fetch(full_url)
                        if pg.status == "ok" and pg.variants:
                            return pg
    except Exception:
        pass
    return None


def _build_variants_from_page(ctx, page, name, base_name, flavour, size, pack):
    """Build variants list from a page, matching by variant text."""
    if not page or not page.variants:
        return None, []

    text = " ".join(x for x in (flavour, size, pack) if x)
    if text:
        hv = best_variant(page.variants, text, page.name)
        if hv and hv.price:
            attrs = {}
            if flavour:
                attrs["Flavour"] = flavour
            if size:
                attrs["Size"] = size
            if pack:
                attrs["Size"] = pack
            return hv, [{"attributes": attrs, "match_text": text, "price": hv.price,
                         "rule": "A: HSF price + uplift" if page.url.startswith("http") and "hsf" in page.url else "B: official price + uplift",
                         "ref_url": page.url, "in_stock": hv.available, "sku": hv.sku,
                         "hsf_price": hv.price, "official_price": hv.price, "margin": None, "flags": []}]

    # Return all variants if no specific match
    variants = []
    for v in page.variants:
        if v.price:
            vtxt = v.name
            attrs = {"Flavour": vtxt} if vtxt else {}
            variants.append({"attributes": attrs, "match_text": vtxt, "price": v.price,
                            "rule": "A: HSF price + uplift" if "hsf" in page.url else "B: official price + uplift",
                            "ref_url": page.url, "in_stock": v.available, "sku": v.sku,
                            "hsf_price": v.price if "hsf" in page.url else None,
                            "official_price": v.price if "hsf" not in page.url else None,
                            "margin": None, "flags": []})
    return page.variants[0] if page.variants else None, variants


def _block(ctx, pg, name, reason):
    p = json.loads(N.get_text(pg, "Payload")) if N.get_text(pg, "Payload") else {}
    if not p.get("variants"):
        reason = f"{reason} (No HSF/Official page match found - check product URL or supplier availability)"
    ctx.notion.update(pg["id"], {"Publish status": N.select("Blocked"), "Flags": N.rich(reason)})
    ctx.notion.notify("Manual attention required", f"Publishing blocked: {name}", reason)
    ctx.stats.flag(f"Publish blocked - {name}: {reason}")


def _find_page_from_source_urls(ctx, urls, name):
    """Try to find product page from Source URLs (Flipkart, Amazon, brand sites)."""
    for url in urls:
        url = url.strip()
        if not url:
            continue
        try:
            pg = ctx.reader.fetch(url)
            if pg.status == "ok" and pg.variants:
                # Verify it's the right product
                want = tokens(name)
                tok_match = containment(want, tokens(pg.name))
                if tok_match >= 0.5:
                    return pg
        except Exception:
            pass
    return None


def publish_one(ctx, pg, cats, existing):
    p = json.loads(N.get_text(pg, "Payload")) or {}
    name = p.get("name") or N.get_text(pg, "Name")
    brand = p.get("brand") or N.get_text(pg, "Brand") or ""
    base_name = p.get("base_name") or name.replace(brand, "").strip()

    # First try category from Payload, then fall back to Notion Category property
    category = p.get("category", "").strip()
    if not category:
        category = N.get_text(pg, "Category").strip()

    cat = cats.get(_norm(category))
    if not cat and not category:
        return _block(ctx, pg, name, "Category missing in both Payload and Notion. Fix in Notion.")
    if not cat:
        return _block(ctx, pg, name, f"Category '{category}' does not exist in WooCommerce - approve it in Category Proposals")
    if exists_in_catalogue(brand, base_name, existing):
        return _block(ctx, pg, name, "A matching product already exists in WooCommerce")

    # If no variants in payload, try to find HSF/official page directly
    variants = p.get("variants", [])
    if not variants:
        # Try Source URLs first (they may have direct product links)
        source_urls = N.get_text(pg, "Source URLs")
        if source_urls:
            urls = [u.strip() for u in source_urls.split("\n") if u.strip()]
            source_page = _find_page_from_source_urls(ctx, urls, name)
            if source_page:
                _, variants = _build_variants_from_page(ctx, source_page, name, base_name,
                                                         p.get("flavour"), p.get("size"), p.get("pack"))
                if variants:
                    p["source_url"] = source_page.url
                    if source_page.images and not p.get("images"):
                        p["images"] = source_page.images[:5]

        # Try HSF first
        if not variants:
            hsf_page = _find_hsf_page_direct(ctx, name)
            if hsf_page:
                _, variants = _build_variants_from_page(ctx, hsf_page, name, base_name,
                                                         p.get("flavour"), p.get("size"), p.get("pack"))
                if variants:
                    p["hsf_url"] = hsf_page.url
                    if hsf_page.images and not p.get("images"):
                        p["images"] = hsf_page.images[:5]

        # Try official brand site if needed
        if not variants and brand:
            off_page = _find_official_page_from_brand(ctx, name, brand)
            if off_page:
                _, variants = _build_variants_from_page(ctx, off_page, name, base_name,
                                                         p.get("flavour"), p.get("size"), p.get("pack"))
                if variants:
                    p["official_url"] = off_page.url
                    if off_page.images and not p.get("images"):
                        p["images"] = off_page.images[:5]

    if not variants:
        return _block(ctx, pg, name, "No variants with verifiable prices found - cannot publish")

    # Re-verify prices
    verified_variants = []
    for v in variants:
        rv = reverify(ctx, v)
        if not rv:
            return _block(ctx, pg, name, f"Could not re-verify price for variant '{v.get('match_text') or 'default'}'")
        price, avail, margin = rv
        if margin is not None and margin <= 0:
            return _block(ctx, pg, name, "Re-verified price would cause a loss")
        verified_variants.append({**v, "price": price, "in_stock": avail})
    if not verified_variants:
        return _block(ctx, pg, name, "No variants passed re-verification - cannot publish")
    variants = verified_variants

    images = []
    for i, src in enumerate(p.get("images", [])[:5]):
        alt = name if i == 0 else f"{name} - image {i + 1}"
        try:
            mid = ctx.wp.upload_image(src, f"{name} {i + 1}", alt) if ctx.apply else None
            images.append({"id": mid} if mid else {"src": src, "alt": alt})
        except Exception:
            images.append({"src": src, "alt": alt})

    def stock(v):
        return "instock" if v["in_stock"] is True else "outofstock"  # unknown never counts as in stock

    body = {"name": name, "status": "publish", "description": p.get("description", ""),
            "short_description": p.get("short_description", ""), "categories": [{"id": cat["id"]}],
            "images": images, "meta_data": [{"key": "_hsf_url", "value": p["hsf_url"]}] if p.get("hsf_url") else []}
    attr_names = list(dict.fromkeys(k for v in variants for k in v["attributes"]))
    variable = len(variants) > 1 and attr_names
    if variable:
        body["type"] = "variable"
        body["attributes"] = [{"name": a, "visible": True, "variation": True,
                               "options": list(dict.fromkeys(v["attributes"].get(a, "") for v in variants if v["attributes"].get(a)))}
                              for a in attr_names]
    else:
        body.update({"type": "simple", "regular_price": str(variants[0]["price"]), "stock_status": stock(variants[0])})

    res = ctx.woo.create_product(body)
    if not ctx.apply:
        ctx.notion.changelog(name, None, "New product published", "", f"{len(variants)} variant(s)",
                             p.get("hsf_url"), "Approved by user", "Dry run")
        return
    pid = res["id"]
    if variable:
        out = ctx.woo.batch_variations(pid, [{
            "regular_price": str(v["price"]), "stock_status": stock(v),
            "attributes": [{"name": k, "option": val} for k, val in v["attributes"].items()],
            **({"sku": v["sku"]} if v.get("sku") else {})} for v in variants])
        errs = [x for x in out.get("create", []) if x.get("error")]
        if errs:
            ctx.stats.warn(f"{name}: {len(errs)} variation(s) failed: {errs[0]['error'].get('message')}")
    seo = p.get("seo") or {}
    if ctx.wp and any(seo.values()):
        ctx.wp.set_product_seo(pid, title=seo.get("title"), metadesc=seo.get("metadesc"), focuskw=seo.get("focuskw"))
    fresh = ctx.woo.product(pid)
    ok = fresh.get("status") == "publish"
    ctx.notion.update(pg["id"], {"Publish status": N.select("Published" if ok else "Failed"),
                                 "Woo product ID": N.number(pid)})
    ctx.notion.changelog(name, pid, "New product published", "", fresh.get("permalink", ""),
                         p.get("hsf_url"), "Approved by user", "Success" if ok else "Failed")
    if ok:
        ctx.stats.inc("published")
        ctx.notion.notify("New product published", name, fresh.get("permalink", ""), fresh.get("permalink"), False)
    else:
        ctx.stats.err(f"{name}: created but not verified as published")


def run(ctx):
    pages = ctx.notion.query("research", {"and": [
        {"property": "Approval status", "select": {"equals": "Approved"}},
        {"or": [{"property": "Publish status", "select": {"equals": "Not published"}},
                {"property": "Publish status", "select": {"equals": "Blocked"}}]}]})
    if not pages:
        return
    cats = {_norm(c["name"]): c for c in ctx.woo.categories()}
    existing = list(ctx.woo.products(status="any"))
    for pg in pages:
        try:
            publish_one(ctx, pg, cats, existing)
        except Exception as e:
            nm = N.get_text(pg, "Name")
            ctx.stats.err(f"Publish '{nm}': {e}")
            ctx.notion.update(pg["id"], {"Publish status": N.select("Failed")})
            ctx.notion.notify("Failed operation", f"Publishing failed: {nm}", str(e))
