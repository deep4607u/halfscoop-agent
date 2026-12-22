"""Yoast SEO for products and categories. Only fills MISSING fields - existing SEO is preserved."""
import json

from bs4 import BeautifulSoup

from . import llm
from .config import CFG

SYSTEM = (
    "You write Yoast SEO metadata for an Indian online supplement store. Use ONLY the facts provided. "
    "Never invent ingredients, quantities, benefits, certifications or health/medical claims. "
    "No keyword stuffing; do not include the store name. Return JSON only."
)


def clip(s, n):
    s = " ".join((s or "").split())
    if len(s) <= n:
        return s
    return s[:n].rsplit(" ", 1)[0].rstrip(" ,-|:;")


def clean(html):
    return BeautifulSoup(html or "", "html.parser").get_text(" ", strip=True)


def gen_product_seo(p):
    info = {"name": p["name"], "categories": [c["name"] for c in p.get("categories", [])],
            "short_description": clean(p.get("short_description"))[:600],
            "description": clean(p.get("description"))[:2500]}
    r = llm.ask_json(SYSTEM, json.dumps(info) + (
        '\nReturn {"seo_title": "<=60 chars, brand + product", "meta_description": "<=155 chars, '
        'factual, natural", "focus_keyphrase": "2-4 words, lowercase, must appear in the product name"}'), 500)
    c = CFG["seo"]
    return {"title": clip(r.get("seo_title"), c["title_max"]),
            "metadesc": clip(r.get("meta_description"), c["metadesc_max"]),
            "focuskw": clip((r.get("focus_keyphrase") or "").lower(), 40)}


def seo_products(ctx, limit=None):
    limit = limit or CFG["seo"]["max_products_per_run"]
    done = 0
    for p in ctx.woo.products():
        if done >= limit:
            break
        try:
            cur = ctx.wp.product_seo(p["id"])
            missing = [k for k in ("title", "metadesc", "focuskw") if not cur.get(k)]
            if missing:
                gen = gen_product_seo(p)
                fields = {k: gen[k] for k in missing if gen.get(k)}
                ctx.wp.set_product_seo(p["id"], **fields)
                ctx.notion.changelog(p["name"], p["id"], "SEO update", json.dumps(cur), json.dumps(fields),
                                     p.get("permalink"), "Filled missing Yoast fields",
                                     "Success" if ctx.apply else "Dry run")
                ctx.stats.inc("seo_changes")
                done += 1
            fix_alt_text(ctx, p)
        except Exception as e:
            ctx.stats.err(f"SEO #{p['id']} {p['name']}: {e}")


def fix_alt_text(ctx, p):
    imgs = p.get("images") or []
    if not imgs or all(i.get("alt") for i in imgs):
        return
    new = [{"id": i["id"], "alt": i.get("alt") or (p["name"] if n == 0 else f"{p['name']} - image {n + 1}")}
           for n, i in enumerate(imgs)]
    ctx.woo.update_product(p["id"], {"images": new})
    ctx.notion.changelog(p["name"], p["id"], "Image alt text", "(empty)", "; ".join(i["alt"] for i in new),
                         p.get("permalink"), "Added missing alt text", "Success" if ctx.apply else "Dry run")
    ctx.stats.inc("seo_changes")


def seo_categories(ctx, limit=None):
    limit = limit or CFG["seo"]["max_categories_per_run"]
    done = 0
    for c in ctx.woo.categories():
        if done >= limit:
            break
        if c["slug"] == "uncategorized":
            continue
        try:
            cur = ctx.wp.term_seo(c["id"])
            missing = [k for k in ("title", "metadesc", "focuskw") if not cur.get(k)]
            if not (missing or not (c.get("description") or "").strip()):
                continue
            names = [x["name"] for x in ctx.woo.get("/products", {"category": c["id"], "per_page": 10})]
            r = llm.ask_json(SYSTEM, json.dumps({"category": c["name"], "example_products": names}) + (
                '\nReturn {"seo_title":"<=60 chars","meta_description":"<=155 chars",'
                '"focus_keyphrase":"2-4 words lowercase","description":"60-90 words, neutral, no health claims"}'), 700)
            gen = {"title": clip(r.get("seo_title"), CFG["seo"]["title_max"]),
                   "metadesc": clip(r.get("meta_description"), CFG["seo"]["metadesc_max"]),
                   "focuskw": clip((r.get("focus_keyphrase") or "").lower(), 40)}
            ctx.wp.set_term_seo(c["id"], **{k: gen[k] for k in missing})
            if not (c.get("description") or "").strip() and r.get("description"):
                ctx.woo.update_category(c["id"], {"description": r["description"]})
            ctx.notion.changelog(f"Category: {c['name']}", c["id"], "Category SEO", json.dumps(cur),
                                 json.dumps(gen), None, "Filled missing category SEO",
                                 "Success" if ctx.apply else "Dry run")
            ctx.stats.inc("seo_changes")
            done += 1
        except Exception as e:
            ctx.stats.err(f"Category SEO {c['name']}: {e}")


def run(ctx, limit=None):
    seo_products(ctx, limit)
    seo_categories(ctx)
