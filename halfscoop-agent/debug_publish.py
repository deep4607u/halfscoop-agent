#!/usr/bin/env python
"""Debug publishing a single product - verbose."""
import os
import sys
import json
from pathlib import Path

# Load .env first
ROOT = Path(__file__).parent
for line in (ROOT / ".env").read_text().splitlines():
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"\''))

from agent.cli import make_ctx
from agent import publish
from agent.notion import Notion

def main():
    class Args:
        apply = True
        no_notion = False
        manual_llm = False
        limit = 0

    ctx = make_ctx(Args(), need_wp=True)

    # Query for one product to test
    notion = Notion()
    pages = notion.query("research")

    approved_blocked = []
    for pg in pages:
        props = pg.get("properties", {})
        app_status = props.get("Approval status", {}).get("select", {}).get("name")
        pub_status = props.get("Publish status", {}).get("select", {}).get("name")
        if app_status == "Approved" and pub_status in ("Blocked", "Not published"):
            approved_blocked.append(pg)

    if not approved_blocked:
        print("No Approved/Blocked products found")
        return

    # Get first product
    pg = approved_blocked[0]
    props = pg.get("properties", {})
    name = props.get("Name", {}).get("title", [{}])[0].get("plain_text", "Unknown")
    payload = props.get("Payload", {}).get("rich_text", [{}])[0].get("plain_text", "{}")
    cat_prop = props.get("Category", {}).get("rich_text", [{}])[0].get("plain_text", "")
    p = json.loads(payload) if payload else {}

    print(f"Product: {name}")
    print(f"Payload: {json.dumps(p, indent=2)[:500]}")
    print(f"Category prop: '{cat_prop}'")
    print(f"Variants in payload: {len(p.get('variants', []))}")
    print(f"Brand: '{p.get('brand', 'N/A')}'")

    # Check if product already exists
    existing = list(ctx.woo.products(status="any"))
    existing_names = [prod.get('name', '') for prod in existing]
    if name in existing_names:
        print(f"WARNING: Product '{name}' already exists in WooCommerce!")
        print(f"Woo product names containing '{name[:20]}': {[n for n in existing_names if name[:20] in n]}")
    else:
        print(f"Product does not exist in WooCommerce yet")

    # Now try publishing
    cats = {publish._norm(c["name"]): c for c in ctx.woo.categories()}
    print(f"\nCategories loaded: {len(cats)}")

    print(f"\nCalling publish_one() with --apply...")
    try:
        publish.publish_one(ctx, pg, cats, existing)
    except Exception as e:
        print(f"Exception during publish_one: {e}")
        import traceback
        traceback.print_exc()

    # Check result
    updated = notion.query("research")
    for up in updated:
        if up.get("id") == pg.get("id"):
            new_status = up.get("properties", {}).get("Publish status", {}).get("select", {}).get("name")
            reason = up.get("properties", {}).get("Flags", {}).get("rich_text", [{}])[0].get("plain_text", "N/A")
            print(f"\nUpdated Publish status: {new_status}")
            print(f"Reason: {reason}")
            break

if __name__ == "__main__":
    main()