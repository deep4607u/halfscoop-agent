from agent.woo import Woo

woo = Woo(dry_run=True)
product_ids = [3855, 3852, 3571, 3523, 3501]
for pid in product_ids:
    p = woo.product(pid)
    print(f"ID: {p['id']}, Status: {p['status']}, Name: {p['name']}")
