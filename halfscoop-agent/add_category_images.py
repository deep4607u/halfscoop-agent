from agent.woo import Woo
woo = Woo(dry_run=False)

# Categories missing images - map to appropriate image URLs from user's site
# Using halfscoop.com product images
category_images = {
    # Accessories - use a general accessory image concept
    '80': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-5-12-scaled-1-1.png',

    # Amino Acid
    '82': 'https://halfscoop.com/wp-content/uploads/2026/12/true.webp',

    # Amino Acids
    '79': 'https://halfscoop.com/wp-content/uploads/2026/12/true-e.webp',

    # Antioxidants
    '62': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-8-8-scaled-1.png',

    # beard care
    '61': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-5-12-scaled-1.png',

    # COQ10
    '64': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-8-8-scaled-1.png',

    # Fat Loss
    '81': 'https://halfscoop.com/wp-content/uploads/2026/12/true.webp',

    # Fitness
    '45': 'https://halfscoop.com/wp-content/uploads/2026/12/Wesite-Design-2025-12-13T192201.952.png',

    # Gainers
    '41': 'https://halfscoop.com/wp-content/uploads/2026/12/true.webp',

    # hair care
    '59': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-5-12-scaled-1-1.png',

    # Health & Wellness
    '83': 'https://halfscoop.com/wp-content/uploads/2026/12/true-e.webp',

    # Health & Wellness Supplements
    '85': 'https://halfscoop.com/wp-content/uploads/2026/12/true.webp',

    # Health Food & Drinks
    '44': 'https://halfscoop.com/wp-content/uploads/2026/12/Wesite-Design-2026-03-22T130528.744.png',

    # Muscle Gain Combo
    '78': 'https://halfscoop.com/wp-content/uploads/2026/12/true.webp',

    # Nitric Oxide
    '48': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-8-8-scaled-1.png',

    # PreWorkout Supplements
    '84': 'https://halfscoop.com/wp-content/uploads/2026/12/Wesite-Design-2025-12-13T192201.952.png',

    # Protein Blends
    '50': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-5-12-scaled-1.png',

    # Raw Whey
    '53': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-5-12-scaled-1-1.png',

    # Raw Whey Isolate
    '52': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-8-8-scaled-1.png',

    # skin care
    '60': 'https://halfscoop.com/wp-content/uploads/2026/12/true.webp',

    # vitamin
    '65': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-5-12-scaled-1.png',

    # Vitamin A
    '66': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-8-8-scaled-1.png',

    # Vitamin B
    '67': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-5-12-scaled-1.png',

    # VitaminB12
    '68': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-8-8-scaled-1.png',

    # Vitamins & Supplements
    '43': 'https://halfscoop.com/wp-content/uploads/2026/12/true.webp',

    # weight gainer
    '56': 'https://halfscoop.com/wp-content/uploads/2026/12/true.webp',

    # wellness
    '58': 'https://halfscoop.com/wp-content/uploads/2026/12/Indiamart-5-12-scaled-1-1.png',
}

# Filter to only categories that actually exist and are missing images
categories = list(woo.paginate('/products/categories'))
existing_categories = {str(c['id']): c for c in categories}

updated = 0
for cat_id, image_url in category_images.items():
    if cat_id in existing_categories:
        cat = existing_categories[cat_id]
        # Skip if already has an image
        if cat.get('image') and cat.get('image', {}).get('src'):
            print(f'Category {cat_id} ({cat["name"]}): already has image, skipping')
            continue

        # Update category with image (using src format)
        try:
            result = woo.update_category(int(cat_id), {'image': {'src': image_url}})
            print(f'Updated category {cat_id} ({cat["name"]}): added image')
            updated += 1
        except Exception as e:
            print(f'Error updating category {cat_id} ({cat["name"]}): {e}')
    else:
        print(f'Category ID {cat_id} not found')

print(f'\nTotal categories updated with images: {updated}')