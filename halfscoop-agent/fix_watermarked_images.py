"""Fix watermarked product images.

1. Scans all WooCommerce products.
2. Identifies the brand.
3. Searches the official brand site for the product.
4. If found on official site:
   - Uploads official images to WordPress.
   - Updates WooCommerce product with the new official images.
5. If NOT found on official site:
   - Clears all images for the product (leaving it blank).

Usage: python fix_watermarked_images.py --apply  (actually write changes)
      python fix_watermarked_images.py         (dry run)
"""
import sys
import os
import argparse
import re
from urllib.parse import quote_plus

# Add project root to path
sys.path.insert(0, os.path.dirname(__file__))

from agent.woo import Woo
from agent.wp import WP
from agent.hsf import Reader
from agent.rescrape_images import brand_urls, extract_brand, find_product_on_brand_site


def main():
    parser = argparse.ArgumentParser(description="Fix watermarked product images")
    parser.add_argument("--apply", action="store_true", help="Actually update WooCommerce")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of products to process")
    parser.add_argument("--ids", nargs="+", type=int, help="Specific product IDs to update")
    args = parser.parse_args()

    dry_run = not args.apply
    print(f"Mode: {'LIVE (writes applied)' if not dry_run else 'DRY RUN (no writes)'}")

    woo = Woo(dry_run=dry_run)
    wp = WP(dry_run=dry_run) if not dry_run else None
    reader = Reader()

    products = list(woo.products(limit=0, status="any"))
    print(f"Total products found: {len(products)}")

    if args.ids:
        products = [p for p in products if p["id"] in args.ids]
        print(f"Filtered to {len(products)} specific products")

    if args.limit:
        products = products[:args.limit]
        print(f"Limited to {args.limit} products")

    results = {
        "updated": [],
        "blanked": [],
        "skipped": [],
        "failed": []
    }

    for p in products:
        pid = p["id"]
        name = p["name"]
        print(f"\n--- Processing [{pid}] {name}")

        brand = extract_brand(name)
        if not brand:
            print(f"  No brand detected for '{name}', clearing images (leaving blank)")
            if not dry_run:
                try:
                    woo.update_product(pid, {"images": []})
                    results["blanked"].append(pid)
                except Exception as e:
                    print(f"  Failed to clear images: {e}")
                    results["failed"].append(pid)
            else:
                results["blanked"].append(pid)
            continue

        print(f"  Brand detected: {brand}")
        pg = find_product_on_brand_site(reader, brand, name)

        if pg and pg.images:
            print(f"  Found official images on {brand}: {len(pg.images)} images")
            if not dry_run:
                try:
                    # Upload images to WP
                    new_images = []
                    for i, src in enumerate(pg.images[:5]):
                        alt = name if i == 0 else f"{name} - image {i + 1}"
                        try:
                            mid = wp.upload_image(src, f"{name} {i + 1}", alt)
                            new_images.append({"id": mid})
                        except Exception as e:
                            print(f"    Failed to upload {src}: {e}")
                            # Fallback to direct src if upload fails (though it might still have external URL)
                            new_images.append({"src": src, "alt": alt})

                    if new_images:
                        woo.update_product(pid, {"images": new_images})
                        print(f"  -> Updated with {len(new_images)} official images")
                        results["updated"].append(pid)
                    else:
                        print(f"  -> No images uploaded, clearing")
                        woo.update_product(pid, {"images": []})
                        results["blanked"].append(pid)
                except Exception as e:
                    print(f"  -> Update failed: {e}")
                    results["failed"].append(pid)
            else:
                print(f"  -> Would update with {len(pg.images[:5])} official images")
                results["updated"].append(pid)
        else:
            print(f"  No official images found for '{name}', clearing current images")
            if not dry_run:
                try:
                    woo.update_product(pid, {"images": []})
                    print(f"  -> Cleared images")
                    results["blanked"].append(pid)
                except Exception as e:
                    print(f"  -> Clear failed: {e}")
                    results["failed"].append(pid)
            else:
                results["blanked"].append(pid)

    print(f"\n=== SUMMARY ===")
    print(f"Updated with official images: {len(results['updated'])}")
    print(f"Left blank (no official match): {len(results['blanked'])}")
    print(f"Failed: {len(results['failed'])}")
    print(f"Skipped: {len(results['skipped'])}")

    if dry_run:
        print("\nRun with --apply to execute these changes.")


if __name__ == "__main__":
    main()