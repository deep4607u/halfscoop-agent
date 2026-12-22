from agent.notion import Notion
from agent import notion as N
import json

n = Notion()

# Map product names to HSF URLs found
hsf_urls = {
    "MuscleBlaze Biozyme Whey Protein": "https://www.hsfnutrition.in/product/muscleblaze-biozyme-whey-protein-pr-2kg/",
    "Avvatar Absolute Whey Protein": "https://www.hsfnutrition.in/product/avvatar-performance-whey-belgian-chocolate/",
    "AS-IT-IS Nutrition ATOM Whey Protein": "https://www.hsfnutrition.in/product/asitis-nutrition-atom-pwr-whey-1kg/",
    # Nakpro and ON Amino Energy not found on HSF
    # MuscleBlaze Muesli not found on HSF
}

pages = n.query('research', {'and': [
    {'property': 'Approval status', 'select': {'equals': 'Approved'}},
    {'or': [
        {'property': 'Publish status', 'select': {'equals': 'Not published'}},
        {'property': 'Publish status', 'select': {'equals': 'Blocked'}},
        {'property': 'Publish status', 'select': {'equals': 'Failed'}}
    ]}
]})

for pg in pages:
    name = pg['properties']['Name']['title'][0]['text']['content'] if pg['properties']['Name']['title'] else 'NO NAME'
    payload_raw = pg['properties']['Payload']['rich_text'][0]['text']['content'] if pg['properties']['Payload']['rich_text'] else 'NO PAYLOAD'

    try:
        payload = json.loads(payload_raw)

        # Check if we have an HSF URL for this product
        base_name = payload.get("base_name", "")
        for key, url in hsf_urls.items():
            if key.lower() in name.lower() or key.lower() in base_name.lower():
                payload["hsf_url"] = url
                # Also add the URL to the first variant as ref_url if variants exist
                if payload.get("variants"):
                    payload["variants"][0]["ref_url"] = url
                print(f"Updated {name} with HSF URL: {url}")
                break

        # Update the payload in Notion
        n.update(pg['id'], {"Payload": N.rich(json.dumps(payload))})

    except Exception as e:
        print(f"Error updating {name}: {e}")

print("Done updating payloads")