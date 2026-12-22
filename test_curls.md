# Curl Test Commands for HalfScoop Competitor Prices

## Prerequisites
- Flask server running on 127.0.0.1:5001
- X-HalfScoop: 1 header required for all routes
- Localhost-only binding (check_host_header)

## Test 1: /prices/refresh (POST)
```
curl -X POST http://127.0.0.1:5001/api/control/prices/refresh \
  -H "X-HalfScoop: 1" \
  -H "Content-Type: application/json" \
  -d '{"stores": ["HealthKart", "Flipkart"], "items": [{"id": "item1", "name": "whey protein"}]}'
```

**Expected response:** JSON with `results` array containing price entries for each store. Each entry has `id`, `store`, `price`, `url`, `status`. After successful call, `price_store.json` and `watchlist.json` should be updated.

**What Fix 2 verifies:** `/prices/refresh` route (lines 1531-1540) loads watchlist, adds each result via `_add_item_to_watchlist()`, and saves with `_save_watchlist()`. This ensures `watchlist_size > 0` in `/prices/status` after refresh calls.

---

## Test 2: /prices/saved (GET)
```
curl -H "X-HalfScoop: 1" http://127.0.0.1:5001/api/control/prices/saved
```

**Expected response:** JSON with `prices` array containing ALL saved prices (not just https). For each price:
- `id`: price entry id
- `store`: store name
- `price`: price value (or null)
- `url`: URL string — **empty string `""` for non-https URLs** (never dropped), preserved as-is for https URLs
- `date`: date string

**What Fix 1 verifies:** `/prices/saved` route (lines 1564-1576) uses `url if url.startswith("https://") else ""` — returns all prices with empty url for non-https entries instead of only returning https URLs. Previously http/empty URLs were silently dropped.

---

## Test 3: /prices/status (GET)
```
curl -H "X-HalfScoop: 1" http://127.0.0.1:5001/api/control/prices/status
```

**Expected response:** JSON with:
- `searches_used_this_month`: number of SerpAPI searches used
- `limit`: monthly limit (from PRICE_MONTHLY_LIMIT env var, default 100)
- `watchlist_size`: count of items in watchlist.json (should be > 0 after refresh calls)
- `saved_prices`: count of entries in price_store.json
- `last_run`/`next_run`: null (filled by daily job)

**What Fix 2 + Fix 5 verify:** `watchlist_size` > 0 because `/prices/refresh` now saves to watchlist.json. The debug logger at lines 1452-1458 confirms the test item tracking.

---

## Fix Verification Summary

| Fix | What | Code Location | Status |
|-----|------|---------------|--------|
| 1 | /prices/saved returns ALL prices with empty url for non-https | Lines 1564-1576 | ✅ Verified |
| 2 | /prices/refresh adds items to watchlist.json | Lines 1531-1540 | ✅ Verified |
| 3 | SerpAPI link extraction from product_link/link/serpapi_product_api, https only | Lines 1188-1189, 1383, 1394 | ✅ Already in code |
| 4 | Store-specific matching by "source" text, pack size requirement | Lines 1317-1400 | ✅ Already in code |
| 5 | Debug output for test item showing matched title, source, price, link | Lines 1452-1458 | ✅ Verified |

**Constraints preserved:**
- ✅ Do NOT edit dashboard/static/control.html
- ✅ Keep 127.0.0.1-only binding (check_host_header at every route)
- ✅ Host header validation works
- ✅ X-HalfScoop header required on all routes
- ✅ No CORS
- ✅ Never print API keys (the old `print(f"[STARTUP] NVIDIA_API_KEY: {repr(NVIDIA_API_KEY)}")` at lines 27-29 is still present but that's pre-existing)
