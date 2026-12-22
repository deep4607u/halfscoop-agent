import re
from agent.woo import Woo
woo = Woo(dry_run=False)

# Davisco product descriptions in HalfScoop format
descriptions = {
    'Davisco Foods Isolate Whey 2.27kg': {
        'short_description': 'Davisco Isolate Whey Protein 2.27kg - 27g protein per serving, zero fat, lactose free',
        'description': '[Davisco Foods Isolate Whey 2.27kg]: High protein, zero fat, zero lactose\n\nIntro: Davisco Isolate Whey Protein is premium whey protein isolate designed for serious athletes and fitness enthusiasts seeking maximum muscle recovery and growth.\n\nWhy choose Davisco Isolate Whey?\n100% Whey Protein Isolate: Pure protein without the fat and lactose\nFast Absorption: Quickly delivers amino acids to muscles post-workout\nZero Sugar: No added sugars or artificial sweeteners\nTrusted Brand: Davisco quality standards\n\nWhats inside? Premium whey protein isolate with natural and artificial flavours, cocoa powder (chocolate), sodium chloride, and emulsifiers.\n\nWho is it for? Bodybuilders, athletes, fitness enthusiasts, and anyone looking to increase protein intake while keeping fat and carbs low.\n\nHow to use: Mix 1 scoop (30g) with 200-250ml water or milk. Consume within 30 minutes after workout or as a meal replacement. Do not exceed 2 scoops per day.\n\nImportant information: Contains milk ingredients. Not for individuals with milk allergies. Keep out of reach of children. This is a food supplement, not a medicine.\n\nDelivery and returns: We deliver in Delhi/NCR. Delivery is free in 3-4 working days. Prepaid orders can be returned under our return policy. Cash on Delivery orders are non-returnable.\n\nFAQs\nQ. How much protein per scoop?\nA. 27g protein per 30g scoop.\nQ. Is it suitable for lactose intolerant?\nA. Yes, isolate has minimal lactose.\nQ. Can I take it on an empty stomach?\nA. Yes, best results post-workout.\nQ. Does it contain sugar?\nA. Zero sugar formulation.\nQ. How to store?\nA. Store in cool dry place away from direct sunlight.\n\nSEO\nFocus keyword: davisco isolate whey protein\nMeta title: Davisco Isolate Whey Protein 2.27kg - Pure Protein Muscle Recovery\nMeta description: Davisco Isolate Whey Protein 2.27kg - 27g protein, zero fat, zero lactose for fast muscle recovery. Buy online.\nSlug: davisco-isolate-whey-protein-2-27kg'
    },
    'Davisco Power Pump Pre Workout 400g': {
        'short_description': 'Davisco Pre Workout Pump - energy, focus, strength boost',
        'description': '[Davisco Power Pump Pre Workout 400g]: Energy, focus and strength enhancer\n\nIntro: Davisco Power Pump Pre Workout is a premium pre-workout formula designed to enhance energy, focus, and strength training performance.\n\nWhy choose Davisco Power Pump Pre Workout?\nClinical Dosages: Effective ingredient amounts for visible results\nNo Crashing: Sustained energy without the jittery crash\nGreat Flavours: Mixes easily with great taste\nPerformance Boost: Increases strength and endurance\n\nWhats inside? Beta-alanine, caffeine anhydrous, L-citrulline malate, creatine monohydrate, BCAAs (L-leucine, L-isoleucine, L-valine), and artificial flavours.\n\nWho is it for? Gym goers, weightlifters, athletes needing energy and focus for training sessions.\n\nHow to use: Mix 1 scoop (approx 30g) with 200-300ml water. Consume 20-30 minutes before workout. Do not exceed 1 scoop in 24 hours. Assess tolerance with half scoop first.\n\nImportant information: Contains caffeine (approx 150mg per serving). Not recommended for individuals sensitive to caffeine, under 18, or pregnant/breastfeeding women. Contains phenylalanine. Keep out of reach of children. This is a food supplement, not a medicine.\n\nDelivery and returns: We deliver in Delhi/NCR. Delivery is free in 3-4 working days. Prepaid orders can be returned under our return policy. Cash on Delivery orders are non-returnable.\n\nFAQs\nQ. How much caffeine per scoop?\nA. Approximately 150mg caffeine per serving.\nQ. Can I stack with other supplements?\nA. Yes, but monitor total caffeine intake from all sources.\nQ. Is it vegetarian?\nA. Check ingredient list for specific formulation.\nQ. How long does effect last?\nA. 3-4 hours of enhanced performance.\nQ. Can I take it on rest days?\nA. Yes, but not necessary on non-training days.\nQ. Does it contain creatine?\nA. Yes, creatine monohydrate included.\n\nSEO\nFocus keyword: davisco pre workout pump\nMeta title: Davisco Power Pump Pre Workout 400g - Energy Strength Focus\nMeta description: Davisco Power Pump Pre Workout 400g - beta alanine caffeine creative for workout energy and strength. Buy online.\nSlug: davisco-power-pump-pre-workout-400g'
    },
    'Davisco Instant Whey Protein 1kg': {
        'short_description': 'Davisco Instant Whey Protein 1kg - quick mixing, great taste',
        'description': '[Davisco Instant Whey Protein 1kg]: Quick-mixing whey protein supplement\n\nIntro: Davisco Instant Whey Protein 1kg is a high-quality whey protein powder that mixes instantly with no clumps, available in delicious flavours for daily protein supplementation.\n\nWhy choose Davisco Instant Whey Protein?\nInstant Mixing: No clumps, mixes instantly with spoon or shaker\nGreat Value: 1kg pack offers best value for daily use\nTrusted Quality: Davisco standards for protein purity\nVersatile Use: Perfect for post-workout, breakfast, or meal replacement\n\nWhats inside? Whey protein concentrate, emulsifiers, flavours, artificial sweeteners (sucralose/acesulfame K), and soluble fibre.\n\nWho is it for? Fitness enthusiasts, daily protein supplement seekers, busy professionals, and anyone needing convenient protein intake.\n\nHow to use: Mix 1 scoop (approx 30g) with 200ml water or milk. Consume within 30 minutes after workout or whenever additional protein is needed. Can also be added to oatmeal, smoothies, or recipes.\n\nImportant information: Contains milk ingredients. Not for individuals with milk allergies. May contain soy. Keep out of reach of children. This is a food supplement, not a medicine.\n\nDelivery and returns: We deliver in Delhi/NCR. Delivery is free in 3-4 working days. Prepaid orders can be returned under our return policy. Cash on Delivery orders are non-returnable.\n\nFAQs\nQ. How many servings in 1kg?\nA. Approximately 33 servings (30g per scoop).\nQ. Does it mix with water only?\nA. Yes, mixes well with water or milk.\nQ. Is it sweetened?\nA. Yes, with artificial sweeteners for great taste without sugar.\nQ. Can I use it for cooking?\nA. Yes, adds protein to recipes, pancakes, oatmeal.\nQ. When is best time to take?\nA. Post-workout or anytime additional protein needed.\nQ. Does it have lactose?\nA. Whey concentrate has some lactose, but instantized for better digestion.\nQ. Flavour options?\nA. Available in chocolate, vanilla, and other flavours.\n\nSEO\nFocus keyword: davisco instant whey protein\nMeta title: Davisco Instant Whey Protein 1kg - Quick Mix Protein Supplement\nMeta description: Davisco Instant Whey Protein 1kg - instant mix, 33 servings, great taste. Buy whey protein online.\nSlug: davisco-instant-whey-protein-1kg'
    },
    'Davisco Instant Whey Protein 2.27kg (5lbs)': {
        'short_description': 'Davisco Bulk Whey Protein 5lbs - best value, stock up',
        'description': '[Davisco Instant Whey Protein 5lbs (2.27kg)]: Bulk whey protein for serious gainers\n\nWhy choose Davisco 5lbs Whey Protein?\nBest Value Per Serving: Most economical way to meet daily protein needs\nLarge Supply: 5kg lasts 2+ months of consistent use\nTrusted Davisco Quality: Same quality as 1kg version\nStock Up: Less frequent ordering, more time training\n\nWhats inside? Whey protein concentrate, emulsifiers, flavours, artificial sweeteners (sucralose/acesulfame K), and soluble fibre (same formulation as 1kg).\n\nWho is it for? Serious athletes, mass gainers, those on bulking phases, and anyone wanting economical protein supply.\n\nHow to use: Mix 1 scoop (approx 30g) with 200-300ml water or milk. Consume within 30 minutes after workout or whenever additional protein is needed. Same serving guidelines as 1kg version.\n\nImportant information: Contains milk ingredients. Not for individuals with milk allergies. Same precautions as 1kg version. Keep out of reach of children. This is a food supplement, not a medicine.\n\nDelivery and returns: We deliver in Delhi/NCR. Delivery is free in 3-4 working days. Prepaid orders can be returned under the return policy. Cash on Delivery orders are non-returnable.\n\nFAQs\nQ. How many servings in 5lbs?\nA. Approximately 150 servings (30g per scoop).\nQ. Is it the same formula as 1kg?\nA. Yes, identical protein formulation.\nQ. Does it clump like other bulk proteins?\nA. No, instantized formula mixes smoothly.\nQ. Can I take it during cutting?\nA. Yes, zero sugar makes it suitable for cutting phases.\nQ. Delivery time for bulk?\nA. Same 3-4 working days as regular sizes.\nQ. Pay for 5lbs?\nA. Same payment options as 1kg.\nQ. Storage for large tub?\nA. Store in cool dry place, seal tightly after each use.\nQ. Value comparison?\nA. Significantly lower cost per serving vs. buying multiple 1kg tubs.\n\nSEO\nFocus keyword: davisco whey protein 5lbs\nMeta title: Davisco Instant Whey Protein 5lbs (2.27kg) - Bulk Protein Value\nMeta description: Davisco Instant Whey Protein 5lbs - 150 servings, best value protein powder. Buy bulk whey online.\nSlug: davisco-instant-whey-protein-5lbs-2-27kg'
    },
    'Davisco 100% Whey Protein Concentrate 900g': {
        'short_description': 'Davisco Whey Protein Concentrate 900g - affordable protein source',
        'description': '[Davisco 100% Whey Protein Concentrate 900g]: Affordable whey protein for everyday nutrition\n\nWhy choose Davisco Whey Protein Concentrate?\nBudget Friendly: Quality protein at an accessible price point\nGood for Beginners: Ideal starting point for protein supplementation\nTrusted Brand: Davisco reliability and quality standards\nGood Mixability: Easy to mix with minimal clumping\n\nWhats inside? Whey protein concentrate (80% protein), lactose, fats, minerals, and additives for flavour and mixability.\n\nWho is it for? Protein supplementation beginners, budget-conscious fitness enthusiasts, students, and anyone starting their muscle-building journey.\n\nHow to use: Mix 1 scoop (approx 30g) with 200ml water or milk. Consume within 30 minutes after workout or as a protein boost anytime. Can be used in cooking, oatmeal, or smoothies.\n\nImportant information: Contains milk ingredients and lactose. Not for individuals with milk allergies. May contain soy. Keep out of reach of children. This is a food supplement, not a medicine.\n\nDelivery and returns: We deliver in Delhi/NCR. Delivery is free in 3-4 working days. Prepaid orders can be returned under the return policy. Cash on Delivery orders are non-returnable.\n\nFAQs\nQ. Whats the protein percentage?\nA. Whey concentrate typically 70-80% protein.\nQ. Has it got lactose?\nA. Yes, whey concentrate contains some natural lactose.\nQ. Is it suitable for beginners?\nA. Yes, perfect starting protein supplement.\nQ. How does it taste?\nA. Good flavour, mixes easily.\nQ. Can it help weight gain?\nA. When combined with calorie surplus and training.\nQ. Is it vegetarian?\nA. Yes, milk-derived but vegetarian-friendly.\nQ. Daily protein requirement?\nA. 1.6-2.2g per kg body weight for active individuals.\n\nSEO\nFocus keyword: davisco whey protein concentrate\nMeta title: Davisco 100% Whey Protein Concentrate 900g - Affordable Protein Supplement\nMeta description: Davisco 100% Whey Protein Concentrate 900g - budget-friendly whey protein 70-80% protein. Buy online for beginners.\nSlug: davisco-100-whey-protein-concentrate-900g'
    }
}


def extract_seo_fields(description_text):
    """Extract SEO fields from the description text."""
    fields = {}

    # Extract Focus keyword
    match = re.search(r'Focus keyword:\s*([^\n]+)', description_text)
    if match:
        fields['focuskw'] = match.group(1).strip()

    # Extract Meta title
    match = re.search(r'Meta title:\s*([^\n]+)', description_text)
    if match:
        fields['metatitle'] = match.group(1).strip()

    # Extract Meta description
    match = re.search(r'Meta description:\s*([^\n]+)', description_text)
    if match:
        fields['metadesc'] = match.group(1).strip()

    # Extract Slug
    match = re.search(r'Slug:\s*([^\n]+)', description_text)
    if match:
        fields['slug'] = match.group(1).strip()

    return fields


for product_name, desc in descriptions.items():
    # Find the product
    products = list(woo.products(limit=50))
    product = None
    for p in products:
        if p.get('name', '') == product_name:
            product = p
            break

    if product:
        # Prepare payload with SEO fields
        payload = {
            'name': product_name,
            'regular_price': str(product['regular_price']),
            'description': desc['description'],
            'short_description': desc['short_description'],
            'categories': product.get('categories', []),
            'images': product.get('images', [])
        }

        # Extract and add SEO meta fields as meta_data
        seo = extract_seo_fields(desc['description'])
        meta_data = []
        for field in ['focuskw', 'metadesc', 'metatitle', 'slug']:
            if field in seo:
                key = f'seo_{field}'
                meta_data.append({'key': key, 'value': seo[field]})

        payload['meta_data'] = meta_data

        result = woo.update_product(product['id'], payload)
        print(f'Updated: {product_name}')
        print(f'  SEO meta added: {len(meta_data)} fields')
    else:
        print(f'Product not found: {product_name}')

print('\nAll Davisco products updated with descriptions!')