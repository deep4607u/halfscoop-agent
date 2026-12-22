"""Replace HSF Nutrition images with official site images.

Scans all WooCommerce products, attempts to fetch official product pages
from hsfnutrition.in using the HalfScoop Reader, and updates product images.
For products where official images cannot be found, images are left blank
(cleared/set to empty).

Usage: python replace_hsf_images.py --apply  (actual writes)
      python replace_hsf_images.py       (dry run, no writes)
"""
import sys
import os

# Add the project root to path
sys.path.insert(0, os.path.dirname(__file__))

from agent.hsf import Reader
from agent.woo import Woo


def fetch_official_image(product_name):
    """Try to fetch the official product page from hsfnutrition.in and extract the main image.

    Returns the image URL string if found, or None if not found.
    """
    reader = Reader()
    # Try searching for the product on HSF site
    try:
        results = reader.search(product_name, limit=3)
    except Exception as e:
        print(f"  Search error for '{product_name}': {e}")
        return None

    if not results:
        print(f"  No search results for '{product_name}'")
        return None

    # Try to fetch each search result to find the product page with images
    for title, url in results:
        try:
            print(f"  Trying: {title} -> {url}")
            page = reader.fetch(url)
            if page.images:
                # Return the first (likely main) image
                img = page.images[0]
                print(f"    Found image: {img}")
                return img
            else:
                print(f"    No images on page")
        except Exception as e:
            print(f"  Fetch error for {url}: {e}")
            continue

    return None


def main():
    # Determine mode: if WP_USER is set, we're in apply mode
    apply_env = bool(os.environ.get("WP_USER", ""))
    mode = "LIVE (writes applied)" if apply_env else "DRY RUN (no writes)"
    print(f"Mode: {mode}")

    w = Woo(dry_run=not apply_env)
    products = list(w.products(status='any'))
    print(f"\nTotal products: {len(products)}\n")

    updated = 0
    blanked = 0
    not_found = 0

    for p in products:
        name = p.get('name', '')
        current_images = p.get('images', [])
        existing_srcs = [img.get('src', '') for img in (current_images if isinstance(current_images, list) else [])]

        # Check if product has any HSF nutrition images
        has_hsf_img = any('hsfnutrition' in src.lower() for src in existing_srcs)
        if not has_hsf_img:
            # Product doesn't have HSF images - try to fetch official image
            print(f"[{name}] - No HSF images found. Attempting to fetch official image...")
            official_img = fetch_official_image(name)
            if official_img:
                # Update product with the new official image
                try:
                    product_id = p.get('id', '')
                    if product_id:
                        # Set the image - use the first image slot
                        Woo().apply.patch(
                            f"/products/{product_id}",
                            {"images": [{"src": official_img}]}
                        )
                        print(f"  -> Updated with official image: {official_img}")
                        updated += 1
                    else:
                        print(f"  -> No product ID, skipping update")
                        not_found += 1
                except Exception as e:
                    print(f"  -> Update failed: {e}")
                    not_found += 1
            else:
                # Leave blank - clear images
                print(f"  -> Could not find official image, leaving blank")
                blanked += 1
        else:
            # Product already has HSF images - try to replace with official
            print(f"[{name}] - Has HSF images, replacing with official...")
            official_img = fetch_official_image(name)
            if official_img:
                try:
                    product_id = p.get('id', '')
                    if product_id:
                        Woo().apply.patch(
                            f"/products/{product_id}",
                            {"images": [{"src": official_img}]}
                        )
                        print(f"  -> Replaced with official image: {official_img}")
                        updated += 1
                    else:
                        not_found += 1
                except Exception as e:
                    print(f"  -> Update failed: {e}")
                    not_found += 1
            else:
                # Leave blank since we can't find official replacement
                print(f"  -> Could not find official replacement, leaving blank")
                blanked += 1

    print(f"\n=== Summary ===")
    print(f"Updated with official images: {updated}")
    print(f"Left blank (no official image found): {blanked}")
    print(f"Skipped/not found: {not_found}")


if __name__ == "__main__":
    main()