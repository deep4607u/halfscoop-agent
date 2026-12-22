from agent.woo import Woo
w = Woo(dry_run=False)
products = list(w.products(status='any'))

for p in products:
    name = p.get('name', '')
    if any(x in name for x in ['Avvatar Absolute', 'AS-IT-IS ATOM Whey', 'MuscleBlaze Biozyme Whey']):
        images = p.get('images', [])
        print(f"\n=== {name} ===")
        for img in images:
            print(f"  {img.get('src', img.get('id', 'NO SRC'))}")