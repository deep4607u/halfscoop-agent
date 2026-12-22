"""Catalogue monitoring: supplier price + stock sync for existing WooCommerce products."""
import hashlib
import json
from datetime import datetime

from . import llm, pricing
from .config import CFG, ROOT
from .matcher import best_variant, sizes_compatible
from .woo import Woo

MATCH_SYSTEM = (
    "You match a store product to supplier catalogue candidates. Declare a match ONLY if brand, "
    "product line and formulation are identical (pack size or flavour may differ only if the store "
    "product could be a variable parent). When unsure, return null. Return JSON only."
)


def plan_price_stock(regular, sale, stock, manage_stock, variant):
    """Pure decision logic. Returns (woo_changes, notes, events[(type, old, new)])."""
    changes, notes, events = {}, [], []
    if variant.price:
        prop = pricing.propose(hsf_price=variant.price)
        if prop.margin is not None and prop.margin <= 0:
            notes.append(prop.flags[0])
        new = prop.price
        if sale:
            notes.append("Sale price active - regular price left unchanged")
        elif not regular or abs(float(regular) - new) > 0.001:
            changes["regular_price"] = str(new)
            events.append(("Price", regular or "", str(new)))
    else:
        notes.append("Supplier price not found on page")
    if variant.available is None:
        notes.append("Supplier availability unclear")
    elif manage_stock is True:
        notes.append("Stock is quantity-managed - status not changed")
    else:
        want = "instock" if variant.available else "outofstock"
        if want != stock:
            changes["stock_status"] = want
            events.append(("Stock", stock, want))
    return changes, notes, events


def find_supplier_url(p, reader):
    cands = reader.search(p["name"])
    if not cands:
        return None
    prompt = json.dumps({
        "store_product": p["name"],
        "candidates": [{"index": i, "title": t, "url": u} for i, (t, u) in enumerate(cands)],
        "answer_schema": {"index": "int|null", "confidence": "high|medium|low", "reason": "str"}})
    r = llm.ask_json(MATCH_SYSTEM, prompt, 400)
    i = r.get("index")
    if isinstance(i, int) and 0 <= i < len(cands) and r.get("confidence") == "high":
        return cands[i][1]
    return None


def _verified(fresh, changes):
    for k in ("regular_price", "stock_status"):
        if k in changes:
            if k == "regular_price":
                if abs(float(fresh.get(k) or 0) - float(changes[k])) > 0.001:
                    return False
            elif fresh.get(k) != changes[k]:
                return False
    return True


def _record(ctx, p, events, url, reason, result, label=""):
    name = p["name"] + (f" [{label}]" if label else "")
    thr = CFG["monitor"]["price_change_alert_percent"]
    for typ, old, new in events:
        ctx.notion.changelog(name, p["id"], f"{typ} update", old, new, url, reason, result)
        if typ == "Price":
            ctx.stats.inc("price_changes")
            try:
                if old and abs(float(new) - float(old)) / float(old) * 100 >= thr:
                    ctx.notion.notify("Important supplier price change", f"{name}: Rs {old} -> Rs {new}",
                                      reason, url)
            except ValueError:
                pass
        else:
            ctx.stats.inc("stock_changes")
            if new == "instock":
                ctx.notion.notify("Back in stock", f"{name} is back in stock", reason, url, attention=False)
    if events:
        ctx.stats.inc("products_updated")


def _apply_product(ctx, p, changes, events, url, reason, label=""):
    if not changes:
        return
    ctx.woo.update_product(p["id"], changes)
    result = "Dry run"
    if ctx.apply:
        result = "Success" if _verified(ctx.woo.product(p["id"]), changes) else "Failed"
        if result == "Failed":
            ctx.stats.err(f"#{p['id']} {p['name']}: change not verified after write")
            ctx.notion.notify("Failed operation", f"Verification failed for {p['name']}", str(changes))
    _record(ctx, p, events, url, reason, result, label)


def _apply_variation(ctx, p, v, changes, events, url, reason, label):
    if not changes:
        return
    ctx.woo.update_variation(p["id"], v["id"], changes)
    result = "Dry run"
    if ctx.apply:
        fresh = ctx.woo.get(f"/products/{p['id']}/variations/{v['id']}")
        result = "Success" if _verified(fresh, changes) else "Failed"
        if result == "Failed":
            ctx.stats.err(f"#{p['id']} variation {v['id']}: change not verified after write")
    _record(ctx, p, events, url, reason, result, label)


def _set_out_of_stock(ctx, p, url, reason):
    if p["type"] == "variable":
        for v in ctx.woo.variations(p["id"]):
            if v.get("stock_status") != "outofstock" and v.get("manage_stock") is not True:
                _apply_variation(ctx, p, v, {"stock_status": "outofstock"},
                                 [("Stock", v.get("stock_status"), "outofstock")], url, reason,
                                 " ".join(a.get("option", "") for a in v.get("attributes", [])))
    elif p.get("stock_status") != "outofstock" and p.get("manage_stock") is not True:
        _apply_product(ctx, p, {"stock_status": "outofstock"},
                       [("Stock", p.get("stock_status"), "outofstock")], url, reason)


def _handle_missing(ctx, p, url, page, missing):
    missing += 1
    thr = CFG["monitor"]["discontinued_after_missing_days"]
    reason = f"Supplier page missing ({page.evidence}); day {missing}"
    _set_out_of_stock(ctx, p, url, reason)
    ctx.woo.update_product(p["id"], {"meta_data": [{"key": "_hsf_missing_count", "value": str(missing)}]})
    if missing == thr:
        ctx.notion.notify(
            "Possible discontinued product", f"{p['name']} - supplier page missing {missing} days running",
            f"Evidence: {page.evidence}. Kept published and marked Out of Stock. Needs your decision.", url)
        ctx.stats.flag(f"#{p['id']} {p['name']}: possibly discontinued (page missing {missing} days)")


def audit_content(ctx, p):
    if not p.get("images"):
        ctx.stats.flag(f"#{p['id']} {p['name']}: no product image")
    if not (p.get("description") or "").strip():
        ctx.stats.flag(f"#{p['id']} {p['name']}: empty description")
    if all(c.get("slug") == "uncategorized" for c in p.get("categories", [])):
        ctx.stats.flag(f"#{p['id']} {p['name']}: only in Uncategorized")


def _image_hash(img):
    """Generate a hash to identify unique images by URL."""
    return hashlib.md5((img.get("src") or img).encode() if isinstance(img, dict) else img.encode() if img else "").hexdigest()


def _images_changed(p, page):
    """Detect if images on HSF page differ from WooCommerce product images."""
    if not page.images:
        return False, []
    old_hashes = {_image_hash(img) for img in p.get("images", [])}
    new_hashes = {_image_hash(img) for img in page.images}
    # Compare full hashes to avoid collisions from truncated MD5 prefixes
    return old_hashes != new_hashes, page.images


def process_product(ctx, p):
    pid, stats = p["id"], ctx.stats
    stats.inc("audited")
    audit_content(ctx, p)
    url = Woo.get_meta(p, "_hsf_url")
    new_meta = []
    if not url:
        url = find_supplier_url(p, ctx.reader)
        if not url:
            stats.flag(f"#{pid} {p['name']}: supplier match not verified - left unchanged")
            return
        new_meta.append({"key": "_hsf_url", "value": url})
    page = ctx.reader.fetch(url)
    missing = int(Woo.get_meta(p, "_hsf_missing_count", 0) or 0)
    if page.status == "error":
        stats.warn(f"#{pid} {p['name']}: supplier page error ({page.evidence})")
        return
    if page.status == "not_found":
        _handle_missing(ctx, p, url, page, missing)
        return
    if missing:
        new_meta.append({"key": "_hsf_missing_count", "value": "0"})
    if not page.variants:
        stats.flag(f"#{pid} {p['name']}: no price/stock found on supplier page")
        return

    reason = "Supplier sync (HSF)"

    # --- Handle image updates ---
    img_changed, new_images = _images_changed(p, page)
    image_changes = {}
    if img_changed and new_images:
        if ctx.wp:
            uploaded = []
            for i, src in enumerate(new_images[:5]):
                alt = f"{p.get('name', '')} image {i+1}"
                try:
                    mid = ctx.wp.upload_image(src, alt, alt) if ctx.apply else None
                    if mid:
                        uploaded.append({"id": mid})
                    else:
                        # Image download failed (e.g. Cloudflare protection);
                        # keep original src reference and flag for manual review
                        uploaded.append({"src": src, "alt": alt, "_download_failed": True})
                        stats.flag(f"#{pid} {p['name']} image {i+1}: remote image download failed - check {src}")
                except Exception as e:
                    uploaded.append({"src": src, "alt": alt, "_download_failed": True})
                    stats.flag(f"#{pid} {p['name']} image {i+1}: download error {e}")
            if uploaded:
                # Filter out failed downloads; if all failed, still upload with src refs
                success_uploaded = [u for u in uploaded if not u.get("_download_failed")]
                failed_uploaded = [u for u in uploaded if u.get("_download_failed")]
                image_changes = {"images": uploaded}
                stats.inc("images_updated")
                if failed_uploaded and ctx.apply:
                    # Log summary of failed images for manual review
                    names = "; ".join(u.get("alt", "unknown") for u in failed_uploaded)
                    ctx.notion.notify(
                        "Image download failed",
                        f"{p['name']}: {len(failed_uploaded)} image(s) could not be auto-uploaded: {names}",
                        f"Original URLs: {'; '.join(u.get('src', '') for u in failed_uploaded)}"
                    )
        else:
            stats.flag(f"#{pid} {p['name']}: images changed but no WP configured")

    if p["type"] == "variable":
        changes_made = bool(image_changes)
        for v in ctx.woo.variations(pid):
            label = " ".join(a.get("option", "") for a in v.get("attributes", []))
            hv = best_variant(page.variants, label, page.name)
            if not hv:
                stats.flag(f"#{pid} {p['name']} [{label}]: no exact supplier variant match")
                continue
            vch, notes, ev = plan_price_stock(v.get("regular_price"), v.get("sale_price"),
                                              v.get("stock_status"), v.get("manage_stock"), hv)
            for n in notes:
                stats.flag(f"#{pid} {p['name']} [{label}]: {n}")
            if vch:
                _apply_variation(ctx, p, v, vch, ev, url, reason, label)
                changes_made = True
        if new_meta:
            ctx.woo.update_product(pid, {"meta_data": new_meta})
        if image_changes:
            ctx.woo.update_product(pid, image_changes)
            changes_made = True
        if changes_made:
            stats.inc("products_updated")
        return

    if len(page.variants) == 1:
        hv = page.variants[0]
        if sizes_compatible(p["name"], f"{hv.name} {page.name}") is False:
            stats.flag(f"#{pid} {p['name']}: pack size differs from supplier page - skipped")
            return
    else:
        hv = best_variant(page.variants, p["name"], page.name, min_tok=0.7)
        if not hv:
            stats.flag(f"#{pid} {p['name']}: no exact supplier variant match")
            return
    ch, notes, ev = plan_price_stock(p.get("regular_price"), p.get("sale_price"),
                                     p.get("stock_status"), p.get("manage_stock"), hv)
    for n in notes:
        stats.flag(f"#{pid} {p['name']}: {n}")
    if new_meta:
        ch["meta_data"] = new_meta
    if image_changes:
        ch.update(image_changes)
    _apply_product(ctx, p, ch, ev, url, reason)


def run(ctx, limit=0):
    lim = limit or CFG["monitor"]["max_products_per_run"]
    products = list(ctx.woo.products(lim))
    bdir = ROOT / "backups"
    bdir.mkdir(exist_ok=True)
    (bdir / f"products-{datetime.now():%Y%m%d-%H%M}.json").write_text(json.dumps(products))
    for p in products:
        try:
            process_product(ctx, p)
        except Exception as e:
            ctx.stats.err(f"#{p['id']} {p['name']}: {e}")
    if ctx.stats.errors:
        ctx.notion.notify("Failed operation", f"{len(ctx.stats.errors)} errors in catalogue monitoring",
                          "\n".join(ctx.stats.errors[:20]))
