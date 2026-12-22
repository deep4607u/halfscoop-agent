#!/usr/bin/env python3
"""
Script to mark blocked products as 'Not published' in Notion.
Run this to fix products that were approved but couldn't be published due to missing prices.
"""
import json
from agent.notion import Notion

def fix_blocked_products():
    n = Notion(enabled=True)

    # Query all research entries - get up to 500
    results = n.query('research', limit=500)
    updated = 0
    skipped = 0

    # Helper functions from notion Schema
    def select(s): return {"select": {"name": str(s).replace(",", ";")[:100]} if s else None}
    def rich(s): return {"rich_text": [{"text": {"content": str(s)}}] if s else []}

    for r in results:
        page_id = r.get('id')
        props = r.get('properties', {})

        rec = props.get('Recommendation', {}).get('select', {}).get('name', '')
        pub_status = props.get('Publish status', {}).get('select', {}).get('name', '')
        approval = props.get('Approval status', {}).get('select', {}).get('name', '')
        flags_property = props.get('Flags', {}).get('rich_text', [])
        flags = flags_property[0].get('plain_text', '') if flags_property else ''
        name_prop = props.get('Name', {}).get('title', [{}])[0].get('text', {}).get('content', '')

        # Check if product is blocked (no price source)
        is_blocked = (
            'No verifiable reference price' in flags or
            'No variants with verifiable prices' in flags or
            rec == 'Skip'
        )

        # If blocked and not already marked as Not published, update it
        if is_blocked and pub_status != 'Not published':
            print(f'Updating: {name_prop[:60]}...')
            # Update to Not published and Pending approval (so it can be reviewed)
            updates = {
                'Publish status': select('Not published'),
                'Approval status': select('Pending'),
                'Flags': rich(f'{flags}\n\nBLOCKED: No price source available - review required before approval')
            }
            try:
                n.update(page_id, updates)
                updated += 1
            except Exception as e:
                print(f'  Error: {e}')
                skipped += 1
        else:
            skipped += 1

    print(f'\nTotal updated: {updated}')
    print(f'Total skipped (already correct or error): {skipped}')
    return updated

if __name__ == '__main__':
    fix_blocked_products()