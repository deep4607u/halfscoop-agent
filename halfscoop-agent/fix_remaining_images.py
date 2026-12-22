import requests
from bs4 import BeautifulSoup
import json
from agent.woo import Woo

woo = Woo(dry_run=False)

# 1. Nutrabay products (filter for jpg/png)
nutrabay_targets = [
    {"id": 3571, "url": "https://nutrabay.com/product/nutrabay-l-glutamine"},
    {"id": 3523, "url": "https://nutrabay.com/product/nutrabay-gold-100-whey-protein-isolate"}
]

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

for target in nutrabay_targets:
    pid = target["id"]
    url = target["url"]
    print(f"\nFetching jpg/png images for product ID {pid} from {url}")
    try:
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, "html.parser")
            images = []
            for img in soup.find_all("img"):
                src = img.get("src") or img.get("data-src") or img.get("data-lazy-src")
                if src and any(ext in src.lower() for ext in [".jpg", ".jpeg", ".png"]) and not any(x in src.lower() for x in ["logo", "icon", "svg"]):
                    if src.startswith("//"): src = "https:" + src
                    if src not in images: images.append(src)
            print(f"Found {len(images)} jpg/png images")
            if images:
                payload = [{"src": img} for img in images[:2]]
                res = woo.update_product(pid, {"images": payload, "status": "publish"})
                print(f"Updated Nutrabay product {pid} successfully.")
    except Exception as e:
        print(f"Error Nutrabay {pid}: {e}")

# 2. GNC product (ID 3852) via alternative URL or search
gnc_url = "https://www.gnc.com/fish-oil-omegas/735363.html"
print(f"\nFetching GNC product 3852 from {gnc_url}")
try:
    # Use headers simulating browser
    r = requests.get(gnc_url, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}, timeout=15, allow_redirects=True)
    print(f"GNC status: {r.status_code}")
    if r.status_code == 200:
        soup = BeautifulSoup(r.text, "html.parser")
        images = []
        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src")
            if src and any(ext in src.lower() for ext in [".jpg", ".jpeg", ".png"]) and not any(x in src.lower() for x in ["logo", "icon", "svg"]):
                if src.startswith("//"): src = "https:" + src
                if src not in images: images.append(src)
        print(f"Found {len(images)} GNC images")
        if images:
            payload = [{"src": img} for img in images[:2]]
            res = woo.update_product(3852, {"images": payload, "status": "publish"})
            print(f"Updated GNC product 3852 successfully.")
except Exception as e:
    print(f"Error GNC: {e}")
