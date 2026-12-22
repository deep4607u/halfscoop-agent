# Image Agent for HalfScoop WooCommerce Store

This agent finds products missing images, searches the web for correct product photos,
validates them against strict criteria, and optionally publishes them to the website.

## 📋 Overview

**Goal:** Find published products that have a title and description but no image (or only a placeholder),
find the correct product image on the web, download it, and add it to the product on your website.

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install requests beautifulsoup4 python-dotenv
```

### 2. Configure Environment
```bash
# Copy the example env file
cp .env.example .env

# Edit .env with your credentials:
# - WOO_URL: Your WooCommerce store URL (e.g., https://halfscoop.com)
# - WC_KEY: WooCommerce REST API consumer key
# - WC_SECRET: WooCommerce REST API consumer secret
# - WP_USER: WordPress username (usually 'admin')
# - WP_APP_PASSWORD: WordPress application password (generate from WP → Profile → Application Passwords)
```

### 3. Test Mode (Dry Run - Recommended First Step)
```bash
# Run on 3 products in dry-run mode (searches web, writes reports, does NOT update website)
python image_agent.py --test

# OR run with explicit dry-run mode (processes all products without images)
python image_agent.py --dry-run
```

### 4. Review the Results
After a dry-run, review files in the `./review/` directory:
- `report.html` - HTML summary of all image searches and validations
- `report.csv` - CSV log of all processed products
- `review/<pid>-<slug>/` - Per-product review directory with:
  - `source.txt` - All candidate image source URLs
  - `report.html` - Product-specific validation report
  - `images.json` - Best images found (in publish mode)

### 5. Publish Approved Products
When you're ready to publish images to your website:

```bash
# Method 1: Approve specific products (creates ./review/approved.txt)
#   1. Edit ./review/report.csv or ./review/*.html to mark which products to approve
#   2. Create file: ./review/approved.txt with one product ID per line
python image_agent.py --publish

# Method 2: Approve all processed products
python image_agent.py --publish --all
```

### 6. Undo/Publish Rollback
If you need to undo a publish operation:
```bash
# Restore the last product's state from backup
python image_agent.py --undo
```

The agent automatically saves a `backup.json` before each publish operation,
enabling safe rollback.

## 🎯 How It Works

### Dry Run Mode (Default)
1. Fetches all products from WooCommerce API
2. Identifies products with no images or placeholder images
3. For each product:
   - Extracts the brand from the product name
   - Searches the brand's official website for product images
   - Validates each candidate image against strict criteria:
     - Shows the exact same product with same flavour/pack size
     - At least 800px on the long side
     - No watermark, no other store's logo, no promo banner
     - Clean product shot, ideally on plain background
   - Writes a detailed review report
4. Saves all findings to `./review/` directory
5. **Does NOT update your website**

### Publish Mode
1. All dry-run steps above, plus:
2. Backs up current product data to `./backup/backup.json`
3. Uploads validated images to WordPress media library
4. Updates the WooCommerce product with new image IDs
5. Verifies the update was successful
6. Logs all actions to `./log.csv`

## 📁 Directory Structure

```
halfscoop-agent/
├── image_agent.py          # Main agent script
├── .env                    # Your secrets (created from .env.example)
├── .env.example            # Template env file
├── review/
│   ├── report.html         # HTML report of all products
│   ├── report.csv          # CSV log of all products
│   ├── approved.txt        # (created before publish) product IDs to approve
│   └── <pid>-<slug>/       # Per-product review directory
│       ├── source.txt      # All candidate image URLs
│       ├── report.html     # Product-specific validation report
│       └── images.json     # Best images found (publish mode)
├── backup/
│   └── backup.json         # (created before publish) product backup for undo
└── log.csv                 # Appended log of all actions
```

## ⚠️ Safety Features

- **Dry run by default**: Never modifies your website without explicit `--publish` flag
- **Backup before publish**: Saves `backup.json` before any changes, enabling `--undo`
- **Rate limiting**: Built-in delays between API calls to avoid overwhelming services
- **Retry logic**: Failed requests are retried a few times with exponential backoff
- **Strict validation**: Only images passing ALL criteria are accepted; missing image is preferred over a wrong one
- **No destructive changes**: Title, description, price, stock, categories, and SEO fields are never modified

## 🔍 Image Validation Criteria

Images are accepted only if ALL of these are true:
- ✅ Shows the exact same product with the same flavour and pack size
- ✅ At least 800px on the long side (not blurry)
- ✅ No watermark, no other store's logo, no promo banner
- ✅ Clean product shot, ideally on plain background
- ✅ Product name appears in the image URL or page context

If no image passes, the product is skipped and the reason is recorded. A missing image is better than a wrong one.

## 📦 Requires

- Python 3.8+
- `requests` library
- `beautifulsoup4` library
- `python-dotenv` library
- WooCommerce store with REST API enabled
- WordPress media library access (Application Password)

## 🆘 Troubleshooting

### Common Issues

1. **Missing env vars**: Ensure `.env` file exists and has all required values
2. **Rate limited**: The agent has built-in retries and delays; wait a bit and re-run
3. **No images found**: Some newer products may not have official images online yet; try again later
4. **Image upload fails**: Check WP_USER and WP_APP_PASSWORD are correct and have media upload permissions
5. **Product update fails**: Verify WC_KEY and WC_SECRET have "Read/Write" permissions

### Need Help?

- Check `log.csv` for detailed error information
- Review `./review/report.html` for which products had issues
- Run with `--test` flag first to process only 3 products