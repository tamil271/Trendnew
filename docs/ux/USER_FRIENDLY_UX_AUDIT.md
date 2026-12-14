# TrendNew — User-Friendly Product UX Audit & Improvement Report

## 1. Existing UX Audit Findings

| Area | Finding | Severity | Recommended Fix |
|---|---|---|---|
| **Sidebar Navigation (`App.tsx`)** | Labels like `Asset Intelligence`, `Screeners`, `Settings & Monitoring`, and `Guided Research` feel technical or abstract for first-time investors. | High | Organize sidebar around user goals (**Discover**, **Research & Insights**, **Plan & Simulate**, **Portfolio & Alerts**, **Learn & System**) with clear investor-friendly labels. |
| **Dashboard (`DashboardView.tsx`)** | Shows technical labels (`Active Symbol`, `TZ: ...`, `Customize Widgets`) without quick goal-oriented actions (`Explore Markets`, `Calculate SIP`, `Compare Investments`) or plain-language context. | High | Add a clean Goal-Oriented Quick Actions bar and simplify technical status labels while keeping full widget customization. |
| **Markets Explorer (`MarketsView.tsx`)** | Exposes internal phrases like `Dynamic Asset Master`, `Sync Live Assets`, `Freshness & Source`, `Open Intelligence`. | Medium | Rename to investor-friendly copy: `Global Investment Catalogue`, `Refresh Prices`, `Last Updated`, `View Details`. |
| **Smart SIP Planner (`SipPlannerView.tsx`)** | Uses technical finance/engineering terms like `Annuity Due`, `Ordinary Annuity`, `Weighted Expense Ratio`, `Composite Score`, `Tx Cost (%)`. | Medium | Replace with plain-English labels (`Start of Month`, `End of Month`, `Estimated Annual Fund Fee`, `Overall Risk Score`, `Trading Fee (%)`) and clear summary callouts. |
| **Beginner vs Pro Modes** | Technical metrics (Sharpe, Sortino, VaR, BOS/CHoCH) can overwhelm beginners if not progressively disclosed. | Medium | Keep `Beginner Mode` and `Pro Mode` toggle prominent, and label metrics in plain English by default while preserving full quantitative detail in Pro/Advanced sections. |

## 2. Before-and-After Terminology Mapping

| Technical / Developer Label | User-Friendly Label |
|---|---|
| `Asset Intelligence` | `Investment Insights` |
| `Screeners` | `Investment Finder` |
| `Settings & Monitoring` | `Settings & Data Status` |
| `Dynamic Asset Master` | `Verified Global Catalogue` |
| `Sync Live Assets` | `Refresh Live Prices` |
| `Freshness & Source` | `Last Updated & Source` |
| `Open Intelligence` | `View Insights` |
| `Annuity Due / Ordinary Annuity` | `Start of Month / End of Month` |
| `Volatility` (Beginner) | `Price Fluctuation (Volatility)` |
| `Maximum Drawdown` (Beginner) | `Largest Historical Fall` |
