"""Daily product research: Claude + web search finds candidates; HSF / official pages are then read
DIRECTLY by code so every price in the recommendation is verified, not model-reported."""
import json
from urllib.parse import quote_plus

from . import llm, pricing
from . import notion as N
from .config import CFG
from .matcher import best_variant, containment, exists_in_catalogue, parent_key, tokens
from .seo import clip
from .official_images import fetch_official_images_sync

SYSTEM = (
    "You are a product-research analyst for HalfScoop, an Indian online supplement store. Use web search. "
    "Report only facts you actually found on a source page; every item needs source URLs. Never invent "
    "prices, ratings, review counts or URLs - use null when not found. Popularity is EVIDENCE, not sales: "
    "state exactly what you saw (e.g. 'Flipkart 4.4 stars, 12.3k ratings, Bestseller badge') and a "
    "confidence of low, medium or high. Return JSON only."
)

SCHEMA = (
    '[{"brand":"","base_name":"product name WITHOUT flavour or size","category":"MUST be one of the store '
    'categories given in the prompt - choose the closest fit, never empty","flavour":null,"size":"e.g. 2 lb or 1 kg","pack":null,'
    '"official_url":"brand website product page or null","marketplace":[{"site":"Flipkart","url":"",'
    '"price_inr":null,"rating":null,"rating_count":null}],"popularity_evidence":"",'
    '"popularity_confidence":"low|medium|high","competitor_price_inr":null,"competitor_url":null}]'
)

DESC_SYSTEM = (
    "You write WooCommerce product descriptions for HalfScoop, an Indian gym supplement store in Delhi/NCR. "
    "Use ONLY facts present in the SOURCE TEXT. Never invent ingredients, quantities, certifications, "
    "health claims, lab results, flavours, serving sizes or allergens. If a detail is missing from the "
    "source text, use 'Not specified in source' as the value. Return JSON only."
)
DESC_SCHEMA = (
    '\nReturn {"short_description": "<=40 words plain text - main benefit, second benefit", '
    '"description": "FULL PRODUCT DESCRIPTION IN THIS EXACT TEMPLATE FORMAT:\n'
    '[Product name]: [main benefit], [second benefit]\n\n'
    '[Intro: 2-3 sentences about what the product is and who it helps.]\n\n'
    'Why choose [product]?\n'
    '[Label 1]: [One sentence.]\n'
    '[Label 2]: [One sentence.]\n'
    '[Label 3]: [One sentence.]\n'
    '[Label 4]: [One sentence.]\n\n'
    "What's inside?\n"
    '[All ingredients as ONE paragraph.]\n\n'
    'Who is it for?\n'
    '[One short paragraph.]\n\n'
    'How to use\n'
    '[Serving size, timing and mixing instructions.]\n\n'
    'Important information\n'
    'This product contains [allergens]. It is not for people under 18, pregnant or breastfeeding women, '
    'or people with medical conditions unless a doctor approves it. It is a food supplement and not a medicine.\n\n'
    'Delivery and returns\n'
    'We deliver in Delhi / NCR. Delivery is free, in 3-4 working days. Prepaid orders can be returned '
    'under our return policy. Cash on Delivery orders are non-returnable.\n\n'
    'FAQs\n'
    'Q. [Question 1]\n'
    'A. [Answer 1.]\n'
    'Q. [Question 2]\n'
    'A. [Answer 2.]\n'
    'Q. [Question 3]\n'
    'A. [Answer 3.]\n'
    'Q. [Question 4]\n'
    'A. [Answer 4.]\n'
    'Q. [Question 5]\n'
    'A. [Answer 5.]\n\n'
    'SEO\n'
    'Focus keyword: [one main keyword]\n'
    'Meta title: [under 60 characters, includes the focus keyword]\n'
    'Meta description: [under 155 characters, includes the focus keyword and a reason to click]\n'
    'Slug: [short, lowercase, words separated by hyphens, includes the focus keyword]"}'
)

_RANK = {"low": 0, "medium": 1, "high": 2}


def prompt(batch, n, cats, exclude):
    return (
        f"Find {n} NEW candidate supplement products for an Indian online store.\n"
        f"Focus: {batch['focus']}\n"
        f"You MUST give every product a 'category' chosen EXACTLY from this list (never empty, never a new name): "
        f"{json.dumps(cats)}\n"
        f"Do NOT return any of these (already researched or already in the store): {json.dumps(exclude[:150])}\n"
        f"Give one array element per product VARIANT (flavour/size). Return JSON matching:\n{SCHEMA}"
    )


def group_items(items):
    groups = {}
    for it in items:
        brand, base = (it.get("brand") or "").strip(), (it.get("base_name") or "").strip()
        if not brand or not base:
            continue
        g = groups.setdefault(parent_key(brand, base), {
            "brand": brand, "base_name": base, "category": it.get("category") or "", "items": [],
            "evidence": [], "conf": "low", "competitor": None, "market": []})
        vk = (tokens(it.get("flavour") or ""), tokens(it.get("size") or ""))
        if all((tokens(x.get("flavour") or ""), tokens(x.get("size") or "")) != vk for x in g["items"]):
            g["items"].append(it)
        if it.get("popularity_evidence") and it["popularity_evidence"] not in g["evidence"]:
            g["evidence"].append(it["popularity_evidence"])
        c = (it.get("popularity_confidence") or "low").lower()
        if _RANK.get(c, 0) > _RANK[g["conf"]]:
            g["conf"] = c
        g["competitor"] = g["competitor"] or it.get("competitor_price_inr")
        g["market"] += [m for m in (it.get("marketplace") or []) if m.get("url")]
    return list(groups.values())


def _pick(page, text):
    if not page or not page.variants:
        return None
    if text:
        return best_variant(page.variants, text, page.name)
    return page.variants[0] if len(page.variants) == 1 else None


def _find_hsf_page(ctx, name, variants):
    """Find HSF page with relaxed matching and category fallback."""
    want = tokens(name)
    brand = name.split()[0].lower() if name.split() else ""

    # First try direct search with relaxed matching
    for t, u in ctx.reader.search(name):
        tok_match = containment(want, tokens(t))
        if tok_match >= 0.7:  # Relaxed from 0.8
            pg = ctx.reader.fetch(u)
            if pg.status == "ok" and pg.variants:
                return pg
        if tok_match >= 0.5:  # Even looser as last resort
            pg = ctx.reader.fetch(u)
            if pg.status == "ok":
                return pg

    # Try category-based search by fetching category pages and checking product links
    base = ctx.reader.base
    for cat_name, cat_url in ctx.reader.categories():
        try:
            resp = ctx.reader._get(cat_url)
            if resp.ok:
                from .hsf import _product_links
                links = _product_links(resp.text, base)
                for link_title, link_url in links:
                    tok_match = containment(want, tokens(link_title))
                    if tok_match >= 0.5:
                        pg = ctx.reader.fetch(link_url)
                        if pg.status == "ok":
                            return pg
        except Exception:
            pass

    # Try direct product URL patterns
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


def _find_official_page(ctx, name, brand, base_name):
    """Find official brand site page for the product."""
    brand_lower = brand.lower()
    brand_urls = {
        "fast&up": "https://www.fastandup.in",
        "as-it-is": "https://asitisnutrition.com",
        "asitis": "https://asitisnutrition.com",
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
        "creatine": None,  # Generic
    }

    base_url = brand_urls.get(brand_lower)
    if not base_url:
        return None

    try:
        # Try search on brand site
        search_url = f"{base_url}/search?q={quote_plus(base_name)}"
        resp = ctx.reader._get(search_url)
        if resp.ok:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(resp.text, 'html.parser')
            # Look for product links in search results
            for a in soup.find_all('a', href=True):
                href = a['href'].split('#')[0]
                text = a.get_text(' ', strip=True)
                if not text:
                    continue
                # Check if this looks like a product page
                if '/product' in href or '/products/' in href:
                    full_url = href if href.startswith('http') else base_url + href
                    # Verify it matches our product
                    tok_match = containment(tokens(base_name), tokens(text))
                    if tok_match >= 0.5:
                        return full_url
    except Exception:
        pass
    return None


def _fetch_official_page(ctx, url):
    """Fetch and parse official brand page for price and availability."""
    try:
        pg = ctx.reader.fetch(url)
        if pg.status == "ok" and pg.variants:
            return pg
    except Exception:
        pass
    return None


def analyse(ctx, g):
    name = f"{g['brand']} {g['base_name']}"
    want = tokens(name)
    # Improved HSF page finding with relaxed matching
    hsf_page = _find_hsf_page(ctx, name, None)

    # Try to find official brand page if not provided by LLM
    brand = g.get("brand", "")
    base_name = g.get("base_name", "")
    official_url = _find_official_page(ctx, name, brand, base_name)

    # Fetch and parse official page if found
    off = {}
    for it in g["items"]:
        u = it.get("official_url") or official_url
        if u and u not in off:
            pg = _fetch_official_page(ctx, u)
            ok = pg and pg.status == "ok" and containment(tokens(g["base_name"]), tokens(pg.name + " " + u)) >= 0.8
            off[u] = pg if ok else None

    variants, flags, urls = [], [], []
    market_pages = {}
    for m in g["market"]:
        url = m.get("url")
        if url and url not in market_pages:
            pg = ctx.reader.fetch(url)
            if pg.status == "ok" and pg.variants:
                market_pages[url] = pg

    for it in g["items"]:
        text = " ".join(x for x in (it.get("flavour"), it.get("size"), it.get("pack")) if x)
        hv = _pick(hsf_page, text)
        ou = it.get("official_url")
        ov = _pick(off.get(ou), text)

        # Fallback: try marketplace pages if no price found from HSF or official sources
        mp = None
        mp_page = None
        if market_pages and (hv is None or ov is None):
            all_market_pages = list(market_pages.values())
            for item_name in [text, it.get("flavour") or "", it.get("size") or ""]:
                if not item_name:
                    continue
                for page in all_market_pages:
                    if mp is None:
                        mp = best_variant(page.variants, item_name, page.name, min_tok=0.85)
                    if mp is None:
                        # Try even looser matching for this page
                        mp = best_variant(page.variants, item_name, page.name, min_tok=0.7)
                    if mp:
                        mp_page = page
                        break
                if mp:
                    break

        market_url = mp_page.url if mp_page else ""
        prop = pricing.propose(hsf_price=hv.price if hv else None, official_price=ov.price if ov else None,
                               market_price=mp.price if mp else None, market_url=market_url,
                               official_url=ou or "", hsf_url=hsf_page.url if hsf_page else "")
        vf = list(prop.flags)
        if hsf_page and not hv:
            vf.append("Variant not found on HSF page")
        if mp and not hv and not ov:
            vf.append("Used marketplace price as fallback")
        if prop.price is None:
            flags.append(f"[{text or 'default'}] " + "; ".join(vf))
            continue
        attrs = {k: v for k, v in (("Flavour", it.get("flavour")), ("Size", it.get("size") or it.get("pack"))) if v}
        ref_url = (hsf_page.url if hv else (market_url if mp else ou)) or ""
        variants.append({"attributes": attrs, "match_text": text, "price": prop.price, "rule": prop.rule,
                         "ref_url": ref_url, "in_stock": (hv.available if hv else (mp.available if mp else (ov.available if ov else None))),
                         "sku": hv.sku if hv else (mp.sku if mp else ""), "hsf_price": hv.price if hv else None,
                         "official_price": ov.price if ov else None, "margin": prop.margin, "flags": vf})
        flags += [f"[{text or 'default'}] {f}" for f in vf]
        urls += [ref_url, market_url][0:1]

    pages = [p for p in off.values() if p] + ([hsf_page] if hsf_page else [])
    images = []
    for p in pages:
        for i in p.images:
            if i not in images:
                images.append(i)

    # Try to fetch official brand images if enabled
    if CFG.get("official_images", {}).get("enabled", False):
        try:
            official_result = fetch_official_images_sync(name)
            if official_result.success and official_result.images:
                # Prepend official images so they're used first
                images = official_result.images + images
                flags.append(f"Official brand images fetched: {len(official_result.images)} images")
            else:
                flags.append(f"Official image fetch failed: {official_result.error}")
        except Exception as e:
            flags.append(f"Official image fetch error: {e}")

    src_text = next((p.text for p in pages if len(p.text) > 300), "")
    desc = {}
    if src_text:
        try:
            desc = llm.ask_json(DESC_SYSTEM, json.dumps({"product": name, "source_text": src_text[:5000]}) + DESC_SCHEMA, 1500)
        except Exception as e:
            flags.append(f"Description generation failed: {e}")
    else:
        flags.append("No official product text found - description not generated")
    flags.append("Images come from supplier/official pages - approving confirms reuse is permitted")
    for m in g["market"]:
        urls.append(m["url"])

    return {"name": name, "hsf_page": hsf_page, "variants": variants, "flags": flags, "images": images[:6],
            "desc": desc, "urls": [u for u in dict.fromkeys(urls) if u], "market_pages": market_pages}


def recommendation(a, g):
    if not a["variants"]:
        return "Skip"
    if any(f.startswith("LOSS") for v in a["variants"] for f in v["flags"]):
        return "Skip"
    if g["conf"] in ("medium", "high") and any(v["rule"].startswith("A") for v in a["variants"]):
        return "Recommend"
    if g["conf"] in ("medium", "high") and any(v["rule"].startswith("B") or v["rule"].startswith("C") for v in a["variants"]):
        return "Maybe"
    return "Maybe"


def save(ctx, g, a, rec):
    v = a["variants"]
    avail = "Not on HSF"
    if a["hsf_page"]:
        stocks = [x["in_stock"] for x in v]
        avail = "In stock" if any(s is True for s in stocks) else ("Out of stock" if stocks and all(s is False for s in stocks) else "Unknown")
    d = a["desc"]
    desc_full = d.get("description", "")
    short_desc = d.get("short_description", "")

    # Parse SEO fields from the description (they're at the end in the new format)
    seo_title = ""
    seo_metadesc = ""
    seo_focuskw = ""
    seo_slug = ""
    if desc_full:
        for line in desc_full.split("\n"):
            if line.startswith("Focus keyword:"):
                seo_focuskw = line.replace("Focus keyword:", "").strip()
            elif line.startswith("Meta title:"):
                seo_title = line.replace("Meta title:", "").strip()
            elif line.startswith("Meta description:"):
                seo_metadesc = line.replace("Meta description:", "").strip()
            elif line.startswith("Slug:"):
                seo_slug = line.replace("Slug:", "").strip()

    payload = {
        "name": a["name"], "brand": g["brand"], "base_name": g["base_name"], "category": g["category"],
        "short_description": short_desc, "description": desc_full,
        "images": a["images"], "variants": v,
        "hsf_url": a["hsf_page"].url if a["hsf_page"] else "",
        "seo": {"title": clip(seo_title, CFG["seo"]["title_max"]),
                "metadesc": clip(seo_metadesc, CFG["seo"]["metadesc_max"]),
                "focuskw": clip((seo_focuskw or "").lower(), 40),
                "slug": seo_slug}}
    margins = [x["margin"] for x in v if x["margin"] is not None]
    props = {
        "Name": N.title(a["name"]), "Brand": N.rich(g["brand"]), "Category": N.rich(g["category"]),
        "Variant": N.rich("; ".join(x["match_text"] or "default" for x in v)), "Research date": N.date(),
        "Sources": N.rich("Claude web research; HSF and official pages read directly"),
        "HSF price": N.number(min([x["hsf_price"] for x in v if x["hsf_price"]], default=None)),
        "Official price": N.number(min([x["official_price"] for x in v if x["official_price"]], default=None)),
        "Proposed price": N.number(min([x["price"] for x in v], default=None)),
        "Supplier availability": N.select(avail), "Competitor price": N.number(g["competitor"]),
        "Popularity evidence": N.rich(" | ".join(g["evidence"])),
        "Popularity confidence": N.select(g["conf"].capitalize()),
        "Estimated margin": N.number(min(margins) if margins else None),
        "Recommendation": N.select("Needs category") if not g["category"] else N.select(rec),
        "Approval status": N.select("Pending") if g["category"] else N.select("Not needed"),
        "Publish status": N.select("Not published"), "Source URLs": N.rich("\n".join(a["urls"])),
        "Flags": N.rich("\n".join(a["flags"])), "Pricing rule": N.rich("; ".join(dict.fromkeys(x["rule"] for x in v))),
        "Payload": N.rich(json.dumps(payload))}
    note = ("Set 'Approval status' to Approved to publish this product on the next run. Approving confirms "
            "the listed sources and images are OK to use. Rejected products are never published.")
    ctx.notion.safe_create("research", props, N.paragraphs(note))


def _norm_cat(s):
    return " ".join(sorted(tokens((s or "").replace("&amp;", "&"))))


def _validate_categories(items, cats, st, batch_name, retry_fn=None):
    """Ensure every item's category is a non-empty string in the store category list."""
    if not isinstance(items, list):
        return items
    retry_fn = retry_fn or llm.research_json
    valid = {_norm_cat(c) for c in cats}
    good, bad = [], []
    for it in items:
        c = _norm_cat(it.get("category") or "")
        (good if c and c in valid else bad).append(it)
    if bad:
        try:
            retry = retry_fn(SYSTEM,
                "The following researched supplement products have an invalid or empty 'category'. "
                f"Reassign each one a category EXACTLY from this list: {json.dumps(cats)}. "
                f"Return the same JSON array with categories fixed:\n{json.dumps(bad)}")
            fixed_map = {it.get("base_name"): it.get("category") for it in (retry if isinstance(retry, list) else [])}
            for it in bad:
                new_cat = fixed_map.get(it.get("base_name"), "")
                if _norm_cat(new_cat) in valid:
                    it["category"] = new_cat
                    good.append(it)
                else:
                    it["category"] = ""
                    it["needs_category"] = True
                    good.append(it)
        except Exception as e:
            st.warn(f"Category retry failed: {e}")
            for it in bad:
                it["category"] = ""
                it["needs_category"] = True
                good.append(it)
        st.warn(f"Research batch '{batch_name}': {len(bad)} item(s) had invalid category")
    return good


def run(ctx, count=None):
    st = ctx.stats
    cats = [c["name"] for c in ctx.woo.categories()]
    existing = list(ctx.woo.products(status="any"))
    seen = [N.get_text(pg, "Name") for pg in ctx.notion.query("research", limit=300)]
    exclude = [p["name"] for p in existing[:80]] + seen
    batches = CFG["research"]["batches"]
    total = count or CFG["research"]["candidates_per_run"]
    scale = total / sum(b["count"] for b in batches)
    raw = []
    for b in batches:
        n = max(1, round(b["count"] * scale))
        try:
            items = llm.research_json(SYSTEM, prompt(b, n, cats, exclude))
            raw += _validate_categories(items, cats, st, b["name"])
        except Exception as e:
            st.err(f"Research batch '{b['name']}' failed: {e}")
    groups = group_items(raw)
    st.inc("researched", len(groups))
    new_titles = []
    for g in groups:
        name = f"{g['brand']} {g['base_name']}"
        try:
            if ctx.notion.find_by_title("research", name):
                continue
            hit = exists_in_catalogue(g["brand"], g["base_name"], existing)
            if hit:
                props = {"Name": N.title(name), "Brand": N.rich(g["brand"]), "Category": N.rich(g["category"]),
                         "Research date": N.date(), "Recommendation": N.select("Skip"),
                         "Approval status": N.select("Not needed"), "Publish status": N.select("Not published"),
                         "Flags": N.rich(f"Already in store: #{hit['id']} {hit['name']}"),
                         "Woo product ID": N.number(hit["id"])}
                ctx.notion.safe_create("research", props)
                continue
            a = analyse(ctx, g)
            rec = recommendation(a, g)
            if not (g.get("category") or "").strip():
                a["flags"].append("Needs category: no valid store category from research - pick one in Notion before approving")
                rec = "Needs category"
            # Don't save products that have no variants and are skipped
            if rec == "Skip" and not a["variants"]:
                continue
            save(ctx, g, a, rec)
            if rec in ("Recommend", "Maybe"):
                st.inc("recommended")
                st.inc("awaiting_approval")
                new_titles.append(f"{name} ({rec})")
        except Exception as e:
            st.err(f"Research record '{name}' failed: {e}")
    if new_titles:
        ctx.notion.notify("New products awaiting approval", f"{len(new_titles)} new product(s) need your approval",
                          "\n".join(new_titles))
