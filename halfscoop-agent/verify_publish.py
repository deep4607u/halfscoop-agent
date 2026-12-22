#!/usr/bin/env python
"""Run publish-approved and capture results."""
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

class Args:
    apply = True
    no_notion = False
    manual_llm = False
    limit = 0

def main():
    # Check WooCommerce categories
    a = Args()
    ctx = make_ctx(a, need_wp=True)

    cats = ctx.woo.categories()
    print(f"WooCommerce has {len(cats)} categories")

    # List them
    for c in cats:
        print(f"  {c.get('id')}: {c.get('name')} (slug: {c.get('slug')})")

    # Check which categories we need
    notion_cats = [
        "BCAAs", "Multivitamins", "Pre-Workout", "glutamin", "Omega/Fish Oil",
        "Raw Whey Isolate", "creatine", "Omega/Fish Oil", "Health Food & Drinks",
        "Whey Proteins isolate", "Whey Proteins", "Health Food & Drinks"
    ]

    print("\nChecking needed categories:")
    cat_norm = lambda s: " ".join(sorted(s.replace("&amp;", "&").split()))

    cat_ids = {cat_norm(c["name"]): c for c in cats}
    for nc in notion_cats:
        norm = cat_norm(nc)
        if norm in cat_ids:
            print(f"  ✓ {nc} (normalized: {norm})")
        else:
            print(f"  ✗ {nc} (normalized: {norm}) - MISSING")

    # Now run publish
    print("\nRunning publish.run()...")
    publish.run(ctx)

    print(f"\nStats: {ctx.stats}")

if __name__ == "__main__":
    main()