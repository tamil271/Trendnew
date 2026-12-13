# Technical Findings — Reference Reconnaissance

## 1. Verified Public Technical Stack (TrueTrendView)
- **CDN / Edge:** Cloudflare (`Server: cloudflare`, HTTP/3 `alt-svc: h3=":443"`).
- **Frontend (Marketing):** React SPA (Create React App / Webpack chunked build `/static/js/main.*.js`, `/static/css/main.*.css`), Bootstrap 5 grid utilities.
- **Frontend (App Shell at `app.truetrendview.com`):** React SPA, Bootstrap 5.3.2, `Inter` & `Outfit` Google Fonts, TradingView `tv.js` + `charting_library.standalone.js`.
- **Third-Party Services:**
  - TradingView Widget (`ticker-tape` embed)
  - Razorpay (payment gateway, INR)
  - Tawk.to (live support chat)
- **Public API Hints:** `GET api/plans/list` (returns subscription plans).

## 2. Reasonable Technical Hypotheses
- **SPA Routing:** Client-side routing without SSR; SEO relies on static `<meta>` and `<script type="application/ld+json">` in `index.html`.
- **Auth Separation:** Marketing site (`truetrendview.com`) is decoupled from the authenticated application (`app.truetrendview.com`), likely sharing a backend API.

## 3. Unknowns & Inaccessible Internals
- Backend language/framework, database engine, caching layer, and AI model provider are **not publicly observable** and are not guessed.
- Internal API schemas beyond `api/plans/list` are behind authentication.

## 4. Architectural Implications for Our Platform
- We will build a clean **monorepo** with:
  - **Frontend:** React + TypeScript + Vite + Tailwind CSS + Radix UI + TradingView Lightweight Charts + TanStack Query + Zustand.
  - **Backend:** Python 3.12 + FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic.
  - **Database:** PostgreSQL (with SQLite fallback for local dev/automated tests when Postgres/Docker isn't running) + Redis (optional/pluggable cache).
  - **Deterministic Quant Engine:** Pure Python/NumPy/Pandas calculations so indicators and Smart Money structures are 100% reproducible and testable, with an abstracted LLM/Vision provider layer on top.
