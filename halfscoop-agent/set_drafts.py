from agent.woo import Woo
import datetime

woo = Woo(dry_run=False)

product_ids = [3855, 3852, 3571, 3523, 3501]
report_lines = []

print("Setting products without verified images to Draft status per Rule 7...")
for pid in product_ids:
    p = woo.product(pid)
    name = p['name']
    sku = p.get('sku', '')
    print(f"Switching product ID {pid} ({name}) to draft...")
    res = woo.update_product(pid, {"status": "draft"})
    report_lines.append(f"SKU: {sku or 'N/A'} | ID: {pid} | Product: {name} | Status changed to: DRAFT (No verified image match found)")

report_content = f"# Image Verification & Draft Report - {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n" + "\n".join(report_lines)
report_path = f"logs/image_report-{datetime.datetime.now().strftime('%Y%m%d-%H%M')}.md"

with open(report_path, "w", encoding="utf-8") as f:
    f.write(report_content)

print(f"Report saved to {report_path}")
