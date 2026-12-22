#!/usr/bin/env python
"""Fix incomplete Payloads by re-running analysis."""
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
from agent import research
from agent.notion import Notion

class Args:
    apply = True
    no_notion = False
    manual_llm = False
    limit = 0

def main():
    ctx = make_ctx(Args(), need_wp=True)
    notion = Notion()
    pages = notion.query("research")

    approved_blocked = []
    for pg in pages:
        props = pg.get("properties", {})
        app_status = props.get("Approval status", {}).get("select", {}).get("name")
        pub_status = props.get("Publish status", {}).get("select", {}).get("name")
        if app_status == "Approved" and pub_status in ("Blocked", "Not published"):
            approved_blocked.append(pg)

    print(f"Found {len(approved_blocked)} products to fix")

    cats = [c["name"] for c in ctx.woo.categories()]
    existing = list(ctx.woo.products(status="any"))

    for pg in approved_blocked:
        props = pg.get("properties", {})
        name = props.get("Name", {}).get("title", [{}])[0].get("plain_text", "Unknown")
        payload_str = props.get("Payload", {}).get("rich_text", [{}])[0].get("plain_text", "{}")
        cat_prop = props.get("Category", {}).get("rich_text", [{}])[0].get("plain_text", "")
        p = json.loads(payload_str) if payload_str else {}

        print(f"\n{'='*60}")
        print(f"Fixing: {name}")
        print(f"  Current: brand='{p.get('brand', '')}', hsf_url='{p.get('hsf_url', '')}', variants={len(p.get('variants', []))}")

        # Extract brand from name (first word)
        brand_guess = name.split()[0] if name.split() else ""
        base_name_guess = " ".join(name.split()[1:]) if len(name.split()) > 1 else name

        # Create a group dict for analyse()
        g = {
            "brand": p.get("brand") or brand_guess,
            "base_name": p.get("base_name") or base_name_guess,
            "category": cat_prop,
            "items": p.get("variants", []) if p.get("variants") else [{"flavour": None, "size": None, "pack": None}],
            "market": []
        }

        print(f"  Using: brand='{g['brand']}', base_name='{g['base_name']}', category='{g['category']}'")

        # Run analyse (no LLM, just HSF/official page finding)
        try:
            a = research.analyse(ctx, g)
            print(f"  Analysis result: hsf_page={'yes' if a['hsf_page'] else 'no'}, variants={len(a['variants'])}, images={len(a['images'])}")

            if a["hsf_page"]:
                print(f"  HSF URL: {a['hsf_page'].url}")
            if a["variants"]:
                for v in a["variants"][:3]:
                    print(f"    Variant: {v['match_text']} -> {v['price']} ({v['rule']})")

            # Update Payload with new data
            new_payload = {
                "name": a["name"],
                "brand": g["brand"],
                "base_name": g["base_name"],
                "category": g["category"],
                "short_description": a["desc"].get("short_description", ""),
                "description": a["desc"].get("description", ""),
                "images": a["images"],
                "variants": a["variants"],
                "hsf_url": a["hsf_page"].url if a["hsf_page"] else "",
                "seo": {
                    "title": a["desc"].get("title", "") if isinstance(a["desc"], dict) else "",
                    "metadesc": a["desc"].get("metadesc", "") if isinstance(a["desc"], dict) else "",
                    "focuskw": a["desc"].get("focuskw", "") if isinstance(a["desc"], dict) else "",
                    "slug": a["desc"].get("slug", "") if isinstance(a["desc"], dict) else ""
                }
            }

            # Save to Notion
            notion.update(pg["id"], {"Payload": Notion.rich(json.dumps(new_payload))})
            print(f"  ✓ Updated Payload")

        except Exception as e:
            print(f"  ✗ Error: {e}")
            import traceback
            traceback.print_exc()

    print("\nDone!")

if __name__ == "__main__":
    main()