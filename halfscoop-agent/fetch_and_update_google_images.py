import requests
from bs4 import BeautifulSoup
import json
from agent.woo import Woo

woo = Woo(dry_run=False)

# Official product pages
targets = [
    {"id": 3855, "url": "https://hkvitals.com/collections/omega/products/hk-vitals-fish-oil"},
    {"id": 3852, "url": "https://www.gnc.com/fish-oil-omegas/735363.html"},
    {"id": 3571, "url": "https://nutrabay.com/product/nutrabay-l-glutamine"},
    {"id": 3523, "url": "https://nutrabay.com/product/nutrabay-gold-100-whey-protein-isolate"},
    {"id": 3501, "url": "https://in.fastandup.com/products/plant-protein-powder"}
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

        # Try schema.org JSON-LD first
        for s in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(s.string or s.get_text() or "")
                # walk or check for image
                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and "image" in item:
                            img = item["image"]
                            if isinstance(img, list): images.extend(img)
                            elif isinstance(img, str): images.append(img)
                elif isinstance(data, dict):
                    if "image" in data:
                        img = data["image"]
                        if isinstance(img, list): images.extend(img)
                        elif isinstance(img, str): images.append(img)
            except Exception:
                pass

        # Try OpenGraph
        if not images:
            og_img = soup.find("meta", property="og:image")
            if og_img and og_img.get("content"):
                images.append(og_img["content"])

        # Try finding high-res product images in img tags
        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src") or img.get("data-lazy-src")
            if src and any(k in src.lower() for k in ["product", "cdn", "shop", "media"]):
                if src.startswith("//"):
                    src = "https:" + src
                elif src.startswith("/"):
                    from urllib.parse import urljoin
                    src = urljoin(url, src)
                if src not in images and not any(x in src.lower() for x in ["logo", "icon", "banner", "footer"]):
                    images.append(src)

        # Filter and clean up image URLs
        valid_images = []
        for img in images:
            if isinstance(img, str) and img.startswith("http") and not any(x in img.lower() for x in ["logo", "icon", "banner"]):
                if img not in valid_images:
                    valid_images.append(img)

        print(f"Found {len(valid_images)} images: {valid_images[:3]}")

        if valid_images:
            images_payload = [{"src": url} for url in valid_images[:3]]
            res = woo.update_product(pid, {"images": images_payload, "status": "publish"})
            print(f"Updated product ID {pid} successfully (status published with images).")
        else:
            print(f"No valid images found for ID {pid}")

    except Exception as e:
        print(f"Error processing {url}: {e}")
