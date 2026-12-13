# UX Implementation Roadmap

- **Phase 0 (Completed):** Existing UX Audit & Design System (`docs/ux/*`).
- **Phase 1 (P0):** Universal Search Modal (`Ctrl+K`), `recentSymbols` tracking, and customizable `DashboardView` (reorder/hide/restore widgets, Recently Viewed, Provider Health, Calendar preview).
- **Phase 2 (P1):** Universal Multi-Asset Comparison (`GET /api/v1/assets/compare` + `CompareAssetsView`), **Explain This Chart** in `AssetIntelligenceView`, and **Guided Research Wizard** (`ResearchWizardView`).
- **Phase 3 (P2):** Accessibility (`prefers-reduced-motion`, `aria-label`s, `Escape` modal close) + `tsc -b && vite build` + `pytest` verification.
