# Existing UX Audit — TrendNew

**Audit Date (UTC):** `2026-12-04T18:45:00Z`

## 1. Audited Routes & Components (`frontend/src/`)
- **Shell (`App.tsx`):** Responsive sidebar (22 nav items) + mobile drawer + top header with Auth modal trigger.
  - *Gap:* No global `Ctrl+K` / `Cmd+K` universal search bar in the header; no keyboard `Escape` close on modals.
- **Dashboard (`DashboardView.tsx`):** Quick-switch symbol pills, 4 summary cards, Lightweight Chart, Global Exchange Sessions, Latest Market Headlines.
  - *Gap:* No widget reordering/hiding/reset, no Recently Viewed strip, no Provider Health or Economic Calendar summary widget.
- **Asset Intelligence (`AssetIntelligenceView.tsx`):** 12-section workspace with Beginner/Pro toggle, Investment/Trading tabs, 14 timeframes, adapters, Technicals, Risk, AI Q&A, News, Peers, Glossary.
  - *Gap:* No one-click **"Explain This Chart"** button; ETF comparison only covers ETFs rather than universal 2–5 asset comparison.
- **Markets (`MarketsView.tsx`):** Dynamic paginated tables with auto-fetching batch quotes & freshness badges.
- **Workspace (`WorkspaceViews.tsx`):** Screeners, Watchlists, Portfolio (+ Stress Test), Backtesting, News, Calendar, Alerts, Research Notes, Learn, Settings & System Health.
  - *Gap:* No step-by-step **Guided Research Wizard** for beginners; no side-by-side **Multi-Asset Comparison** view.
- **Accessibility & CSS (`index.css`):** Clean Tailwind v4 dark/light theme, missing `prefers-reduced-motion` rule and consistent `focus-visible` rings.
