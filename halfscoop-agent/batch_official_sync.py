import re
import json
import time
import requests
from difflib import SequenceMatcher
from agent.woo import Woo
from agent.wp import WP

# Official Shopify store domains
SHOPIFY_BRANDS = {
    "nakpro": "nakpro.com",
    "fast&up": "www.fastandup.in",
    "as-it-is": "asitisnutrition.com",
    "asitis": "asitisnutrition.com",
    "trueforma": "trueforma.in",
    "muscle club": "muscleclub.in",
    "bigmuscles": "bigmusclesnutrition.com",
    "pintola": "pintola.in",
    "bigflex": "bigflex.in",
}

def clean_tokens(text):
    text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text.lower())
    return set(w for w in text.split() if len(w) > 2)

def fetch_brand_catalog(domain):
    try:
        url = f"https://{domain}/products.json?limit=250"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        if r.status_code == 200:
            return r.json().get("products", [])
    except Exception as e:
        print(f"  Error fetching catalog from {domain}: {e}")
    return []

def find_best_match(product_name, brand_products):
    p_tokens = clean_tokens(product_name)
    best_item = None
    best_score = 0.0

    for bp in brand_products:
        b_title = bp.get("title", "")
        b_tokens = clean_tokens(b_title)

        # Jaccard overlap on significant tokens
        intersection = p_tokens & b_tokens
        union = p_tokens | b_tokens
        overlap = len(intersection) / len(union) if union else 0.0

        # SequenceMatcher ratio
        ratio = SequenceMatcher(None, product_name.lower(), b_title.lower()).ratio()

        score = (overlap * 0.6) + (ratio * 0.4)
        if score > best_score:
            best_score = score
            best_item = bp

    if best_score >= 0.75:
        return best_item, best_score
    return None, best_score

def run():
    woo = Woo(dry_run=False)
    wp = WP(dry_run=False)

    print("Fetching all WooCommerce products...")
    prods = list(woo.products(limit=0, status="any"))
    print(f"Total products to process: {len(prods)}\n")

    # Pre-fetch all brand catalogs
    catalogs = {}
    for brand_key, domain in SHOPIFY_BRANDS.items():
        if domain not in catalogs:
            print(f"Loading official catalog for {brand_key} ({domain})...")
            catalogs[domain] = fetch_brand_catalog(domain)
            print(f"  Loaded {len(catalogs[domain])} products from {domain}")

    updated = 0
    skipped = 0

    for p in prods:
        pid = p["id"]
        name = p["name"]
        name_lower = name.lower()

        # Detect brand
        matched_domain = None
        for b_key, domain in SHOPIFY_BRANDS.items():
            if b_key in name_lower:
                matched_domain = domain
                break

        if not matched_domain or not catalogs.get(matched_domain):
            continue

        brand_prods = catalogs[matched_domain]
        match, score = find_best_match(name, brand_prods)

        if match:
            images = match.get("images", [])
            img_urls = [img["src"] for img in images if img.get("src")]

            # Take top 3 high-res gallery images
            clean_urls = img_urls[:3]
            if clean_urls:
                print(f"[{pid}] {name}")
                print(f"  -> Matched official: '{match.get('title')}' (score: {score:.2f})")
                print(f"  -> Sourcing {len(clean_urls)} clean official image(s)...")

                media_ids = []
                for i, src in enumerate(clean_urls):
                    try:
                        title = f"{name} {i+1}"
                        mid = wp.upload_image(src, title, name)
                        if mid:
                            media_ids.append({"id": mid})
                    except Exception as e:
                        print(f"    Upload failed for {src}: {e}")

                if media_ids:
                    try:
                        woo.update_product(pid, {"images": media_ids})
                        print(f"  SUCCESS: Assigned {len(media_ids)} image(s) to product {pid}\n")
                        updated += 1
                        time.sleep(0.5)
                        continue
                    except Exception as e:
                        print(f"  Failed to update WooCommerce: {e}\n")

        skipped += 1

    print(f"\n======================================")
    print(f"FINISHED: {updated} products updated with official brand images.")
    print(f"Remaining: {skipped} products.")

if __name__ == "__main__":
    run()
