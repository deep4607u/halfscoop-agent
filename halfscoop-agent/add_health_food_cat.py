from agent.notion import Notion
from agent import notion as N

n = Notion()

# Check if Health Food & Drinks already exists
pages = n.query('categories', {})
for pg in pages:
    name = pg['properties']['Proposed category']['title'][0]['text']['content'] if pg['properties']['Proposed category']['title'] else ''
    if 'Health Food' in name:
        print(f"Found existing: {name}")
        # Update it to Approved
        n.update(pg['id'], {
            "Approval status": N.select("Approved"),
            "Creation status": N.select("Created"),
            "Woo category ID": N.number(44),
        })
        print(f"Updated to Approved with Woo ID 44")
        break
else:
    print("Not found, creating new entry...")
    props = {
        "Proposed category": N.title("Health Food & Drinks"),
        "Approval status": N.select("Approved"),
        "Creation status": N.select("Created"),
        "Woo category ID": N.number(44),
        "Parent category": N.rich(""),
        "Source": N.rich("Manual - matches WooCommerce category"),
        "Reason": N.rich("Required for MuscleBlaze High Protein Muesli"),
        "Example products": N.rich("MuscleBlaze High Protein Muesli"),
    }
    n.safe_create("categories", props)
    print("Created Health Food & Drinks category in Notion")