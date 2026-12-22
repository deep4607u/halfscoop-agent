from agent.hsf import Reader
import json

reader = Reader()

products = [
    "HealthKart HK Vitals Omega 3 Fish Oil",
    "GNC Triomega Fish Oil",
    "Avvatar Absolute 100% Whey Protein",
    "MuscleBlaze Fish Oil 1000mg",
    "Nutrabay Pure L-Glutamine",
    "Nutrabay Gold 100% Whey Protein Isolate",
    "Fast&Up Total Damage Control Plant Protein"
]

for p in products:
    print(f"\n--- Searching for: {p} ---")
    results = reader.search(p)
    print(f"Found {len(results)} results")
    for text, url in results[:2]:
        print(f"  Result: {text} -> {url}")
        page = reader.fetch(url)
        print(f"  Page Images: {page.images}")
