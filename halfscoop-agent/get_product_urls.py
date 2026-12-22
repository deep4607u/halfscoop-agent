from agent.woo import Woo

# Initialize Woo with dry_run=True to just get data
woo = Woo(dry_run=True)

product_ids = [3855, 3852, 3577, 3574, 3571, 3523, 3501]

for pid in product_ids:
    p = woo.product(pid)
    print(f"ID: {pid}, Name: {p['name']}, Permalink: {p['permalink']}")
