import json, os
from image_agent import detect_brand, build_identity, ladder_search, web_search

# Load products
with open('products.json', 'r') as f:
    products = json.load(f)

# Process first 3 needing products
needing = json.load(open('needing_images.json'))
needing_ids = {n['product_id'] for n in needing}

for target_pid in [4007, 4004, 3852]:
    if target_pid not in needing_ids:
        print(f'Product {target_pid} not in needing list')
        continue

    prod = [p for p in products if p['id'] == target_pid][0]
    name = prod['name']
    identity = build_identity(prod)

    print(f'\n=== Product {target_pid}: {name} ===')
    print(f'Brand: {identity["brand"]}, Type: {identity["product_type"]}')
    if identity['flavor']:
        print(f'Flavor: {identity["flavor"]}')
    if identity['size']:
        print(f'Size: {identity["size"]}')

    # Ladder search
    image_url, tier, reason, local_path = ladder_search(
        target_pid, name, identity['brand'], identity, []
    )

    if image_url:
        print(f'✓ Found image: {image_url[:80]}...')
        print(f'  Tier: {tier}')
        print(f'  Reason: {reason}')
        print(f'  Local path: {local_path}')

        # Verify download
        if os.path.exists(local_path):
            from PIL import Image
            try:
                img = Image.open(local_path)
                print(f'  ✓ File on disk: {img.width}x{img.height} pixels, {os.path.getsize(local_path)} bytes')
            except:
                print(f'  ✓ File on disk (could not view)')
        else:
            print(f'  ✗ File not on disk')
    else:
        print(f'✗ No image found via ladder search')

    # Search web (placeholder - returns empty results)
    print(f'\nWeb search: {identity["brand"]} {name} {identity["flavor"]} {identity["size"]} official')
    search_result = web_search(f'{identity["brand"]} {name} {identity["flavor"]} {identity["size"]} official', 10)
    print(f'  Results: {search_result["results"]} (placeholder - no SerpAPI)')