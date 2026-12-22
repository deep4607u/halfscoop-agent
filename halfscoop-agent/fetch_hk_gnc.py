import requests
from bs4 import BeautifulSoup
import json
from agent.woo import Woo

woo = Woo(dry_run=False)

targets = [
    {"id": 3855, "url": "https://www.healthkart.com/sv/healthkart-hk-vitals-omega-3-fish-oil/SP-129215"},
    {"id": 3852, "url": "https://www.gnc.com/brands/gnc-fish-oil-brand.html"}
]

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

for target in targets:
    pid = target["id"]
    url = target["url"]
    print(f"\nFetching images for product ID {pid} from {url}")
    try:
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code != 200:
            print(f"Failed to fetch {url}: status {r.status_code}")
            continue

        soup = BeautifulSoup(r.text, "html.parser")
        images = []

        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src") or img.get("data-lazy-src")
            if src and any(k in src.lower() for k in ["product", "cdn", "shop", "media", "images"]):
                if src.startswith("//"):
                    src = "https:" + src
                elif src.startswith("/"):
                    from urllib.parse import urljoin
                    src = urljoin(url, src)
                if src not in images and not any(x in src.lower() for x in ["logo", "icon", "banner", "footer", "svg"]):
                    if any(src.lower().endswith(ext) for ext in [".jpg", ".jpeg", ".png"]):
                        images.append(src)

        print(f"Found valid jpg/png images: {images[:3]}")
        if images:
            images_payload = [{"src": url} for url in images[:2]]
            res = woo.update_product(pid, {"images": images_payload, "status": "publish"})
            print(f"Updated product ID {pid} successfully.")
    except Exception as e:
        print(f"Error: {e}")
