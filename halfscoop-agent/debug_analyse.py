from agent.hsf import Reader
from agent.matcher import containment, tokens

r = Reader()

# Test the search + containment logic
name = "Avvatar Absolute Whey Protein"
want = tokens(name)
print(f"Want tokens: {want}")

for t, u in r.search(name):
    print(f"\nSearch result: {t[:80]} -> {u}")
    cont = containment(want, tokens(t))
    print(f"  Containment: {cont}")
    if cont >= 0.8:
        print(f"  PASS - fetching page")
        pg = r.fetch(u)
        print(f"  Page status: {pg.status}")
        print(f"  Page name: {pg.name}")
        print(f"  Page variants: {len(pg.variants)}")
        break

# Also test with base name only
print("\n\n=== Testing with base name 'Avvatar Whey' ===")
name2 = "Avvatar Whey"
want2 = tokens(name2)
print(f"Want tokens: {want2}")

for t, u in r.search(name2):
    print(f"\nSearch result: {t[:80]} -> {u}")
    cont = containment(want2, tokens(t))
    print(f"  Containment: {cont}")
    if cont >= 0.8:
        print(f"  PASS - fetching page")
        pg = r.fetch(u)
        print(f"  Page status: {pg.status}")
        print(f"  Page name: {pg.name}")
        print(f"  Page variants: {len(pg.variants)}")
        break

# Test AS-IT-IS
print("\n\n=== Testing AS-IT-IS ===")
name3 = "AS-IT-IS ATOM Whey Protein"
want3 = tokens(name3)
print(f"Want tokens: {want3}")

for t, u in r.search(name3):
    print(f"\nSearch result: {t[:80]} -> {u}")
    cont = containment(want3, tokens(t))
    print(f"  Containment: {cont}")
    if cont >= 0.8:
        print(f"  PASS - fetching page")
        pg = r.fetch(u)
        print(f"  Page status: {pg.status}")
        print(f"  Page name: {pg.name}")
        print(f"  Page variants: {len(pg.variants)}")
        break