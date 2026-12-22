import requests
from bs4 import BeautifulSoup
from agent.woo import Woo

woo = Woo(dry_run=False)

search_url = "https://www.google.com/search?q=GNC+Triomega+Fish+Oil+image+site:gnc.com"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

try:
    r = requests.get("https://www.gnc.com/search?q=Triomega+Fish+Oil", headers=headers, timeout=15)
    print(f"GNC Search status: {r.status_code}")
    if r.status_code == 200:
        soup = BeautifulSoup(r.text, "html.parser")
        images = []
        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src")
            if src and any(ext in src.lower() for ext in [".jpg", ".jpeg", ".png"]) and not any(x in src.lower() for x in ["logo", "icon", "svg"]):
                if src.startswith("//"): src = "https:" + src
                if src not in images: images.append(src)
        print(f"Found {len(images)} images")
        if images:
            payload = [{"src": img} for img in images[:2]]
            res = woo.update_product(3852, {"images": payload, "status": "publish"})
            print(f"Updated GNC product 3852 successfully.")
except Exception as e:
    print(f"Error GNC search: {e}")
