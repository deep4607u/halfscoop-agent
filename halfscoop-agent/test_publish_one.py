#!/usr/bin/env python
"""Test publishing a single product."""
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
    payload_cat = p.get("category", "")

    print(f"Testing product: {name}")
    print(f"  Payload category: '{payload_cat}'")
    print(f"  Notion Category: '{cat_prop}'")
    print(f"  Will fallback to Notion: {not payload_cat and cat_prop}")

    # Test publish_one directly
    cats = {publish._norm(c["name"]): c for c in ctx.woo.categories()}
    existing = list(ctx.woo.products(status="any"))

    print(f"\nTesting category lookup:")
    print(f"  _norm('{cat_prop}') = '{publish._norm(cat_prop)}'")
    if publish._norm(cat_prop) in cats:
        print(f"  Found category: {cats[publish._norm(cat_prop)]['name']} (id: {cats[publish._norm(cat_prop)]['id']})")
    else:
        print(f"  Category NOT FOUND!")

    # Now try publishing
    print(f"\nCalling publish_one()...")
    publish.publish_one(ctx, pg, cats, existing)

    # Check result
    updated = notion.query("research")
    for up in updated:
        if up.get("id") == pg.get("id"):
            new_status = up.get("properties", {}).get("Publish status", {}).get("select", {}).get("name")
            print(f"\nUpdated Publish status: {new_status}")
            break

if __name__ == "__main__":
    main()