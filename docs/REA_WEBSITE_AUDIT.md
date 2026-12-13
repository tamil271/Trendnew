# TrueTrendView — Website Reconnaissance & Audit (REA)

**Target URL:** `https://truetrendview.com/` (canonical `https://www.app.truetrendview.com/`, app portal `https://app.truetrendview.com/`)  
**Audit Date:** 2026-12-01  
**Scope:** Publicly accessible pages, DOM metadata, client-side routing, and observable third-party integrations. No authentication was bypassed and no proprietary source code or assets were copied.

---

## 1. Verified Observations

### 1.1 Domain & Hosting
- `https://truetrendview.com/` serves a React Single Page Application (SPA) behind Cloudflare (`Server: cloudflare`, `CF-RAY`, `h3=":443"`).
- `https://app.truetrendview.com/` serves the separate authenticated application shell (dark theme `#060b13`).
- `robots.txt` is Cloudflare-managed with `Content-Signal: search=yes,ai-train=no,use=reference`.

### 1.2 Navigation & Public Routes
Public navigation items observed in the marketing SPA:
1. **Home** (`/`)
2. **Features** (`/features`)
3. **How It Works** (`/how`)
4. **Pricing** (`/pricing`)
5. **Support** (`/support`)
6. **Contact** (`/contact`)
7. **Login / Sign Up** (`/login`, `/register`, `/signup`) — links out to `https://app.truetrendview.com/login` and `https://app.truetrendview.com/signup`.

### 1.3 Positioning & Branding
- **Product Name:** TrueTrendView / ZEM AI by TrueTrendView.
- **Positioning:** Educational AI-assisted chart analysis software for structured review of market structure, momentum, liquidity, and risk. Explicitly includes disclaimers that it does not provide investment advice or trade recommendations.
- **Visual Theme:** Dark navy (`#0a111b` on marketing, `#060b13` on app), `Inter` and `Outfit` typography.

### 1.4 Publicly Observable Widgets & Integrations
- **Market Ticker:** Uses TradingView's embedded `ticker-tape` widget (`https://www.tradingview-widget.com/embed-widget/ticker-tape/`) displaying:
  - US Equities: `NASDAQ:MSFT`, `NASDAQ:NVDA`, `NASDAQ:AMZN`, `NASDAQ:GOOGL`, `NASDAQ:META`, `NASDAQ:AVGO`, `NASDAQ:COST`, `NASDAQ:NFLX`, `NASDAQ:AMD`, `NASDAQ:QCOM`
  - Indian Equities: `BSE:RELIANCE`, `BSE:HDFCBANK`, `BSE:TATAMOTORS`, `BSE:BHARTIARTL`, `BSE:ICICIBANK`, `BSE:DLF`, `BSE:INFY`, `BSE:JINDALSTEL`
- **Charting (App Shell):** `app.truetrendview.com` loads `https://s3.tradingview.com/tv.js` and `/charting_library/charting_library.standalone.js`.
- **Payments:** Pricing plans are fetched dynamically from `api/plans/list`, displayed in Indian Rupees (`₹`), with **Razorpay** checkout badges.
- **Support:** Embeds **Tawk.to** live chat widget (`embed.tawk.to`) alongside a contact form (`/contact`).

### 1.5 Mobile vs Desktop Responsiveness
- Uses Bootstrap 5 grid classes (`row`, `col-lg-4`, `col-md-6`) and a responsive breakpoint listener (`window.innerWidth <= 767`) for mobile layout adjustments.

---

## 2. Reasonable Technical Hypotheses
- **Target Market:** Heavy emphasis on Indian equities (BSE tickers, `₹` INR pricing, Razorpay) alongside US tech stocks and forex/crypto (`XAUUSD`, etc., mentioned in app meta keywords).
- **Backend Stack:** Likely a REST API backend (referenced via `api/plans/list` and a legacy/local dev string `http://localhost/true_crm`) handling user accounts, subscriptions, and AI chart analysis requests.
- **AI Workflow:** Combines either vision-based chart screenshot analysis or OHLCV symbol+timeframe queries with an LLM to produce structured educational commentary.

---

## 3. Unknown or Inaccessible Functionality
The following areas sit behind `https://app.truetrendview.com/` authentication and were **not accessed**:
- Internal dashboard layout, user account settings, and subscription management.
- Live AI analysis request/response payloads and latency.
- Exact prompt engineering, LLM provider, or deterministic indicator formulas used inside ZEM AI.
- Database schema, user history persistence, and whether watchlists, portfolios, or backtesting exist inside the authenticated app.
