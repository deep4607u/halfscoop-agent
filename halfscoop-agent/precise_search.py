from agent.hsf import Reader

reader = Reader()

queries = [
    "HK Vitals Omega 3",
    "GNC Triomega",
    "Avvatar Absolute",
    "MuscleBlaze Fish Oil",
    "Nutrabay Pure L-Glutamine",
    "Nutrabay Gold Whey Isolate",
    "Fast&Up Plant Protein"
]

for q in queries:
    print(f"\nSearching HSF for: {q}")
    results = reader.search(q)
    if results:
        text, url = results[0]
        print(f"  Best Match: {text}")
        print(f"  URL: {url}")
        page = reader.fetch(url)
        print(f"  Images Found: {page.images}")
    else:
        print("  No results found.")
