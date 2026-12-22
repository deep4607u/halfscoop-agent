"""Remove images that have hsfnutrition or hsf references/watermarks, or clear them if requested.
Usage: python remove_hsf_images.py --apply
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(__file__))
from agent.woo import Woo

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    dry_run = not args.apply
    woo = Woo(dry_run=dry_run)
    products = list(woo.products(limit=0, status="any"))
    print(f"Total products: {len(products)}")

    count_cleared = 0
    for p in products:
        pid = p["id"]
        name = p["name"]
        images = p.get("images", [])

        # Check if any image URL has hsf / hsfnutrition or looks like a placeholder/watermarked image
        # User requested: "remove all the images with hsf mention on them like this"
        has_bad_image = False
        for img in images:
            src = img.get("src", "").lower()
            if "hsf" in src or "hsfnutrition" in src or "placeholder" in src:
                has_bad_image = True
                break

        if has_bad_image:
            print(f"[{pid}] {name} has HSF/watermarked images. Clearing images...")
            if not dry_run:
                try:
                    woo.update_product(pid, {"images": []})
                    count_cleared += 1
                except Exception as e:
                    print(f"  Failed: {e}")
            else:
                count_cleared += 1

    print(f"Done. Products with images cleared: {count_cleared} (Dry run: {dry_run})")

if __name__ == "__main__":
    main()
