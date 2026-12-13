# Component Design System

- **Typography:** `Inter` (UI prose) + `JetBrains Mono` (tickers, prices, timestamps, metrics).
- **Color Semantics:**
  - Positive / Bullish / `FRESH`: `emerald-400` / `emerald-500/20`
  - Negative / Bearish / Error: `rose-400` / `rose-500/20`
  - Primary Action / `DELAYED`: `sky-400` / `sky-600`
  - Warning / `CACHED` / `STALE`: `amber-300` / `amber-500/20`
  - Neutral / `UNAVAILABLE`: `slate-400` / `slate-800`
- **Surfaces:** `slate-950` canvas, `slate-900/70` cards with `border-slate-800` (`1px`), consistent `rounded-lg` containers, zero decorative gradients.
- **Accessibility:** `focus-visible:outline-sky-500`, `prefers-reduced-motion: reduce` support, `aria-label` on icon-only controls, `Escape` to close modals.
