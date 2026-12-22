from agent.woo import Woo

# Initialize Woo with dry_run=False to actually apply
woo = Woo(dry_run=False)

product_ids_to_clear = [3855, 3852, 3577, 3574, 3571, 3523, 3501]

for pid in product_ids_to_clear:
    print(f"Clearing images for product ID: {pid}")
    try:
        # According to WooCommerce API docs, updating images requires sending an array.
        # Sending empty array should remove them.
        result = woo.update_product(pid, {"images": []})
        print(f"Result for {pid}: {result}")
    except Exception as e:
        print(f"Error clearing images for {pid}: {e}")
