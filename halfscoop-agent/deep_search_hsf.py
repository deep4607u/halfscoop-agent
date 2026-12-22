from agent.http import request
import re

# Fetch the search page and look for products
base = "https://www.hsfnutrition.in"

def search_and_extract(query):
    """Search and extract product links from HTML"""
    q = query.replace(" ", "+")

    # Try /?s= search
    url = f"{base}/?s={q}&post_type=product"
    r = request("GET", url, headers={"User-Agent": "Mozilla/5.0 (compatible; HalfScoopAgent/1.0)"})

    if r.status_code != 200:
        print(f"  Search failed with status {r.status_code}")
        return []

    text = r.text

    # Look for product links in the HTML
    # Pattern: <a href="/product/slug/">Product Name</a>
    pattern = r'<a[^>]*href="(/product/[^"]+)"[^>]*>([^<]+)</a>'
    matches = re.findall(pattern, text)

    if not matches:
        # Try a simpler pattern
        pattern2 = r'href="(/product/[^"]+)"'
        matches2 = re.findall(pattern2, text)
        return matches2

    products = []
    for href, name in matches[:20]:
        full_url = base + href
        products.append((name.strip(), full_url))

    return products

# Search for each missing product
queries = [
    "nakpro perform whey concentrate",
    "nakpro platinum whey isolate",
    "optimum nutrition amino energy",
    "muscleblaze high protein muesli",
]

for q in queries:
    print(f"\n=== Searching: '{q}' ===")
    results = search_and_extract(q)
    if results:
        for name, url in results:
            print(f"  {name[:80]} -> {url}")
    else:
        print("  No results found")