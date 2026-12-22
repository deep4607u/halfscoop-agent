"""Backfill images for published products that have 0 images."""
import json

from . import notion as N
from .config import env
from .ctx import Ctx
from .hsf import Reader
from .woo import Woo
from .wp import WP


def _norm(s):
    return " ".join(sorted(s.replace("&amp;", "&").split()))


def find_source_page(ctx, name, brand, source_urls):
    """Try to find the product page from various sources."""
    # 1. Try source URLs
    if source_urls:
        urls = [u.strip() for u in source_urls.split("\n") if u.strip()]
        for url in urls:
            try:
                pg = ctx.reader.fetch(url)
                if pg.status == "ok" and pg.variants:
                    want = set(name.lower().split())
                    got = set(pg.name.lower().split())
                    if len(want & got) / len(want) >= 0.3:
                        return pg
            except Exception:
                pass

    # 2. Try HSF direct search
    hsf_page = ctx.reader.fetch(name)
    if hsf_page.status == "ok" and hsf_page.variants:
        return hsf_page

    # 3. Try HSF search
    for t, u in ctx.reader.search(name):
        try:
            pg = ctx.reader.fetch(u)
            if pg.status == "ok" and pg.variants:
                want = set(name.lower().split())
                got = set(pg.name.lower().split())
                if len(want & got) / len(want) >= 0.3:
                    return pg
        except Exception:
            pass

    # 4. Try official brand site
    if brand:
        brand_lower = brand.lower()
        brand_urls = {
            "fast&up": "https://www.fastandup.in",
            "as-it-is": "https://asitisnutrition.com",
            "asitis": "https://asitisnutrition.com",
            "as-it-is nutrition": "https://asitisnutrition.com",
            "muscletech": "https://www.muscletech.com",
            "optimum nutrition": "https://www.onindia.com",
            "on": "https://www.onindia.com",
            "muscleblaze": "https://www.muscleblaze.com",
            "nakpro": "https://nakpro.com",
            "avvatar": "https://avvatar.com",
            "wellcore": "https://wellcore.in",
            "wellversed": "https://wellversed.in",
            "nutrabay": "https://nutrabay.com",
            "bigflex": "https://bigflex.in",
            "dna": "https://dnasupplements.in",
            "qnt": "https://qntsport.com",
            "pintola": "https://pintola.in",
            "alpino": "https://alpino.in",
            "black beast": "https://blackbeastnutrition.com",
            "blackbeast": "https://blackbeastnutrition.com",
            "gnc": "https://www.gnc.com",
            "myprotein": "https://www.myprotein.in",
            "healthkart": "https://www.healthkart.com",
        }
        base_url = brand_urls.get(brand_lower)
        if base_url:
            from urllib.parse import quote_plus
            # Try multiple search terms for better matching
            search_terms = [
                name,
                name.replace(brand, "").strip(),  # Remove brand
                " ".join(name.split()[1:]),  # Remove first word (brand)
            ]
            # Also try brand-specific terms
            if "fast&up" in brand_lower:
                search_terms.append("Plant Protein")
                search_terms.append("BCAA")
                search_terms.append("Pre Workout")
            elif "nutrabay" in brand_lower:
                search_terms.append("Whey")
                search_terms.append("Creatine")

            for term in search_terms:
                if not term.strip():
                    continue
                try:
                    search_url = f"{base_url}/search?q={quote_plus(term)}"
                    resp = ctx.reader._get(search_url)
                    if resp.ok:
                        from bs4 import BeautifulSoup
                        soup = BeautifulSoup(resp.text, 'html.parser')
                        for a in soup.find_all('a', href=True):
                            href = a['href'].split('#')[0]
                            text = a.get_text(' ', strip=True)
                            if not text:
                                continue
                            if '/product' in href or '/products/' in href:
                                full_url = href if href.startswith('http') else base_url + href
                                # More lenient matching
                                want = set(name.lower().split())
                                got = set(text.lower().split())
                                # Brand must match at minimum
                                if brand.lower() in text.lower() or any(w in text.lower() for w in want):
                                    pg = ctx.reader.fetch(full_url)
                                    if pg.status == "ok" and pg.variants:
                                        return pg
                except Exception:
                    pass

    return None


def backfill_images():
    """Find products with 0 images and add images from source pages."""
    woo = Woo(dry_run=False)
    wp = WP(dry_run=False)
    notion = N.Notion()
    reader = Reader()

    # Get all products
    products = list(woo.products(limit=0, status="any"))
    print(f"Found {len(products)} total products")

    # Find products with 0 images
    no_image_products = [p for p in products if not p.get("images")]
    print(f"Products with 0 images: {len(no_image_products)}")

    for p in no_image_products:
        pid = p["id"]
        name = p["name"]
        print(f"\nProcessing: {name} (ID: {pid})")

        # Try to find the Notion page for this product
        notion_name = name.replace("&amp;", "&")
        notion_pages = notion.query("research", {"and": [
            {"property": "Name", "title": {"equals": notion_name}}
        ]})

        if not notion_pages:
            print(f"  No Notion page found for {name}")
            continue

        pg = notion_pages[0]
        payload = N.get_text(pg, "Payload")
        if not payload:
            print(f"  No payload in Notion for {name}")
            continue

        p_data = json.loads(payload)
        brand = p_data.get("brand") or N.get_text(pg, "Brand") or ""
        source_urls = N.get_text(pg, "Source URLs")

        # Also get brand from Notion if not in payload
        if not brand:
            brand = N.get_text(pg, "Brand")

        # Create a mock ctx for finding source page
        class MockCtx:
            def __init__(self):
                self.reader = reader

        ctx = MockCtx()
        source_page = find_source_page(ctx, name, brand, source_urls)

        if not source_page or not source_page.images:
            print(f"  No source page with images found for {name}")
            continue

        print(f"  Found source page: {source_page.url}")
        print(f"  Images: {source_page.images}")

        # Upload images
        images = []
        for i, src in enumerate(source_page.images[:5]):
            alt = name if i == 0 else f"{name} - image {i + 1}"
            try:
                mid = wp.upload_image(src, f"{name} {i + 1}", alt)
                images.append({"id": mid})
                print(f"  Uploaded image {i+1}: {src} -> media ID {mid}")
            except Exception as e:
                print(f"  Failed to upload {src}: {e}")
                images.append({"src": src, "alt": alt})

        if not images:
            print(f"  No images uploaded for {name}")
            continue

        # Update WooCommerce product
        try:
            result = woo.update_product(pid, {"images": images})
            print(f"  Updated product {pid} with {len(images)} images")
        except Exception as e:
            print(f"  Failed to update product {pid}: {e}")


if __name__ == "__main__":
    backfill_images()