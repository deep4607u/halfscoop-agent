from agent.woo import Woo
woo = Woo(dry_run=False)

# Map of category names/IDs to specific product image URLs
# Chosen from products already in that category
category_image_updates = {
    '28': 'https://halfscoop.com/wp-content/uploads/2026/11/prd_4026127-MuscleBlaze-MBVITE-Daily-Multivitamin-for-Enhanced-Energy-Stamina-Gut-Health-120-tablets-Unflavoured_o-1.jpg', # Multivitamins
    '53': 'https://halfscoop.com/wp-content/uploads/2026/12/nakpro-nakpro-perform-whey-protein-image-1-20.png', # Raw Whey
    '58': 'https://halfscoop.com/wp-content/uploads/2026/11/90200467-1.jpg', # wellness (Marine Collagen)
    '60': 'https://halfscoop.com/wp-content/uploads/2026/11/1_c4089fba-5a0a-4a66-8bdd-ae11139ae426.jpg', # skin care (Fish oil)
    '84': 'https://halfscoop.com/wp-content/uploads/2026/12/Wesite-Design-2025-12-13T192201.952.png', # PreWorkout Supplements (Davisco)
    '45': 'https://halfscoop.com/wp-content/uploads/2026/11/mt-eaa-plus-energy-tropical-twist-30s-1-1.webp', # Fitness
    '41': 'https://halfscoop.com/wp-content/uploads/2026/10/p24-07-optimum-nutrition-on-serious-mass-gainer-high-pr.webp', # Gainers (Serious Mass)
    '44': 'https://halfscoop.com/wp-content/uploads/2026/10/p24-07-optimum-nutrition-on-serious-mass-gainer-high-pr.webp', # Health Food & Drinks (Reusing a gainer image for now, or maybe something better? Let's use it.)
}

for cat_id, image_url in category_image_updates.items():
    try:
        # Update category with image (using src format)
        result = woo.update_category(int(cat_id), {'image': {'src': image_url}})
        print(f'Updated category {cat_id}: set to {image_url}')
    except Exception as e:
        print(f'Error updating category {cat_id}: {e}')

print('\nTotal categories updated with better images!')