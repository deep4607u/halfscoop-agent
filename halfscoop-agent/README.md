# HalfScoop WooCommerce Agent

Implements the *Claude WooCommerce Automation Agent Blueprint*: daily product research, supplier (HSF)
price/stock sync, Yoast SEO, category + product approvals, and a full audit trail in Notion.

**Safe by default:** every command is a *dry run* until you add `--apply`. The agent has no delete
capability, and new products/categories are created only after you set *Approval status = Approved* in Notion.

## How it works

| Workflow | Command | What it does |
|---|---|---|
| Store check | `check` | Tests WooCommerce, Yoast bridge, Notion DBs and the Claude API |
| Research | `research` | Claude + web search finds ~20 candidates; HSF/official pages are then read by code to *verify* prices; recommendations land in Notion as **Pending** |
| Monitor | `monitor` | Backs up the catalogue, syncs price (HSF + Rs 50) and stock status, flags mismatches, tracks discontinued products |
| SEO | `seo` | Fills *missing* Yoast title / meta description / focus keyphrase and image alt text (products + categories) |
| Categories | `categories` | Proposes new categories to Notion; creates only the ones you approved |
| Publish | `publish-approved` | Re-verifies price/stock, then publishes products you approved (uploads images with SEO filenames) |
| Reviews | `reviews` | Summarises real WooCommerce reviews into Notion |
| Everything | `daily` | Approvals -> monitor -> SEO -> research -> category proposals -> one combined report |

## Setup

1. **Python 3.11+**: `pip install -r requirements.txt`, then `cp .env.example .env`.
2. **WooCommerce keys:** WooCommerce > Settings > Advanced > REST API > Add key (Read/Write) -> `WOO_KEY`, `WOO_SECRET`. Site must be https.
3. **WordPress application password:** create a dedicated user (Shop manager role) and an Application Password -> `WP_USER`, `WP_APP_PASSWORD`.
4. **Yoast bridge:** copy `wordpress/halfscoop-yoast-rest.php` to `wp-content/mu-plugins/` (Yoast's fields are not writable through the standard REST API).
5. **Notion:** create an integration, create an empty page, share it with the integration, then:
   `python -m agent setup-notion --parent-page-id <page id>` and paste the printed `NOTION_DB_*` lines into `.env`.
6. **Claude API key** -> `ANTHROPIC_API_KEY` (model defaults to `claude-sonnet-5-5`; override with `CLAUDE_MODEL`).
7. Edit `config.toml`: set your real `shipping_cost_inr` and `payment_fee_percent` so loss detection is meaningful.

## Run it in Claude Code

```bash
cd halfscoop-agent && claude
```
Then type `/first-run`. Claude Code runs the checklist in `CLAUDE.md` with you: tests, `check`, `probe-hsf`,
and a small dry run. Other commands: `/dry-run` and `/approve-publish`.

**Do the `probe-hsf` step before anything else.** The HSF reader was written without access to the live
site; it tries schema.org JSON-LD, OpenGraph tags and several common search layouts. Claude Code should
adapt `agent/hsf.py` to what the site actually serves (and add a test).

## Safe rollout

1. `python -m agent check`
2. `python -m agent monitor --limit 5` and inspect the Notion *Product Change Log* (all entries say "Dry run").
3. `python -m agent monitor --limit 5 --apply` on a few products; verify them in WooCommerce.
4. `python -m agent research --count 4`, approve one product in Notion, then `python -m agent publish-approved` (dry run) and `--apply`.
5. Full catalogue, then schedule `daily --apply`.

## Scheduling (10:00 AM IST)

- **GitHub Actions:** `.github/workflows/daily.yml` (04:30 UTC). Add the secrets listed there. It dry-runs
  until you set the repository variable `APPLY` to `true`.
- **Cron on a server:** `CRON_TZ=Asia/Kolkata` then `0 10 * * * cd /path/halfscoop-agent && python -m agent daily --apply >> logs/cron.log 2>&1`.

A lock file prevents overlapping runs. Per-product state (supplier URL, missing-days counter) is stored in
WooCommerce product meta (`_hsf_url`, `_hsf_missing_count`), so no server-side state is needed.

## Approvals (Notion)

- **Product Research** DB: each recommendation is *Pending*. Set *Approval status* to **Approved** (or Rejected).
  Approving confirms the listed sources and images are OK to use. The next run (or `publish-approved`) publishes it.
  If its category doesn't exist yet the product is *Blocked* until you approve the category.
- **Category Proposals** DB: set *Approval status* to Approved to create the category.
- Blocked products retry automatically; Failed ones need *Publish status* reset to "Not published".

## Rules implemented

- Pricing: Rule A = HSF price + Rs 50. Rule B = official price + **default** Rs 50, flagged every time until you define the Rs 50-100 selection rule.
- Only prices fetched by code from the exact page/variant are used; model-reported prices are never written.
- Ambiguous product/variant/pack-size matches are flagged, not changed. Sale prices and quantity-managed stock are left alone.
- Out of stock: product stays published; 404 on the supplier page for 3 days -> Notion "Possible discontinued product" (nothing else changes).
- Every WooCommerce write is re-read to verify and logged; failed Notion writes go to `logs/pending_notion.jsonl` and are replayed next run.
- A catalogue backup is written to `backups/` before each monitor run.

## Known limitations (v1)

- **Untested against your live store, HSF and Notion.** The logic is covered by offline tests (`python -m unittest discover -s tests -v`) but integrations need the first-run checklist.
- Product **tags** and **internal linking** (listed in the blueprint) are not implemented yet.
- Existing products whose supplier can't be matched with high confidence are flagged, not synced. Official-site price monitoring for non-HSF products is not implemented; only new-product research uses it.
- Image reuse rights cannot be verified automatically; approval in Notion is the human check. Check HSF's terms/robots.txt before scraping at scale.
- Yoast SEO titles are written without the site name; adjust prompts in `agent/seo.py` if you want a suffix.
- Cost: research makes web-search calls (~4/day) plus short Claude calls per product; `max_products_per_run` and `[seo]` caps in `config.toml` bound the rest.
