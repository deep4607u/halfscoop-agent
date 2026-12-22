from agent.woo import Woo

# Dry run test first
woo = Woo(dry_run=True)

product_ids_to_clear = [3855, 3852, 3577, 3574, 3571, 3523, 3501]

for pid in product_ids_to_clear:
    print(f"Dry run clearing images for product ID: {pid}")
    result = woo.update_product(pid, {"images": []})
    print(f"Result for {pid}: {result}")
