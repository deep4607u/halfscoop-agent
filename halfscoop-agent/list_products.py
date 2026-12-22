from agent.woo import Woo
import json

# Initialize Woo with dry_run=True (default) to just list
woo = Woo(dry_run=True)
products = list(woo.products(limit=50))
for p in products:
    print(f"ID: {p['id']}, Name: {p['name']}, Images: {len(p['images'])}")
