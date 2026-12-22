from agent.woo import Woo
import math

def update_all_prices():
    woo = Woo(dry_run=False)

    print("Fetching products to update prices...")
    # Fetch all products (not limiting to 50, but paginating through all)
    products = list(woo.paginate('/products', {'status': 'publish'}))

    print(f"Found {len(products)} products. Starting update...")

    updated_count = 0
    for p in products:
        pid = p['id']
        name = p['name']

        # Current actual price is usually in 'regular_price' or 'price'
        # based on previous output, most have it in regular_price.
        current_price_str = p.get('regular_price') or p.get('price')

        if not current_price_str:
            print(f"Skipping {name} (ID: {pid}) - no price found.")
            continue

        try:
            actual_selling_price = float(current_price_str)

            # Rule: Set sale_price to current selling price
            # Set regular_price to 50% higher
            new_sale_price = actual_selling_price
            new_regular_price = math.ceil(actual_selling_price * 1.5)

            payload = {
                'regular_price': str(new_regular_price),
                'sale_price': str(new_sale_price)
            }

            print(f"Updating {name} (ID: {pid}): {new_regular_price} -> {new_sale_price}")
            woo.update_product(pid, payload)
            updated_count += 1

        except ValueError:
            print(f"Skipping {name} (ID: {pid}) - invalid price format: {current_price_str}")
            continue

    print(f"\nSuccessfully updated {updated_count} products.")

if __name__ == "__main__":
    update_all_prices()
