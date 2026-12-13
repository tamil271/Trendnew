# Asset Sync & Discovery Test Results

**Test Run Timestamp (UTC):** `2026-12-01T19:30:00Z`

## 1. Automated Tests (`pytest`)
- Command: `cd backend; .\.venv\Scripts\python.exe -m pytest tests -v`
- Result: **9 passed, 0 failed in 6.01s**
- Includes `tests/test_asset_sync.py::test_dynamic_asset_master_upsert_search_pagination` verifying dynamic insertion, ISIN search, duplicate protection (non-destructive upsert), country filtering, pagination, and sync logs.

## 2. Live Provider Sync Verification (`POST /api/v1/markets/assets/sync?category=all`)
- **CoinGecko:** `status=success`, `16 created`, `4 updated`.
- **US Treasury Fiscal Data:** `status=success`, `12 created`, `0 updated`.
- **Yahoo Finance:** `status=success`, `5 created`, `2 updated` (`XLK`, `SPYM`, `XLE`, `XLV`, `XBI` added dynamically).

## 3. Frontend Build
- Command: `cd frontend; npm run build`
- Result: `tsc -b && vite build` succeeded in `4.69s` (`dist/assets/index-B9O02ldw.js 519.11 kB`).
