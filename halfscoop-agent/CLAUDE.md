# HalfScoop WooCommerce agent - instructions for Claude Code

This repo is an automation agent for the HalfScoop WooCommerce store (HSF Nutrition is the primary
supplier, Yoast SEO, Notion for logs/approvals). Read README.md first.

## Hard rules (never change these without the owner explicitly asking)
- NEVER add delete capability for products or categories. `agent/woo.py` allows only GET/POST/PUT.
- New products and new categories are created ONLY after Notion "Approval status" = Approved.
- Never invent product data: prices, stock, ingredients, health claims, reviews, ratings, images.
  Every price written to the store must come from a page the code fetched itself (`agent/hsf.py`).
- Default mode is dry run. Writes to WooCommerce/WordPress happen only with `--apply`.
- Verify every WooCommerce write by re-reading it, and log it to Notion (`notion.changelog`).
- Secrets live in `.env` only. Never print, log or commit them.
- Pricing rules live in `agent/pricing.py` + `config.toml`: Rule A = HSF price + Rs 50;
  Rule B = official price + default Rs 50 (the Rs 50-100 selection rule is still UNCONFIGURED - keep
  flagging it).

## First-run checklist (do these in order, with the owner)
1. `pip install -r requirements.txt`, then `python -m unittest discover -s tests -v`.
2. `python -m agent check` - fix any FAIL (credentials, Yoast bridge plugin, Notion DB ids).
3. `python -m agent probe-hsf` - the HSF reader was written WITHOUT access to the live site. Inspect
   the output and adapt `Reader.search()`, `Reader.categories()` and `parse_page()` in `agent/hsf.py`
   until search, price, and availability parse correctly. Add a fixture + test for what you learn.
4. `python -m agent monitor --limit 5` (dry run) and review the Notion change log.
5. Only then `--apply` on a small test set, then the full catalogue.

## Conventions
- Pure decision logic (e.g. `catalogue.plan_price_stock`) is separated from I/O so it can be tested.
- Add a unit test for every rule you change. Keep tests offline (no network).
- Ambiguous matches must result in a flag, not a change.
