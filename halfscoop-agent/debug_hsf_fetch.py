from agent.hsf import Reader

r = Reader()

urls = [
    "https://www.hsfnutrition.in/product/avvatar-performance-whey-belgian-chocolate/",
    "https://www.hsfnutrition.in/product/asitis-nutrition-atom-pwr-whey-1kg/",
    "https://www.hsfnutrition.in/product/muscleblaze-biozyme-whey-protein-pr-2kg/",
]

for url in urls:
    print(f"\n=== Fetching: {url} ===")
    page = r.fetch(url)
    print(f"Status: {page.status}")
    if page.status == "ok":
        print(f"Name: {page.name}")
        print(f"Variants: {len(page.variants)}")
        for v in page.variants:
            print(f"  Variant: {v.name} | Price: {v.price} | Available: {v.available} | SKU: {v.sku}")
    else:
        print(f"Evidence: {page.evidence}")