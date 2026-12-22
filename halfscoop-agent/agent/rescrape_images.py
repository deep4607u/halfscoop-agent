"""Systematic re-scrape: fetch correct images from brand sites for all products."""
import json
import argparse
import html
import re
from urllib.parse import quote_plus

from . import notion as N
from .config import env
from .ctx import Ctx
from .hsf import Reader
from .woo import Woo
from .wp import WP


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
    "bigmuscles": "https://bigmusclesnutrition.com",
    "fuelone": "https://fuelone.in",
    "doctors choice": "https://doctorschoice.in",
    "dennis james": "https://dennisjames.in",
    "cellucor": "https://cellucor.in",
    "absn": "https://absn.in",
    "absolute nutrition": "https://absolutenutrition.in",
    "api": "https://apinutrition.in",
    "international protein": "https://internationalprotein.in",
    "pintola": "https://pintola.in",
    "davisco": "https://daviscofoods.com",
    "muscle club": "https://muscleclub.in",
    "trueforma": "https://trueforma.in",
}


def decode_html_entities(text):
    """Decode HTML entities like &amp; to &"""
    return html.unescape(text)


def extract_brand(name):
    """Extract brand from product name (first word before space, handling special cases)."""
    name = decode_html_entities(name)
    name_lower = name.lower()
    # Check multi-word brands first - exact match on first word(s)
    # Sort by length descending so "as-it-is nutrition" matches before "as-it-is"
    for brand in sorted(brand_urls.keys(), key=len, reverse=True):
        # Check if name starts with brand or has brand as first word
        if name_lower.startswith(brand + " ") or name_lower == brand:
            return brand
    # Fallback: first word
    return name.split()[0].lower().rstrip("&") if name.split() else ""


def clean_product_name_for_search(name, brand):
    """Remove brand prefix from product name for better search."""
    name = decode_html_entities(name)
    brand = brand.lower()
    # Remove brand prefix (case-insensitive)
    pattern = re.compile(r'^' + re.escape(brand) + r'\s+', re.IGNORECASE)
    return pattern.sub('', name).strip()


def find_product_on_brand_site(reader, brand, name):
    """Search brand site for product, return Page if found."""
    base_url = brand_urls.get(brand.lower())
    if not base_url:
        return None

    from bs4 import BeautifulSoup

    name = decode_html_entities(name)
    # Build search terms: full name, name without brand, key product words
    search_terms = [
        name,
        clean_product_name_for_search(name, brand),
        " ".join(name.split()[1:]) if len(name.split()) > 1 else name,
    ]

    # Add brand-specific fallback terms based on product type
    name_lower = name.lower()
    if "whey" in name_lower:
        search_terms.append("Whey")
    if "creatine" in name_lower:
        search_terms.append("Creatine")
    if "plant" in name_lower and "protein" in name_lower:
        search_terms.append("Plant Protein")
    if "bcaa" in name_lower:
        search_terms.append("BCAA")
    if "pre" in name_lower and "workout" in name_lower:
        search_terms.append("Pre Workout")
    if "mass" in name_lower and "gainer" in name_lower:
        search_terms.append("Mass Gainer")
    if "omega" in name_lower or "fish" in name_lower:
        search_terms.append("Omega 3")
    if "multivitamin" in name_lower:
        search_terms.append("Multivitamin")
    if "glutamine" in name_lower:
        search_terms.append("Glutamine")

    # Deduplicate while preserving order
    seen = set()
    search_terms = [t for t in search_terms if not (t in seen or seen.add(t))]

    # Keywords that identify the product type (must match)
    product_keywords = set(w for w in name_lower.split() if len(w) > 3)

    for term in search_terms:
        if not term.strip():
            continue
        try:
            search_url = f"{base_url}/search?q={quote_plus(term)}"
            resp = reader._get(search_url)
            if not resp.ok:
                continue
            soup = BeautifulSoup(resp.text, 'html.parser')
            for a in soup.find_all('a', href=True):
                href = a['href'].split('#')[0]
                text = a.get_text(' ', strip=True)
                if not text or len(text) < 5:
                    continue
                if '/product' not in href and '/products/' not in href:
                    continue
                full_url = href if href.startswith('http') else base_url + href
                # Match: significant product keywords must overlap
                got = set(w for w in text.lower().split() if len(w) > 3)
                overlap = product_keywords & got
                # Require at least 2 significant word matches, but be lenient for known single-word types
                required = 2
                if len(product_keywords) == 1:
                    required = 1
                if len(overlap) >= required:
                    pg = reader.fetch(full_url)
                    if pg.status == "ok" and pg.variants and pg.images:
                        return pg
        except Exception as e:
            print(f"    Search error for '{term}': {e}")
            pass
    return None


def rescrape(dry_run=True, limit=0, specific_ids=None):
    """Re-scrape images for all products from brand sites."""
    woo = Woo(dry_run=dry_run)
    wp = WP(dry_run=dry_run) if not dry_run else None
    reader = Reader()

    products = list(woo.products(limit=0, status="any"))
    print(f"Total products: {len(products)}")

    if specific_ids:
        products = [p for p in products if p["id"] in specific_ids]
        print(f"Filtered to {len(products)} specific products")

    if limit:
        products = products[:limit]
        print(f"Limited to {limit} products")

    changes = []

    for p in products:
        pid = p["id"]
        name = p["name"]
        current_imgs = p.get("images", [])
        current_count = len(current_imgs)

        brand = extract_brand(name)
        if not brand:
            print(f"  [{pid}] {name}: No brand detected, skipping")
            continue

        print(f"  [{pid}] {name} (brand: {brand}) - current: {current_count} images")

        pg = find_product_on_brand_site(reader, brand, name)

        # Determine if we should clear images
        should_clear = pg is None or not pg.images

        if pg and pg.images:
            print(f"    Found: {pg.name} -> {pg.url}")
            print(f"    Images ({len(pg.images)}): {pg.images[:3]}...")

            # Compare current images with new images
            current_sources = [img.get("src") for img in current_imgs if img.get("src")]
            if pg.images == current_sources:
                print(f"    Images match, no change needed")
                continue

            if dry_run:
                changes.append({
                    "id": pid,
                    "name": name,
                    "brand": brand,
                    "source_url": pg.url,
                    "new_images": pg.images[:5],
                    "old_count": current_count,
                    "new_count": len(pg.images[:5])
                })
            else:
                # Upload new images
                images = []
                for i, src in enumerate(pg.images[:5]):
                    alt = name if i == 0 else f"{name} - image {i + 1}"
                    try:
                        mid = wp.upload_image(src, f"{name} {i + 1}", alt)
                        images.append({"id": mid})
                    except Exception as e:
                        print(f"    Failed to upload {src}: {e}")
                        images.append({"src": src, "alt": alt})

                if images:
                    try:
                        woo.update_product(pid, {"images": images})
                        print(f"    Updated product {pid} with {len(images)} images")
                        changes.append({"id": pid, "name": name, "status": "updated", "count": len(images)})
                    except Exception as e:
                        print(f"    Failed to update product {pid}: {e}")
                        changes.append({"id": pid, "name": name, "status": "failed", "error": str(e)})

        elif should_clear:
            print(f"    No matching page/images found on {brand}, clearing images")
            if dry_run:
                changes.append({
                    "id": pid,
                    "name": name,
                    "brand": brand,
                    "status": "would_clear"
                })
            else:
                try:
                    woo.update_product(pid, {"images": []})
                    print(f"    Cleared images for {pid}")
                    changes.append({"id": pid, "name": name, "status": "cleared"})
                except Exception as e:
                    print(f"    Failed to clear images for {pid}: {e}")
                    changes.append({"id": pid, "name": name, "status": "failed", "error": str(e)})

    if dry_run and changes:
        print(f"\n=== DRY RUN SUMMARY ===")
        print(f"Products processed: {len(changes)}")
        for c in changes:
            if c.get("status") == "would_clear":
                print(f"  [{c['id']}] {c['name']}: No official images found -> WOULD CLEAR IMAGES")
            else:
                print(f"  [{c['id']}] {c['name']}: {c['old_count']} -> {c['new_count']} images (from {c['source_url']})")
        print(f"\nRun with --apply to execute changes")
    elif not dry_run:
        updated = [c for c in changes if c.get("status") == "updated"]
        failed = [c for c in changes if c.get("status") == "failed"]
        print(f"\n=== RESULTS ===")
        print(f"Updated: {len(updated)}")
        print(f"Failed: {len(failed)}")

    return changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Re-scrape product images from brand sites")
    parser.add_argument("--apply", action="store_true", help="Actually update WooCommerce (default: dry run)")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of products to process")
    parser.add_argument("--ids", nargs="+", type=int, help="Specific product IDs to update")
    args = parser.parse_args()

    rescrape(dry_run=not args.apply, limit=args.limit, specific_ids=args.ids)