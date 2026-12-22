from agent.woo import Woo

woo = Woo(dry_run=True)
products = list(woo.products(limit=100))
missing_images = [p for p in products if not p['images']]
print(f"Products missing images: {len(missing_images)}")
for p in missing_images:
    print(f"ID: {p['id']}, SKU: {p['sku']}, Name: {p['name']}")
