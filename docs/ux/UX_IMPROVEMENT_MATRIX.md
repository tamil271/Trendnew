# UX Improvement Matrix

| Module | Current State | UX Gap | Improvement | Priority |
| :--- | :--- | :--- | :--- | :--- |
| **Universal Search** | Per-page search in `MarketsView` | No global search shortcut or ISIN/FIGI/CUSIP header lookup | Add `Ctrl+K` / `Cmd+K` Universal Search Modal with recent searches & disambiguation | **P0** |
| **Dashboard** | Fixed 4-section layout | Cannot reorder/hide widgets; missing Recently Viewed & Provider Health | Add customizable widget order/visibility + Recently Viewed + Health + Calendar | **P0** |
| **Explain This Chart** | Manual question typing in AI Q&A | Beginners don't know what to ask about a chart | Add one-click **Explain This Chart** button in Asset Intelligence | **P1** |
| **Asset Comparison** | ETF-only comparison | Cannot compare Stocks, Bonds, Crypto, Forex side by side | Add `GET /api/v1/assets/compare` + `CompareAssetsView` (2–5 assets) | **P1** |
| **Guided Research Wizard** | Separate unguided tabs | Beginners need a structured step-by-step workflow | Add 6-step `ResearchWizardView` saving directly to Research Notes | **P1** |
| **Accessibility & Polish** | Basic semantic HTML | Missing reduced-motion & `aria-label`s on icon buttons | Add `prefers-reduced-motion`, `Escape` handlers, and `aria-label`s | **P2** |
