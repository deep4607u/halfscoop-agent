# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Quick Start

**Run the image agent:**
```bash
python image_agent.py
```

**Dry-run mode (recommended first step - searches web, writes reports, does NOT update website):**
```bash
python image_agent.py --test
```

**Publish approved products to WooCommerce:**
```bash
python image_agent.py --publish
```

**List products and their image status:**
```bash
python image_agent.py --list
```

**Undo last publish operation:**
```bash
python image_agent.py --undo
```

## Environment Setup

1. Copy `.env.example` to `.env` and fill in your credentials:
   ```bash
   cp .env.example .env
   ```

2. Required environment variables (from `.env.example`):
   - `SITE_URL` - Your WooCommerce store URL (e.g., https://halfscoop.com)
   - `WC_READ_KEY` - WooCommerce REST API read consumer key
   - `WC_READ_SECRET` - WooCommerce REST API read consumer secret
   - `WC_WRITE_KEY` - WooCommerce REST API write consumer key
   - `WC_WRITE_SECRET` - WooCommerce REST API write consumer secret
   - `WP_USER` - WordPress username (usually 'admin')
   - `WP_APP_PASSWORD` - WordPress application password (generate from WP → Users → Profile → Application Passwords)

3. Install dependencies:
   ```bash
   pip install requests beautifulsoup4 python-dotenv
   ```

## Architecture Overview

This is the **HalfScoop Image Agent** - an end-to-end system that finds products missing images in a WooCommerce store, searches the web for correct product photos, validates them against strict criteria, and optionally publishes them to the website.

### Key Components

1. **`image_agent.py`** - Main entry point and orchestration layer
   - CLI argument parsing (`--publish`, `--undo`, `--list`, `--audit`, `--limit`)
   - Product loading from `products.json`
   - Processing pipeline: load → backup → ladder search → upload → verify → reports
   - State management via `state.json`

2. **`agent/` directory** - Modular agent components
   - `__init__.py` - Package init
   - `config.py` - Configuration handling
   - `llm.py` - LLM/client integration
   - `ctx.py` - Context management
   - `runlock.py` - Execution lock mechanism
   - `woo.py` - WooCommerce API helpers
   - `http.py` - HTTP utility functions
   - `matcher.py` - Product matching logic
   - `seo.py` - SEO-related utilities
   - `reviews.py` - Review processing
   - `notion.py` - Notion integration
   - `wp.py` - WordPress utilities
   - `http.py`, `config.py`, `__init__.py` - Supporting modules

3. **`products.json`** - Source product data (keyed by product ID)

4. **`needing_images.json`** - Products that need image processing

5. **`review/` directory** - Output from image searches and validations
   - `report.html` - HTML summary of all products
   - `report.csv` - CSV log of all processed products
   - `approved.txt` - Product IDs to approve for publishing
   - `<pid>-<slug>/` - Per-product review directories containing:
     - `source.txt` - All candidate image source URLs
     - `report.html` - Product-specific validation report
     - `images.json` - Best images found (publish mode)

6. **`backup/` directory** - Automatic backups before publish operations
   - `backup.json` - Product backup for undo functionality

7. **`log.csv`** - Appended log of all actions

### Processing Flow

1. **Ladder Search** (`ladder_search` function in `image_agent.py`):
   - **Step 1**: Try supplier catalogue (hsfnutrition.in sitemap/API)
   - **Step 2-5**: Web search using DuckDuckGo and Bing across 5 tiers of queries (from most specific to most general)
   - **Step 6**: If all fail, no image is found

2. **Image Validation** (`validate_image_page` function):
   - Checks for placeholder images
   - Filters competitor domains (bodybuilding.com, amazon.com, walmart.com, target.com)
   - Validates against strict criteria for image quality and relevance

3. **Product Identity** (`build_identity` function):
   - Detects brand from known brands mapping
   - Extracts flavor (chocolate, vanilla, strawberry, etc.) from product name
   - Extracts size (1kg, 2lb, 5lb, etc.) from product name
   - Determines product type from category mapping

4. **Upload & Verify** (`ImageAgent` class methods):
   - Upload validated images to WordPress media library
   - Update product images in WooCommerce
   - Verify the correct image is attached

## Common Development Tasks

### Running Tests

```bash
# Run the test workflow
python -m pytest tests/test_workflow.py -v
```

### Linting

```bash
# Check code style
python -m flake8 image_agent.py agent/

# Or with black formatting check
python -m black --check image_agent.py agent/
```

### Building/Running

```bash
# Run the agent in dry-run mode (searches web, writes reports, no website changes)
python image_agent.py --test

# Run the agent to process products needing images
python image_agent.py

# List all products with their image status
python image_agent.py --list
```

## Directory Structure (Key Parts)

```
halfscoop-agent/
├── image_agent.py          # Main agent script (primary entry point)
├── .env.example            # Template environment file with required credentials
├── .gitignore              # Git ignore rules
├── products.json           # Product data (keyed by product ID)
├── needing_images.json     # Products needing image processing
├── state.json              # State after each product processed
├── backup.json             # Backup before publish operations
├── log.csv                 # Appended log of all actions
├── review/                 # Output reports and reviews
│   ├── report.html         # HTML report of all products
│   ├── report.csv          # CSV log of all products
│   ├── approved.txt        # Product IDs to approve
│   └── <pid>-<slug>/       # Per-product review directories
├── backup/                 # Product backups
│   └── backup.json         # Product backup for undo
├── agent/                  # Modular agent components
│   ├── __init__.py
│   ├── config.py
│   ├── llm.py
│   ├── ctx.py
│   ├── runlock.py
│   ├── woo.py
│   ├── http.py
│   ├── matcher.py
│   ├── seo.py
│   ├── reviews.py
│   ├── notion.py
│   └── wp.py
├── tests/                  # Test files
│   └── test_workflow.py
└── logs/                   # Log files from previous runs
```

## Important Notes

- **Dry run by default**: The agent never modifies your website without the explicit `--publish` flag
- **Backup before publish**: A `backup.json` is saved before any changes, enabling `--undo` rollback
- **Never commit `.env` files or credentials** - these contain sensitive API keys
- **Rate limiting**: The agent has built-in retries and delays between API calls
- **Strict validation**: Only images passing ALL criteria are accepted; a missing image is preferred over a wrong one
- **Product fields protected**: Title, description, price, stock, categories, and SEO fields are never modified during image publishing

## Automatic Git Synchronization

This project includes a reusable Git synchronization workflow (`.github/workflows/sync.yml`) that can be used across all Claude Code projects. Key features:

### Workflow Triggers
- **Manual**: Run via GitHub Actions UI → "Run workflow"
- **Automatic**: Can be configured to trigger on file changes (see workflow file)

### Workflow Steps (in order)
1. **Checkout** - Full repository history
2. **Secret Detection** - Scans for AWS keys, API keys, passwords in changed files
3. **File Review** - Lists all changed files and counts
4. **Git Status Check** - Detects staged/unstaged changes
5. **Smart Commit** - Commits only meaningful changes (excludes .env, .gitignore, temp files, logs)
6. **Push** - Pushes to configured remote (no force-push)
7. **Verification** - Confirms push success and logs status

### Safety Rules (always enforced)
- ✅ **Never force-push** - uses standard push only
- ✅ **Ask before creating new GitHub repositories** - workflow does not auto-create repos
- ✅ **Detect secrets before staging** - aborts if secrets like API keys, passwords detected
- ✅ **Never upload credentials** - .env files excluded via .gitignore by default
- ✅ **Protect sensitive data** - products.json, needing_images.json, state.json, backup.json excluded

### Customizing for Your Project

To adapt this workflow for your own Claude Code projects:

1. **Ensure `.gitignore` is comprehensive** - the halfscoop-agent `.gitignore` excludes:
   - Environment files (`*.env`, `!.env.example`)
   - Python cache (`__pycache__/`, `*.py[cod]`)
   - Media outputs (`*.mp4`, `*.png`, `*.jpg`, etc.)
   - Log files (`*.log`, `log.csv`)
   - Backup/state files (`backup.json`, `state.json`, `products.json`, `needing_images.json`)
   - Output directories (`out/`, `output/`, `review/`, `backup/`, `audio/`, `shorts/`, `memory/`, `original/`, `study/`, `scripts/`)
   - OS files (`.DS_Store`, `Thumbs.db`)
   - IDE files (`.vscode/`, `.idea/`)
   - Temporary files (`*.tmp`, `nul`, `null`)

2. **Add project-specific secrets** to the secret detection patterns in the workflow YAML

3. **Configure your GitHub remote** - ensure each project has:
   ```bash
   git remote add origin https://github.com/YOUR_USERNAME/your-repo.git
   git branch -M main
   ```

4. **Enable the workflow** - the workflow runs on `workflow_dispatch` by default. To auto-trigger:
   - Add a `post-task` hook in Claude Code settings that calls `gh workflow run sync`
   - Or manually run the workflow after completing meaningful tasks

### Post-Task Git Synchronization Commands

After completing tasks with Claude Code, you can synchronize with GitHub using:

```powershell
# Check status
git status

# Add and commit (if there are meaningful changes)
git add .
git commit -m "chore: sync changes after task completion"

# Push to remote
git push origin main
```

### Workflow Location
The synchronization workflow is located at `.github/workflows/sync.yml` and can be:
- Triggered manually: GitHub Actions → "Run workflow"
- Customized: Edit the YAML to add automatic triggers or modify steps
- Reused: Copy to other Claude Code projects with adjustments

## Cursor Rules (if applicable)

Check `.cursor/rules/` or `.cursorrules` for project-specific AI coding rules and include relevant portions here.

## Copilot Instructions (if applicable)

Check `.github/copilot-instructions.md` for project-specific Copilot guidelines and include relevant portions here.
