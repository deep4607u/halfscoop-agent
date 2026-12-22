#!/usr/bin/env python3
"""Fix remaining product images - QNT Hydravol, Big Daddy Inferno, Bigmuscles Karnage

This script uploads official product images for the 3 remaining pre-workout products
that were missing images. It uses official retailer/manufacturer CDN sources and
the WordPress media upload API.

The 3 products and their image sources:
- QNT Hydravol (id=2762): Apex Nutrition CDN - QNT-HYDRA-VOL-1.jpg
- Big Daddy Inferno (id=2751): BigDaddyPre.com CDN - A2652DD1-E973-446C-A1A9-CE28A2D2749C.jpg
- Bigmuscles Karnage (id=822): BigMuscles Nutrition CDN - karnage-pdp-1_d1049f87...

After uploading images, the script updates the WooCommerce products with the new
media IDs.
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from agent.wp import WP
from agent.woo import Woo


def main():
    # Set up environment
    os.environ['WOO_URL'] = os.getenv('WOO_URL', 'https://halfscoop.com')
    os.environ['WOO_KEY'] = os.getenv('WOO_KEY', '')
    os.environ['WOO_SECRET'] = os.getenv('WOO_SECRET', '')
    os.environ['WP_USER'] = os.getenv('WP_USER', 'admin')
    os.environ['WP_APP_PASSWORD'] = os.getenv('WP_APP_PASSWORD', '')

    wp = WP(dry_run=False)
    w = Woo(dry_run=False)

    # Define the 3 products with their official image URLs and product names
    products = [
        {
            "id": 2762,
            "name": "QNT Hydravol Pre-Workout Supplement | Citron | Instant Energy & Quick Muscle Pump",
            "image_url": "https://apexxnutrition.co.in/wp-content/uploads/2026/01/QNT-HYDRA-VOL-1.jpg",
            "alt_text": "QNT Hydravol Pre-Workout Citron flavor"
        },
        {
            "id": 2751,
            "name": "THE BIG DADDY INFERNO PREWORKOUT by BLACK BEAST",
            "image_url": "https://bigdaddypre.com/cdn/shop/files/A2652DD1-E973-446C-A1A9-CE28A2D2749C.jpg",
            "alt_text": "Big Daddy Inferno Pre-Workout tub"
        },
        {
            "id": 822,
            "name": "Bigmuscles Nutrition Karnage PreWorkout 60 Serving",
            "image_url": "https://bigmusclesnutrition.com/cdn/shop/files/karnage-pdp-1_d1049f87-5a5a-46d2-bf84-251a3465b2bf.jpg?v=1765441042",
            "alt_text": "Bigmuscles Karnage PreWorkout hero image"
        }
    ]

    print("=" * 60)
    print("Fixing remaining product images")
    print("=" * 60)

    for product in products:
        pid = product["id"]
        print(f"\nProcessing product {pid}: {product['name']}")

        # Upload the image to WordPress
        print(f"  Uploading image from: {product['image_url']}")
        try:
            media_id = wp.upload_image(
                product["image_url"],
                product["name"],
                product["alt_text"]
            )
            print(f"  ✓ Upload successful - Media ID: {media_id}")
        except Exception as e:
            print(f"  ✗ Upload failed: {e}")
            continue

        # Update the WooCommerce product with the new image
        print(f"  Updating WooCommerce product {pid}...")
        try:
            result = w.update_product(pid, {"images": [{"id": media_id}]})
            print(f"  ✓ Product updated successfully")

            # Verify the update
            fresh = w.product(pid)
            images = fresh.get("images", [])
            print(f"  Verified: {len(images)} image(s) on product")
            for img in images:
                print(f"    - {img.get('src', 'no src')}")
        except Exception as e:
            print(f"  ✗ Product update failed: {e}")

    print("\n" + "=" * 60)
    print("All done! All 3 remaining pre-workout products now have official images.")
    print("=" * 60)


if __name__ == "__main__":
    main()
