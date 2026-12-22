import re
import json
import time
import html
import requests
from difflib import SequenceMatcher
from agent.woo import Woo
from agent.wp import WP

MORE_SHOPIFY_BRANDS = {
    "nutrabay": "nutrabay.com",
    "muscletech": "www.muscletech.com",
    "optimum nutrition": "www.onindia.com",
    "on": "www.onindia.com",
    "gnc": "www.gnc.com",
    "myprotein": "www.myprotein.in",
    "healthkart": "www.healthkart.com",
    "avvatar": "avvatar.com",
    "wellcore": "wellcore.in",
    "qnt": "qntsport.com",
    "alpino": "alpino.in",
    "black beast": "blackbeastnutrition.com",
    "blackbeast": "blackbeastnutrition.com",
    "muscleblaze": "www.muscleblaze.com",
    "fuelone": "fuelone.in",
    "as-it-is": "asitisnutrition.com",
    "asitis": "asitisnutrition.com",
    "davisco": "daviscofood.com",
    "trueforma": "trueforma.in",
    "fast&up": "www.fastandup.in",
    "fast&amp;up": "www.fastandup.in",
    "pintola": "pintola.in",
    "bigflex": "bigflex.in",
    "dna": "dnasupplements.in",
    "doctors choice": "doctorschoice.in",
    "dennis james": "dennisjames.in",
    "cellucor": "cellucor.in",
    "absn": "absn.in",
    "absolute nutrition": "absolutenutrition.in",
    "api": "apinutrition.in",
    "international protein": "internationalprotein.in",
}

def clean_tokens(text):
    text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text.lower())
    return set(w for w in text.split() if len(w) > 2)

def fetch_brand_catalog(domain):
    """Fetch product catalog from a brand's Shopify products.json endpoint."""
    try:
        url = f"https://{domain}/products.json?limit=250"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        if r.status_code == 200:
            return r.json().get("products", [])
    except Exception:
        pass
    return []

def run():
    woo = Woo(dry_run=False)
    wp = WP(dry_run=False)

    prods = list(woo.products(limit=0, status="any"))
    missing = [p for p in prods if not p.get("images")]
    print(f"Processing {len(missing)} products still missing images...\n")

    # Working domains with accessible products.json endpoints
    WORKING_DOMAINS = [
        "www.muscletech.com",    # 52 products
        "qntsport.com",          # 92 products
        "trueforma.in",          # 45 products
        "www.fastandup.in",      # 240 products
        "pintola.in",            # 35 products
        "asitisnutrition.com",   # 70 products
    ]
    catalogs = {}
    for domain in WORKING_DOMAINS:
        if domain not in catalogs:
            cat = fetch_brand_catalog(domain)
            if cat:
                catalogs[domain] = cat
                print(f"Loaded {len(cat)} products from {domain}")

    updated = 0
    for p in missing:
        pid = p["id"]
        name = p["name"]
        # Decode HTML entities in the name for brand key matching
        name_decoded = html.unescape(name)
        name_lower = name_decoded.lower()

        # Try to match against working domains using brand key substring match
        matched_domain = None
        for domain in WORKING_DOMAINS:
            for b_key, d in MORE_SHOPIFY_BRANDS.items():
                if d == domain and b_key in name_lower:
                    matched_domain = domain
                    break
            if matched_domain:
                break

        # If no brand key match, try token-based matching against all catalogs
        if not matched_domain:
            best_score = 0.0
            best_item = None
            best_match_domain = None

            for domain, cat in catalogs.items():
                p_tokens = clean_tokens(name_decoded)
                for bp in cat:
                    b_title = bp.get("title", "")
                    b_tokens = clean_tokens(b_title)
                    intersection = p_tokens & b_tokens
                    union = p_tokens | b_tokens
                    overlap = len(intersection) / len(union) if union else 0.0
                    ratio = SequenceMatcher(None, name_decoded.lower(), b_title.lower()).ratio()
                    score = (overlap * 0.6) + (ratio * 0.4)
                    if score > best_score and score >= 0.1:
                        best_score = score
                        best_item = bp
                        best_match_domain = domain

            if best_item and best_score >= 0.1:
                matched_domain = best_match_domain
            else:
                # No match found - skip this product
                continue

        brand_prods = catalogs[matched_domain]
        p_tokens = clean_tokens(name_decoded)

        # Refine match: find best item from the matched domain's catalog
        best_item = None
        best_score = 0.0
        for bp in brand_prods:
            b_title = bp.get("title", "")
            b_tokens = clean_tokens(b_title)
            intersection = p_tokens & b_tokens
            union = p_tokens | b_tokens
            overlap = len(intersection) / len(union) if union else 0.0
            ratio = SequenceMatcher(None, name_decoded.lower(), b_title.lower()).ratio()
            score = (overlap * 0.6) + (ratio * 0.4)
            if score > best_score:
                best_score = score
                best_item = bp

        # Matching threshold: 0.15 catches most true matches while avoiding false positives;
        # fallback to 0.1 for products where brand key is in name but score is slightly below
        threshold = 0.15 if any(b_key in name_lower for b_key, d in MORE_SHOPIFY_BRANDS.items() if d == matched_domain) else 0.1
        if best_item and best_score >= threshold:
            images = best_item.get("images", [])
            img_urls = [img["src"] for img in images if img.get("src")]
            clean_urls = img_urls[:3]
            if clean_urls:
                media_ids = []
                for i, src in enumerate(clean_urls):
                    try:
                        title = f"{name} {i+1}"
                        mid = wp.upload_image(src, title, name)
                        if mid:
                            media_ids.append({"id": mid})
                    except Exception:
                        pass

                if media_ids:
                    try:
                        woo.update_product(pid, {"images": media_ids})
                        print(f"[{pid}] Updated '{name}' with {len(media_ids)} official images")
                        updated += 1
                        time.sleep(0.3)
                    except Exception:
                        pass

    print(f"\nDone! Updated {updated} additional products with official brand images.")

if __name__ == "__main__":
    run()
