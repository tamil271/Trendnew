# TrendNew — Complete Existing Product Audit & Enhancement Matrix

## 1. Executive Summary
TrendNew is an active, free, local-first Global AI Market Intelligence & Investment Planning platform built on FastAPI + SQLAlchemy 2.0 + React 19 + TypeScript + Tailwind CSS v4 + Lightweight Charts v4.2.

All core features are **100% free** (`plan_code="free"`, no paid tiers, no billing gates, no locked features).

## 2. Feature Classification Matrix

| Feature | Status | Frontend Location | Backend Location | Data Source & Notes | Action |
|---|---|---|---|---|---|
| **Global Market Sessions & Overview** | WORKING | `DashboardView.tsx`, `MarketsView.tsx` | `markets.py`, `calendar_service.py` | Exchange calendars + timezones; separates session status from price trend. | Preserve & add Market Pulse/Breadth/Movers. |
| **Market Pulse, Breadth, Movers & Condition Engine** | PARTIALLY IMPLEMENTED | `MarketsView.tsx` (overview) | `markets.py` (`/overview` only had exchanges) | Existing `MarketData` + `Instrument` rows have cached/live quotes not yet aggregated into Breadth/Movers/Condition. | **Implement `/api/v1/markets/pulse`** + UI cards in `MarketsView.tsx`. |
| **Dynamic Asset Master & Discovery** | WORKING | `MarketsView.tsx`, `UniversalSearchModal.tsx` | `asset_sync_service.py`, `discovery_scheduler.py`, `markets.py` | Yahoo Finance, CoinGecko, Frankfurter/ECB, US Treasury Fiscal Data. | Preserve & keep investor-friendly labels. |
| **Universal Asset Intelligence & Charts** | WORKING | `AssetIntelligenceView.tsx`, `CandlestickChart.tsx` | `asset_intelligence.py`, `indicators.py`, `structure.py`, `smart_money.py` | Lightweight Charts v4.2 + Python deterministic indicators & SMC. | Preserve. |
| **Multi-Asset Comparison** | WORKING | `CompareAssetsView.tsx` | `asset_intelligence.py` (`/etf/compare`, `/assets/...`) | Compares normalized performance, risk, and provenance. | Preserve. |
| **Buy / Hold / Sell Decision Engine** | WORKING | `AssetIntelligenceView.tsx` | `decision_engine.py`, `decisions.py` | Separate Investment Mode & Trading Mode with invalidation criteria. | Preserve. |
| **Smart SIP, Step-Up, Goal, Risk & Portfolio** | WORKING (1 test fixture bug) | `SipPlannerView.tsx` | `sip_planning.py`, `sip_calculator.py`, `risk_allocation.py` | `test_risk_assessment_emergency_guardrail` needed `TestClient` lifespan context. | **Fix test fixture + add zero-return test**. |
| **Portfolio, Watchlists, Backtesting, Alerts** | WORKING | `WorkspaceViews.tsx` | `workspace.py` | Strict JWT user isolation (`get_current_user`). | Preserve. |
| **Local Free AI FAQ Assistant** | WORKING | `FaqAssistantWidget.tsx` | `faq.py`, `faq_assistant.py` | Zero-cost local TF-IDF + optional local Ollama (`127.0.0.1:11434`). | Preserve. |
| **Regional Bonds (e.g. India 10Y G-Sec) & Corporate Fundamentals** | BLOCKED BY DATA | `MarketsView.tsx`, `AssetIntelligenceView.tsx` | `market_data.py` | Free public feeds do not supply India G-Sec real-time yields or licensed fundamental statements. | Honest `Unavailable` state preserved. |
