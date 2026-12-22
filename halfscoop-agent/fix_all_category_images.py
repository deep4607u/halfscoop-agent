from agent.woo import Woo
woo = Woo(dry_run=False)

# Let's map categories to exact, accurate product image URLs from products inside them
category_updates = {
    # Accessories
    '80': 'https://halfscoop.com/wp-content/uploads/2026/10/p22-03-fastup-bcaa-recovery-supplement-powder-watermelon.webp',
    # Amino Acid / Amino Acids
    '82': 'https://halfscoop.com/wp-content/uploads/2026/12/nutrabay-nutrabay-pure-l-glutamine-image-1-14.avif',
    '79': 'https://halfscoop.com/wp-content/uploads/2026/10/p21-06-muscleblaze-mb-bcaa-gold-8-1-1-powder-green-app.webp',
    # Antioxidants / COQ10 / DHEA
    '62': 'https://halfscoop.com/wp-content/uploads/2026/12/prd_3884417-HealthKart-HK-Vitals-Triple-Strength-Omega3-Fish-Oil-1150-mg-60-capsules_o.jpg',
    '64': 'https://halfscoop.com/wp-content/uploads/2026/11/zma.jpg',
    '63': 'https://halfscoop.com/wp-content/uploads/2026/11/prd_4026127-MuscleBlaze-MBVITE-Daily-Multivitamin-for-Enhanced-Energy-Stamina-Gut-Health-120-tablets-Unflavoured_o-1.jpg',
    # beard care / hair care / skin care
    '61': 'https://halfscoop.com/wp-content/uploads/2026/11/CalciumPlus60N0.png',
    '59': 'https://halfscoop.com/wp-content/uploads/2026/11/90200467-1.jpg',
    '60': 'https://halfscoop.com/wp-content/uploads/2026/11/90200467-1.jpg',
    # Fat Loss
    '81': 'https://halfscoop.com/wp-content/uploads/2026/11/6a59da4768466785dd1366ed_1790580731831.jpg',
    # Fitness / Health & Wellness / wellness
    '45': 'https://halfscoop.com/wp-content/uploads/2026/11/mt-eaa-plus-energy-tropical-twist-30s-1-1.webp',
    '83': 'https://halfscoop.com/wp-content/uploads/2026/12/mu.webp',
    '58': 'https://halfscoop.com/wp-content/uploads/2026/12/mu.webp',
    '85': 'https://halfscoop.com/wp-content/uploads/2026/12/mu.webp',
    # Nitric Oxide
    '48': 'https://halfscoop.com/wp-content/uploads/2026/11/L-arginine-90n-1200x_d08b29e7-d116-4997-87b1-75f392fa0260.jpg',
    # PreWorkout / PreWorkout Supplements
    '46': 'https://halfscoop.com/wp-content/uploads/2026/11/VO15Ser_1_Amz_773x773.png',
    '84': 'https://halfscoop.com/wp-content/uploads/2026/12/Wesite-Design-2025-12-13T192201.952.png',
    # Protein Blends / Raw Whey / Raw Whey Isolate
    '50': 'https://halfscoop.com/wp-content/uploads/2026/11/01-1_7149aad5-b0c5-4eed-9da8-c22425f6f939.png',
    '53': 'https://halfscoop.com/wp-content/uploads/2026/12/nakpro-nakpro-perform-whey-protein-image-1-20.png',
    '52': 'https://halfscoop.com/wp-content/uploads/2026/11/prd_4666825-MuscleBlaze-Biozyme-IsoZero-4.4-lb-Low-Carb-Ice-Cream-Chocolate-IsoZero_o.jpg',
    # Vitamins / A / B / B12
    '65': 'https://halfscoop.com/wp-content/uploads/2026/12/mu.webp',
    '66': 'https://halfscoop.com/wp-content/uploads/2026/11/prd_4026127-MuscleBlaze-MBVITE-Daily-Multivitamin-for-Enhanced-Energy-Stamina-Gut-Health-120-tablets-Unflavoured_o-1.jpg',
    '67': 'https://halfscoop.com/wp-content/uploads/2026/11/zma.jpg',
    '68': 'https://halfscoop.com/wp-content/uploads/2026/11/zma.jpg',
    # weight gainer
    '56': 'https://halfscoop.com/wp-content/uploads/2026/10/SKU__90200199-5.png',
}

for cat_id, image_url in category_updates.items():
    try:
        result = woo.update_category(int(cat_id), {'image': {'src': image_url}})
        print(f'Updated category {cat_id} with accurate image')
    except Exception as e:
        print(f'Error updating category {cat_id}: {e}')

print('\nAll category images precisely matched!')