# WebSocket & Automatic Update Audit

## Findings
1. **Before Fix:** The application had no WebSocket endpoint and TanStack Query had no `refetchInterval`, meaning prices only refreshed on manual navigation or symbol change.
2. **Fixes Implemented:**
   - Added `WS /api/v1/markets/ws/quotes/{symbol}` in `backend/app/api/markets.py` pushing `quote` frames with UTC `heartbeat_utc` every 15s and clean `WebSocketDisconnect` handling.
   - Enabled `refetchInterval: 60_000` (quotes/intelligence), `refetchInterval: 120_000` (candles), `refetchInterval: 30_000` (API health), and `refetchOnWindowFocus: true` in `DashboardView.tsx`, `AssetIntelligenceView.tsx`, and `WorkspaceViews.tsx`.
3. **Behavior During Closed Markets:** Unchanged prices during closed exchange hours are distinguished from feed failures via `exchanges` session status (`CLOSED` / `WEEKEND` / `HOLIDAY`) and `heartbeat_utc`.
