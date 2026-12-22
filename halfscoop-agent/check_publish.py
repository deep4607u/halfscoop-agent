#!/usr/bin/env python
"""Check Notion status of blocked products and run publish."""
import os
import sys
import json
import time
from pathlib import Path

# Load .env first
ROOT = Path(__file__).parent
for line in (ROOT / ".env").read_text().splitlines():
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"\''))

from agent.notion import Notion

def main():
    notion = Notion()
    db_id = os.environ.get("NOTION_DB_RESEARCH")

    # Query for Approved/Blocked products - use the correct filter structure
    # Notion requires: "filter": {"and": [...], "or": [...]} not nested properly
    resp = notion.query("research")  # default unfiltered query

    # Filter manually in Python
    blocked = []
    for pg in resp:
        props = pg.get("properties", {})
        app_status = props.get("Approval status", {}).get("select", {}).get("name")
        pub_status = props.get("Publish status", {}).get("select", {}).get("name")
        if app_status == "Approved" and pub_status in ("Blocked", "Not published"):
            blocked.append(pg)

    print(f"Found {len(blocked)} Approved/{'Blocked' if 'Blocked' in str([p.get('properties',{}).get('Publish status',{}).get('select',{}).get('name') for p in blocked]) else 'Not published}'} products")

    for pg in blocked[:23]:
        props = pg.get("properties", {})
        name = props.get("Name", {}).get("title", [{}])[0].get("plain_text", "Unknown")
        payload = props.get("Payload", {}).get("rich_text", [{}])[0].get("plain_text", "{}")
        cat = props.get("Category", {}).get("rich_text", [{}])[0].get("plain_text", "")
        p = json.loads(payload) if payload else {}
        payload_cat = p.get("category", "")
        print(f"  {name}: Payload cat='{payload_cat}', Notion cat='{cat}'")

    return blocked

if __name__ == "__main__":
    main()