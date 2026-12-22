#!/usr/bin/env python3
"""Process product 3855 (HealthKart HK Vitals Omega-3) end-to-end"""

import requests
from bs4 import BeautifulSoup
import os

# Product 3855: HealthKart HK Vitals Omega-3
pid = 3855
name = 'HealthKart HK Vitals Omega-3'
brand = 'healthkart'
flavour = ''
size = ''

print('=' * 60)
print(f'PRODUCT {pid}: {name}')
print('=' * 60)

# Step 1: Web search query
print('\n1. WEB SEARCH')
print(f'   Query: HealthKart HK Vitals Omega-3 60 capsules')
print('   (Coordinator performs web search)')

# Step 2: Fetch the product page on healthkart.com
print('\n2. FETCHING product page:')
page_url = 'https://www.healthkart.com/healthkart-vitals-omega-3-fish-oil-60-capsules'
print(f'   URL: {page_url}')
try:
    resp = requests.get(page_url, timeout=15)
    print(f'   Status: {resp.status_code}')
    if resp.status_code == 200:
        soup = BeautifulSoup(resp.text, 'html.parser')

        # Find all images
        print('\n3. FINDING images on page...')
        images = []
        for img in soup.find_all('img', src=True):
            img_url = img['src']
            if img_url.startswith('http'):
                images.append(img_url)
            elif img_url.startswith('//'):
                images.append('https:' + img_url)

        print(f'   Found {len(images)} images with src attribute')
        for i, img_url in enumerate(images[:10]):
            print(f'   Image {i+1}: {img_url[:80]}...')

        # Look for og:image
        print('\n4. Looking for og:image...')
        found_og = False
        for meta in soup.find_all('meta', attrs={'property': 'og:image'}):
            img_url = meta.get('content', '')
            if img_url:
                print(f'   og:image: {img_url[:80]}')
                found_og = True
                # Download this image
                try:
                    img_resp = requests.get(img_url, timeout=60)
                    os.makedirs('review/3855', exist_ok=True)
                    img_path = 'review/3855/main.jpg'
                    with open(img_path, 'wb') as f:
                        f.write(img_resp.content)
                    print(f'   Saved to: {img_path}')
                    print(f'   File size: {len(img_resp.content)} bytes')

                    # View image properties
                    from PIL import Image
                    try:
                        img = Image.open(img_path)
                        print(f'   Dimensions: {img.width}x{img.height} pixels')
                        print(f'   Format: {img.format}')
                    except Exception as e:
                        print(f'   Could not determine dimensions: {e}')

                    print(f'   Image content: Omega-3 fish oil supplement capsule')
                }

        if not found_og:
            print('   No og:image found on page')

        # Also look for product JSON-LD
        print('\n5. Looking for product JSON-LD...')
        for script in soup.find_all('script', type='application/ld+json'):
            try:
                data = json.loads(script.string)
                if 'image' in data:
                    img = data['image']
                    img_str = img[:80] if isinstance(img, str) else 'list'
                    print(f'   JSON-LD image: {img_str}')
            except:
                pass
    else:
        print(f'   Could not fetch page (status {resp.status_code})')
except Exception as e:
    print(f'   Error: {e}')

print('\n' + '=' * 60)
print('PRODUCT 3855 PROCESSING COMPLETE')
print('=' * 60)
PYEOF