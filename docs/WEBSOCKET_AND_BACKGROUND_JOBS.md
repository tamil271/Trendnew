# WebSocket & Background Jobs Audit

## 1. WebSocket Findings
- **Backend:** `WS /api/v1/markets/ws/quotes/{symbol}` (`backend/app/api/markets.py`) pushes quote + UTC `heartbeat_utc` every 15s.
- **Frontend:** **Not connected.** Zero `new WebSocket(...)` calls exist in `frontend/src/`. All live updates currently rely on TanStack Query REST polling (`refetchInterval: 60_000` / `120_000` / `30_000`).

## 2. Background Jobs Findings
- **Discovery Scheduler:** `discovery_background_loop()` in `backend/app/services/discovery_scheduler.py` is started in `main.py` lifespan (`ENABLE_DISCOVERY_SCHEDULER=True`, `DISCOVERY_INCREMENTAL_MINUTES=60`).
- **Execution Evidence:** `asset_sync_logs` confirms `21` successful sync runs (`CoinGecko`: 4, `US Treasury Fiscal Data`: 4, `Yahoo Finance`: 13).
- **Alert Evaluation:** `POST /api/v1/alerts/evaluate` is on-demand only; there is no background alert-polling worker yet.
