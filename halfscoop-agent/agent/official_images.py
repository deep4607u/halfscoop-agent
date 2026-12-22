"""Fetch product images from official brand websites using sitemap parsing (for Shopify/Shopware brands).

Brand sitemaps (e.g., asitisnutrition.com/sitemap_products_1.xml) include
<image:image> tags with direct product image URLs. This is reliable and
does not require browser automation.

Playwright browser fallback is available but currently blocked on Shopify
sites. Use sitemap parsing as the primary approach.
"""
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Optional

try:
    import requests
except ImportError:
    requests = None


@dataclass
class OfficialImageResult:
    images: list[str]
    success: bool
    error: str = ""


# Brand-specific sitemap configurations
BRAND_SITEMAPS = {
    "asitis": {
        "sitemap_index": "https://asitisnutrition.com/sitemap.xml",
        "products_sitemap_pattern": "sitemap_products_",
    },
    "muscleblaze": {
        "sitemap_index": "https://muscleblaze.com/sitemap.xml",
        "products_sitemap_pattern": "sitemap_products_",
    },
    "optimum nutrition": {
        "sitemap_index": "https://optimumnutrition.com/sitemap.xml",
        "products_sitemap_pattern": "sitemap_products_",
    },
    "nakpro": {
        "sitemap_index": "https://nakpronutrition.com/sitemap.xml",
        "products_sitemap_pattern": "sitemap_products_",
    },
    "avvatar": {
        "sitemap_index": "https://avvatar.in/sitemap.xml",
        "products_sitemap_pattern": "sitemap_products_",
    },
    # Myprotein and other brands can be added here if they have accessible sitemaps with images
}


def _detect_brand(product_name: str) -> Optional[str]:
    """Detect brand from product name to pick the right sitemap config."""
    name_lower = product_name.lower()
    # Handle special case: AS-IT-IS -> asitis
    if "as-it-is" in name_lower or "asitis" in name_lower:
        return "asitis"
    for brand in BRAND_SITEMAPS:
        if brand in name_lower:
            return brand
    return None


def _fetch_products_sitemap(brand: str) -> Optional[str]:
    """Fetch the products sitemap URL for a brand by parsing the sitemap index."""
    if not requests:
        return None

    config = BRAND_SITEMAPS.get(brand)
    if not config or not config.get("sitemap_index"):
        return None

    try:
        r = requests.get(config["sitemap_index"], timeout=30)
        if r.status_code != 200:
            return None

        # Parse sitemap index to find products sitemap
        root = ET.fromstring(r.text)
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

        pattern = config.get("products_sitemap_pattern", "sitemap_products_")
        for sitemap in root.findall(".//sm:sitemap/sm:loc", ns):
            loc = sitemap.text.strip()
            if pattern in loc:
                return loc

    except Exception:
        pass
    return None


from .matcher import tokens, containment

def _parse_products_sitemap(sitemap_url: str, product_name: str) -> list[str]:
    """Parse a brand's products sitemap for image URLs matching the product name."""
    if not requests:
        return []

    try:
        r = requests.get(sitemap_url, timeout=30)
        if r.status_code != 200:
            return []

        # Parse XML with namespace handling
        root = ET.fromstring(r.text)
        ns = {
            "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
            "image": "http://www.google.com/schemas/sitemap-image/1.1",
        }

        # 1. Find the best matching URL
        best_match_url = None
        best_match_score = 0.0
        product_tokens = tokens(product_name)

        for url_node in root.findall('sm:url', ns):
            loc = url_node.find('sm:loc', ns)
            if loc is not None:
                url_text = loc.text.strip()
                # Use URL path as part of the match
                url_tokens = tokens(url_text)
                score = containment(product_tokens, url_tokens)
                if score > best_match_score:
                    best_match_score = score
                    best_match_node = url_node
                    best_match_url = url_text

        # 2. If a good match is found, extract images for that specific URL
        if best_match_score > 0.6 and best_match_node is not None:
            images = []
            for image_loc in best_match_node.findall('image:image/image:loc', ns):
                url = image_loc.text.strip()
                if url and (url.startswith("http://") or url.startswith("https://")):
                    base_url = url.split("?")[0].split("#")[0]
                    if any(base_url.lower().endswith(ext) for ext in [".jpg", ".jpeg", ".png", ".webp", ".gif"]):
                        if url not in images:
                            images.append(url)
            return images[:6]

        return []

    except Exception:
        return []


def fetch_official_images_from_sitemap(
    product_name: str,
    brand: Optional[str] = None,
) -> OfficialImageResult:
    """Fetch official brand images by parsing the brand's products sitemap.

    This works for brands whose sitemaps include <image:image> tags (AS-IT-IS confirmed working).
    Other brands will return an error/failure.

    Args:
        product_name: Full product name (used to detect brand and for logging)
        brand: Optional brand name; auto-detected from product_name if not provided

    Returns:
        OfficialImageResult with list of image URLs, or failure info
    """
    brand = brand or _detect_brand(product_name)
    if not brand:
        return OfficialImageResult([], False, "Could not detect brand from product name")

    config = BRAND_SITEMAPS.get(brand)
    if not config or not config.get("sitemap_index"):
        return OfficialImageResult(
            [], False, f"No sitemap configured for brand: {brand}"
        )

    # Find the products sitemap URL
    products_sitemap = _fetch_products_sitemap(brand)
    if not products_sitemap:
        return OfficialImageResult(
            [], False, f"Could not find products sitemap for brand: {brand}"
        )

    # Parse it for images matching this specific product
    images = _parse_products_sitemap(products_sitemap, product_name)
    if not images:
        return OfficialImageResult([], False, f"No images found in products sitemap for {brand}")

    return OfficialImageResult(images, True, "")


# Synchronous wrapper for use in non-async code
def fetch_official_images_sync(
    product_name: str,
    brand: Optional[str] = None,
) -> OfficialImageResult:
    """Synchronous wrapper for fetch_official_images_from_sitemap."""
    return fetch_official_images_from_sitemap(product_name, brand)


def fetch_official_images_for_product(
    product_name: str,
    brand: Optional[str] = None,
    use_playwright_fallback: bool = False,
) -> OfficialImageResult:
    """
    Fetch official brand images with optional Playwright fallback.

    Primary method: sitemap parsing (reliable for Shopify brands like AS-IT-IS).
    Fallback: Playwright browser automation (blocked on many Shopify sites).

    Returns OfficialImageResult with images list.
    """
    # Try sitemap parsing first
    result = fetch_official_images_from_sitemap(product_name, brand)
    if result.success and result.images:
        return result

    # Fallback to Playwright if enabled and available
    if use_playwright_fallback:
        try:
            from .official_images import fetch_official_images as pw_fetch
            return pw_fetch(product_name, brand)
        except Exception as e:
            # If sitemap already failed, just return the sitemap error
            pass

    # No images available via current methods
    return OfficialImageResult([], False, "No official images available via sitemap parsing")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        product = " ".join(sys.argv[1:])
        result = fetch_official_images_sync(product)
        print(f"Success: {result.success}")
        print(f"Error: {result.error}")
        print(f"Images ({len(result.images)}):")
        for img in result.images:
            print(f"  {img}")
    else:
        # Quick test: AS-IT-IS ATOM Whey
        result = fetch_official_images_sync("AS-IT-IS ATOM Whey Protein")
        print(f"\nAS-IT-IS ATOM Whey test:")
        print(f"Success: {result.success}")
        print(f"Error: {result.error}")
        print(f"Images ({len(result.images)}):")
        for img in result.images[:3]:
            print(f"  {img}")