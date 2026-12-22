from agent.woo import Woo

woo = Woo(dry_run=False)

# Let's check status of all 5 products now
product_ids = [3855, 3852, 3571, 3523, 3501]
for pid in product_ids:
    p = woo.product(pid)
    print(f"ID: {p['id']}, Name: {p['name']}, Status: {p['status']}, Images: {len(p['images'])}")
