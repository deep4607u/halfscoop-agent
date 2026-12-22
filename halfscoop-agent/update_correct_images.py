from agent.woo import Woo

woo = Woo(dry_run=False)

updates = {
    3577: [
        "https://www.hsfnutrition.in/wp-content/uploads/2025/12/Wesite-Design-2025-12-13T165001.857.png",
        "https://www.hsfnutrition.in/wp-content/uploads/2025/12/Wesite-Design-2025-12-13T165006.465.png"
    ],
    3574: [
        "https://www.hsfnutrition.in/wp-content/uploads/2026/08/ChatGPT-Image-Aug-7-2026-04_19_42-PM.png",
        "https://www.hsfnutrition.in/wp-content/uploads/2026/08/ChatGPT-Image-Aug-7-2026-04_26_07-PM.png"
    ]
}

for pid, img_urls in updates.items():
    print(f"Updating product {pid} with correct images...")
    # WooCommerce expects list of dicts with 'src' or just url strings depending on API version, but v3 accepts dicts with 'src'
    images_payload = [{"src": url} for url in img_urls]
    res = woo.update_product(pid, {"images": images_payload})
    print(f"Updated {pid}: {res.get('name')}, Images count: {len(res.get('images', []))}")
