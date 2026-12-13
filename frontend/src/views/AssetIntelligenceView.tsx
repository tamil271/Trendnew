import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { freshnessBadgeClass, getRefreshIntervalMs } from "../lib/refreshConfig";
import { useQuoteSocket } from "../hooks/useQuoteSocket";
import { useAppStore } from "../store/useAppStore";
import { CandlestickChart } from "../components/CandlestickChart";

const TIMEFRAMES = ["1m", "5m", "15m", "30m", "1h", "4h", "1d", "1wk", "1mo", "3mo", "6mo", "1y", "5y", "max"];

export function AssetIntelligenceView() {
  const { selectedSymbol, setSelectedSymbol, timeframe, setTimeframe, timezone, theme, experienceMode, setExperienceMode } =
    useAppStore();

  const [decisionTab, setDecisionTab] = useState<"investment" | "trading">("investment");
  const [chartType, setChartType] = useState<"candlestick" | "line" | "area">("candlestick");
  const [showSma20, setShowSma20] = useState(true);
  const [showBollinger, setShowBollinger] = useState(false);

  // Position sizing state
  const [capital, setCapital] = useState("10000");
  const [riskPct, setRiskPct] = useState("1");
  const [entryP, setEntryP] = useState("");
  const [stopP, setStopP] = useState("");
  const [posOut, setPosOut] = useState<any>(null);

  // ETF comparison state
  const [etfPeers, setEtfPeers] = useState("SPY,QQQ,NIFTYBEES.NS");
  const [etfCompare, setEtfCompare] = useState<any>(null);

  // Bond simulator state
  const [bondPrice, setBondPrice] = useState("960");
  const [bondCoupon, setBondCoupon] = useState("4.25");
  const [bondYears, setBondYears] = useState("10");
  const [bondSim, setBondSim] = useState<any>(null);

  // AI Research Q&A state
  const [aiQuestion, setAiQuestion] = useState("");
  const [aiAnswer, setAiAnswer] = useState<any>(null);
  const [aiAsking, setAiAsking] = useState(false);
  const [chartExplain, setChartExplain] = useState<any>(null);
  const [explainingChart, setExplainingChart] = useState(false);

  const intelQ = useQuery({
    queryKey: ["asset-intelligence", selectedSymbol, timeframe, timezone],
    queryFn: () =>
      apiFetch(`/assets/${encodeURIComponent(selectedSymbol)}/intelligence?timeframe=${timeframe}&timezone=${encodeURIComponent(timezone)}`),
    refetchInterval: () => getRefreshIntervalMs("equities"),
    refetchOnWindowFocus: true,
  });

  const { liveQuote, wsStatus } = useQuoteSocket(selectedSymbol);

  if (intelQ.isLoading) {
    return <div className="p-8 text-center text-sm text-slate-400">Loading Universal Asset Intelligence for {selectedSymbol}...</div>;
  }
  if (intelQ.error || !intelQ.data) {
    return <div className="p-6 text-sm text-rose-400">Failed to load asset intelligence: {(intelQ.error as Error)?.message}</div>;
  }

  const d = intelQ.data;
  const h = d.header;
  const q = liveQuote?.available ? liveQuote : h.quote || {};
  const dec = d.decision_intelligence || {};
  const tech = d.technical_analysis || {};
  const ind = tech.indicators || {};
  const struct = tech.structure || {};
  const smc = tech.smart_money || {};
  const risk = d.risk_analysis || {};
  const adapter = d.adapter_section || {};

  async function calcPosition(e: React.FormEvent) {
    e.preventDefault();
    const ep = Number(entryP || q.price || ind.last_close || 100);
    const sp = Number(stopP || (ep * 0.97).toFixed(2));
    const res = await apiFetch("/analysis/position-size", {
      method: "POST",
      body: JSON.stringify({ account_size: Number(capital), risk_pct: Number(riskPct), entry_price: ep, stop_price: sp }),
    });
    setPosOut(res);
  }

  async function runEtfCompare() {
    const res = await apiFetch(`/assets/etf/compare?symbols=${encodeURIComponent(etfPeers)}`);
    setEtfCompare(res.compared || []);
  }

  async function runBondSim(e: React.FormEvent) {
    e.preventDefault();
    const res = await apiFetch("/assets/bond/simulate", {
      method: "POST",
      body: JSON.stringify({
        face_value: 1000,
        coupon_rate_pct: Number(bondCoupon),
        years_to_maturity: Number(bondYears),
        market_price: Number(bondPrice),
        coupon_frequency: 2,
      }),
    });
    setBondSim(res);
  }

  async function askAI(qText: string) {
    if (!qText.trim()) return;
    setAiAsking(true);
    try {
      const res = await apiFetch("/ai/research", {
        method: "POST",
        body: JSON.stringify({ symbol: selectedSymbol, question: qText.trim(), mode: experienceMode, timeframe }),
      });
      setAiAnswer(res);
    } finally {
      setAiAsking(false);
    }
  }

  async function explainThisChart() {
    setExplainingChart(true);
    try {
      const res = await apiFetch("/ai/research", {
        method: "POST",
        body: JSON.stringify({
          symbol: selectedSymbol,
          question: "Explain this chart: trend, momentum, support, resistance, market structure, volatility, and invalidation conditions.",
          mode: experienceMode,
          timeframe,
        }),
      });
      setChartExplain(res);
    } finally {
      setExplainingChart(false);
    }
  }

  function badgeColor(cls: string) {
    if (cls.includes("BUY")) return "bg-emerald-500/20 text-emerald-300 border-emerald-500/40";
    if (cls.includes("SELL")) return "bg-rose-500/20 text-rose-300 border-rose-500/40";
    if (cls.includes("HOLD")) return "bg-sky-500/20 text-sky-300 border-sky-500/40";
    return "bg-slate-800 text-slate-300 border-slate-700";
  }

  return (
    <div className="space-y-6">
      {/* SECTION 1: ASSET HEADER */}
      <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 lg:p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-bold">{h.name}</h1>
              <span className="rounded bg-sky-500/20 px-2 py-0.5 font-mono text-xs font-semibold text-sky-300">{h.symbol}</span>
              <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-300">{h.exchange}</span>
              <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-300 capitalize">{h.asset_class_name}</span>
              <span className={`rounded px-2 py-0.5 text-[11px] font-medium ${h.is_market_open ? "bg-emerald-500/15 text-emerald-400" : "bg-slate-800 text-slate-400"}`}>
                {h.trading_status} · {h.session_label}
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              {h.country} · Currency: {h.currency} · Sector: {h.sector} · Source: {q.data_source || d.chart.data_source}{" "}
              {q.freshness_status && (
                <span className={`ml-1 rounded px-1.5 py-0.5 font-mono text-[10px] ${freshnessBadgeClass(intelQ.isFetching ? "UPDATING" : q.freshness_status)}`}>
                  {intelQ.isFetching ? "UPDATING" : q.freshness_status}{q.data_age_seconds != null ? ` (${q.data_age_seconds}s)` : ""}
                </span>
              )}{" "}
              <span className="ml-1 font-mono text-[10px] text-sky-400">({wsStatus === "connected" ? "WS Live" : "REST Poll"})</span>{" "}
              · Updated: {q.fetched_at ? new Date(q.fetched_at).toLocaleString() : "N/A"}
            </p>
          </div>

          {/* Beginner / Professional Experience Mode Toggle */}
          <div className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-950 p-1 text-xs">
            <button
              onClick={() => setExperienceMode("beginner")}
              className={`rounded px-3 py-1 font-medium transition ${experienceMode === "beginner" ? "bg-sky-600 text-white" : "text-slate-400 hover:text-white"}`}
            >
              Beginner Mode
            </button>
            <button
              onClick={() => setExperienceMode("pro")}
              className={`rounded px-3 py-1 font-medium transition ${experienceMode === "pro" ? "bg-sky-600 text-white" : "text-slate-400 hover:text-white"}`}
            >
              Professional Mode
            </button>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6 text-xs">
          <div>
            <div className="text-slate-400">Current Price</div>
            <div className="font-mono text-lg font-bold">{q.available ? `${Number(q.price).toLocaleString()} ${h.currency}` : "Unavailable"}</div>
          </div>
          <div>
            <div className="text-slate-400">Change</div>
            <div className={`font-mono text-base font-semibold ${(q.change_pct || 0) >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
              {q.change_pct != null ? `${q.change_pct >= 0 ? "+" : ""}${q.change_pct}%` : "—"}
              {q.change_abs != null ? ` (${q.change_abs >= 0 ? "+" : ""}${q.change_abs})` : ""}
            </div>
          </div>
          <div>
            <div className="text-slate-400">Prev Close / Open</div>
            <div className="font-mono">{q.previous_close ?? "—"} / {q.open_price ?? "—"}</div>
          </div>
          <div>
            <div className="text-slate-400">Day High / Low</div>
            <div className="font-mono">{q.day_high ?? "—"} / {q.day_low ?? "—"}</div>
          </div>
          <div>
            <div className="text-slate-400">52W High / Low</div>
            <div className="font-mono">{h.fifty_two_week_high ?? "—"} / {h.fifty_two_week_low ?? "—"}</div>
          </div>
          <div>
            <div className="text-slate-400">Dist. from 52W Hi / Lo</div>
            <div className="font-mono">
              {h.pct_from_52w_high != null ? `${h.pct_from_52w_high}%` : "—"} / {h.pct_from_52w_low != null ? `+${h.pct_from_52w_low}%` : "—"}
            </div>
          </div>
        </div>
      </div>

      {/* SECTION 2: BUY / HOLD / SELL DECISION INTELLIGENCE */}
      <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 lg:p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold">Buy / Hold / Sell Decision Intelligence</h2>
            <p className="text-xs text-slate-400">{dec.disclaimer}</p>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <button
              onClick={() => setDecisionTab("investment")}
              className={`rounded px-3 py-1 font-medium ${decisionTab === "investment" ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"}`}
            >
              Investment Mode (Long-Term)
            </button>
            <button
              onClick={() => setDecisionTab("trading")}
              className={`rounded px-3 py-1 font-medium ${decisionTab === "trading" ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"}`}
            >
              Trading Mode (Short-Term)
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3 text-xs">
          <div className="rounded border border-slate-800 bg-slate-950/60 p-4 space-y-2">
            <div className="text-slate-400 uppercase font-mono text-[11px]">
              {decisionTab === "investment" ? "Long-Term Investment Assessment" : "Short-Term Trading Assessment"}
            </div>
            <div className={`inline-block rounded border px-3 py-1 font-mono text-sm font-bold ${badgeColor(decisionTab === "investment" ? dec.investment_mode?.classification || "" : dec.trading_mode?.classification || "")}`}>
              {decisionTab === "investment" ? dec.investment_mode?.classification : dec.trading_mode?.classification}
            </div>
            <ul className="space-y-1 text-slate-300 list-disc pl-4 pt-1">
              {(decisionTab === "investment" ? dec.investment_mode?.reasons : dec.trading_mode?.reasons)?.map((r: string, i: number) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          </div>

          <div className="rounded border border-emerald-900/50 bg-emerald-950/20 p-4 space-y-1.5">
            <div className="font-mono text-[11px] font-semibold uppercase text-emerald-400">Bullish Scenario</div>
            <p className="text-slate-200">{dec.bullish_scenario?.summary}</p>
            <div className="font-mono text-emerald-300">
              Scenario Target: {dec.bullish_scenario?.scenario_target ?? "—"} ({dec.bullish_scenario?.upside_pct != null ? `+${dec.bullish_scenario.upside_pct}%` : "—"})
            </div>
          </div>

          <div className="rounded border border-rose-900/50 bg-rose-950/20 p-4 space-y-1.5">
            <div className="font-mono text-[11px] font-semibold uppercase text-rose-400">Bearish Scenario</div>
            <p className="text-slate-200">{dec.bearish_scenario?.summary}</p>
            <div className="font-mono text-rose-300">
              Downside Level: {dec.bearish_scenario?.scenario_target ?? "—"} ({dec.bearish_scenario?.downside_pct != null ? `${dec.bearish_scenario.downside_pct}%` : "—"})
            </div>
          </div>
        </div>

        <div className="rounded border border-slate-800 bg-slate-950/50 p-3 text-xs text-slate-300 flex flex-wrap justify-between gap-2">
          <span>
            <strong>Neutral Range:</strong> {dec.neutral_scenario?.summary}
          </span>
          <span className="text-slate-400">
            <strong>Confidence:</strong> {dec.probability_and_confidence?.confidence_level} · {dec.probability_and_confidence?.note}
          </span>
        </div>

        {/* Separate Price Targets Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="py-2 pr-3">Target Type</th>
                <th className="py-2 pr-3">Level</th>
                <th className="py-2 pr-3">Upside / Downside</th>
                <th className="py-2 pr-3">Source & Methodology</th>
                <th className="py-2">Horizon</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {(dec.price_targets || []).map((t: any, idx: number) => (
                <tr key={idx}>
                  <td className="py-2 pr-3 font-medium">{t.type}</td>
                  <td className="py-2 pr-3 font-mono">{t.value ?? "Unavailable"}</td>
                  <td className="py-2 pr-3 font-mono">{t.upside_downside_pct != null ? `${t.upside_downside_pct}%` : "—"}</td>
                  <td className="py-2 pr-3 text-slate-400">{t.source} ({t.methodology})</td>
                  <td className="py-2 text-slate-400">{t.horizon}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* SECTION 3: INTERACTIVE PRICE CHART */}
      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-1">
            {TIMEFRAMES.map((tf) => (
              <button
                key={tf}
                onClick={() => setTimeframe(tf)}
                className={`rounded px-2 py-1 font-mono text-[11px] ${timeframe === tf ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"}`}
              >
                {tf}
              </button>
            ))}
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {(["candlestick", "line", "area"] as const).map((ct) => (
              <button
                key={ct}
                onClick={() => setChartType(ct)}
                className={`rounded px-2.5 py-1 capitalize ${chartType === ct ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"}`}
              >
                {ct}
              </button>
            ))}
            <label className="flex items-center gap-1 text-slate-300">
              <input type="checkbox" checked={showSma20} onChange={(e) => setShowSma20(e.target.checked)} /> SMA 20
            </label>
            <label className="flex items-center gap-1 text-slate-300">
              <input type="checkbox" checked={showBollinger} onChange={(e) => setShowBollinger(e.target.checked)} /> Bollinger
            </label>
            <button
              onClick={explainThisChart}
              disabled={explainingChart}
              className="rounded bg-sky-600/90 px-2.5 py-1 text-xs font-medium text-white hover:bg-sky-500 disabled:opacity-50"
            >
              {explainingChart ? "Explaining..." : "Explain This Chart"}
            </button>
          </div>
        </div>
        <CandlestickChart
          candles={d.chart.candles || []}
          theme={theme}
          height={360}
          chartType={chartType}
          showSma20={showSma20}
          showBollinger={showBollinger}
        />
        {chartExplain && (
          <div className="rounded border border-sky-800/50 bg-slate-950/70 p-3.5 text-xs space-y-1.5">
            <div className="font-semibold text-sky-300">Chart Explanation ({timeframe} · {experienceMode === "beginner" ? "Beginner" : "Professional"})</div>
            <div className="whitespace-pre-wrap text-slate-200 leading-relaxed">{chartExplain.answer}</div>
            <div className="text-[11px] text-slate-400">{(chartExplain.citations || []).join(" · ")}</div>
          </div>
        )}
      </div>

      {/* SECTION 4 & 5: ASSET-SPECIFIC ADAPTER (EQUITY / ETF / BOND / ETC.) */}
      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold">{adapter.title}</h2>
          <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-sky-300">{adapter.adapter}</span>
        </div>
        <p className="text-xs text-slate-300">{adapter.beginner_explanation}</p>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 text-xs">
          {Object.entries(adapter.metrics || {}).map(([k, v]) => (
            <div key={k} className="rounded border border-slate-800 bg-slate-950/60 p-3">
              <div className="text-slate-400">{k}</div>
              <div className="mt-1 font-mono font-semibold text-slate-100">{typeof v === "object" ? JSON.stringify(v) : String(v)}</div>
            </div>
          ))}
        </div>

        {/* ETF Side-by-Side Comparison */}
        {h.asset_class === "etfs" && (
          <div className="border-t border-slate-800 pt-4 space-y-3">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="font-semibold">ETF Side-by-Side Comparison:</span>
              <input value={etfPeers} onChange={(e) => setEtfPeers(e.target.value)} className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1 font-mono" />
              <button onClick={runEtfCompare} className="rounded bg-sky-600 px-3 py-1 text-white">Compare ETFs</button>
            </div>
            {etfCompare && (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-800 text-slate-400">
                    <tr>
                      <th className="py-2">Symbol</th>
                      <th className="py-2">Issuer / Benchmark</th>
                      <th className="py-2">Expense Ratio</th>
                      <th className="py-2">AUM ($B)</th>
                      <th className="py-2">Price</th>
                      <th className="py-2">Volatility</th>
                      <th className="py-2">Sharpe</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {etfCompare.map((e: any) => (
                      <tr key={e.symbol}>
                        <td className="py-2 font-mono text-sky-400">{e.symbol}</td>
                        <td className="py-2">{e.issuer} · {e.benchmark}</td>
                        <td className="py-2 font-mono">{e.expense_ratio_pct ?? "—"}%</td>
                        <td className="py-2 font-mono">{e.aum_bn ?? "—"}</td>
                        <td className="py-2 font-mono">{e.price ?? "—"}</td>
                        <td className="py-2 font-mono">{e.hist_volatility_pct ?? "—"}%</td>
                        <td className="py-2 font-mono">{e.sharpe_ratio ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* Bond Rate-Shock Simulator */}
        {h.asset_class === "bonds" && (
          <div className="border-t border-slate-800 pt-4 space-y-3 text-xs">
            <div className="font-semibold">Bond Yield, Duration & Interest-Rate Shock Simulator ($1,000 Face)</div>
            <form onSubmit={runBondSim} className="flex flex-wrap gap-2">
              <input value={bondPrice} onChange={(e) => setBondPrice(e.target.value)} type="number" step="0.1" placeholder="Price" className="w-24 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono" />
              <input value={bondCoupon} onChange={(e) => setBondCoupon(e.target.value)} type="number" step="0.05" placeholder="Coupon %" className="w-24 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono" />
              <input value={bondYears} onChange={(e) => setBondYears(e.target.value)} type="number" step="0.5" placeholder="Years" className="w-20 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono" />
              <button type="submit" className="rounded bg-sky-600 px-3 py-1 text-white">Simulate Bond</button>
            </form>
            {(bondSim || adapter.bond_analytics) && (
              <div className="grid grid-cols-1 gap-2 md:grid-cols-4">
                {(bondSim || adapter.bond_analytics).rate_shock_scenarios?.map((s: any) => (
                  <div key={s.rate_shift_bps} className="rounded border border-slate-800 bg-slate-950/60 p-2.5 font-mono">
                    <div className="text-slate-400">Rate Shift: {s.rate_shift_bps > 0 ? `+${s.rate_shift_bps}` : s.rate_shift_bps} bps</div>
                    <div className={s.est_price_change_pct >= 0 ? "text-emerald-400" : "text-rose-400"}>
                      {s.est_price_change_pct}% → ${s.estimated_price}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* SECTION 6 & 7: TECHNICAL & RISK ANALYSIS (Expanded in Pro Mode) */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3 text-xs">
          <h2 className="text-base font-semibold">Technical & Smart Money Analysis</h2>
          <div className="grid grid-cols-2 gap-2 font-mono">
            <div>RSI(14): {ind.rsi_14 ?? "—"}</div>
            <div>MACD: {ind.macd ?? "—"} / Sig: {ind.macd_signal ?? "—"}</div>
            <div>ADX(14): {ind.adx_14 ?? "—"}</div>
            <div>ATR(14): {ind.atr_14 ?? "—"}</div>
            <div>SMA 20 / 50: {ind.sma_20 ?? "—"} / {ind.sma_50 ?? "—"}</div>
            <div>OBV Trend: {ind.obv_trend ?? "—"}</div>
            <div>Structure: {struct.trend}</div>
            <div>SMC Zone: {smc.dealing_range?.zone ?? "—"}</div>
          </div>
          {experienceMode === "pro" && ind.fibonacci && (
            <div className="border-t border-slate-800 pt-2">
              <div className="mb-1 font-semibold text-slate-300">Fibonacci Retracements & Ichimoku</div>
              <div className="grid grid-cols-2 gap-1 font-mono text-[11px] text-slate-400">
                {Object.entries(ind.fibonacci).map(([fk, fv]) => (
                  <div key={fk}>{fk}: {String(fv)}</div>
                ))}
                <div>Tenkan / Kijun: {ind.ichimoku_tenkan ?? "—"} / {ind.ichimoku_kijun ?? "—"}</div>
              </div>
            </div>
          )}
        </div>

        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3 text-xs">
          <h2 className="text-base font-semibold">Risk Intelligence & Position Sizing</h2>
          <div className="grid grid-cols-2 gap-2 font-mono">
            <div>Annualized Vol: {risk.hist_volatility_pct ?? "—"}%</div>
            <div>Max Drawdown: {risk.max_drawdown_pct ?? "—"}%</div>
            <div>Sharpe Ratio: {risk.sharpe_ratio ?? "—"}</div>
            <div>Sortino Ratio: {risk.sortino_ratio ?? "—"}</div>
            <div>95% Daily VaR: {risk.var_95_daily_pct ?? "—"}%</div>
            <div>95% CVaR (ES): {risk.cvar_95_daily_pct ?? "—"}%</div>
          </div>
          <form onSubmit={calcPosition} className="border-t border-slate-800 pt-3 flex flex-wrap gap-2">
            <input value={capital} onChange={(e) => setCapital(e.target.value)} type="number" placeholder="Capital" className="w-24 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono" />
            <input value={riskPct} onChange={(e) => setRiskPct(e.target.value)} type="number" step="0.1" placeholder="Risk %" className="w-16 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono" />
            <input value={entryP} onChange={(e) => setEntryP(e.target.value)} type="number" step="0.01" placeholder={`Entry (${q.price ?? ""})`} className="w-28 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono" />
            <input value={stopP} onChange={(e) => setStopP(e.target.value)} type="number" step="0.01" placeholder="Stop Loss" className="w-24 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono" />
            <button type="submit" className="rounded bg-sky-600 px-3 py-1 text-white">Size Position</button>
          </form>
          {posOut && (
            <div className="font-mono text-sky-300">
              Units: {posOut.units} · Risk: ${posOut.risk_amount} · Capital Required: ${posOut.position_value}
            </div>
          )}
        </div>
      </div>

      {/* SECTION 8 & 10 & 11: NEWS, INSTITUTIONAL DATA, PEERS */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3 text-xs">
        <div className="lg:col-span-2 rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-2">
          <h2 className="text-base font-semibold">Latest News & Headlines</h2>
          {(d.news || []).length === 0 ? (
            <p className="text-slate-400">No recent news headlines returned by the public feed for {h.symbol}.</p>
          ) : (
            <div className="space-y-2">
              {d.news.map((n: any, i: number) => (
                <a key={i} href={n.link} target="_blank" rel="noreferrer" className="block rounded border border-slate-800/80 bg-slate-950/60 p-2.5 hover:border-sky-600">
                  <div className="font-medium text-sky-300">{n.title}</div>
                  <div className="mt-0.5 text-[11px] text-slate-400">
                    {n.publisher} · {n.published_at ? new Date(n.published_at).toLocaleString() : ""}
                  </div>
                </a>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
          <h2 className="text-base font-semibold">Similar Assets & Peers</h2>
          <div className="space-y-1.5">
            {(d.peers || []).map((p: any) => (
              <button
                key={p.symbol}
                onClick={() => setSelectedSymbol(p.symbol)}
                className="flex w-full items-center justify-between rounded border border-slate-800 bg-slate-950/60 px-3 py-2 text-left hover:border-sky-500"
              >
                <span className="font-mono font-semibold text-sky-400">{p.symbol}</span>
                <span className="text-slate-300 truncate max-w-[140px]">{p.name}</span>
              </button>
            ))}
          </div>
          {experienceMode === "pro" && (
            <div className="border-t border-slate-800 pt-2 text-[11px] text-slate-400 space-y-1">
              <div className="font-semibold text-slate-300">Institutional Feed Status:</div>
              {(d.institutional_data?.unavailable_fields || []).map((u: string, idx: number) => (
                <div key={idx}>• {u}</div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* SECTION 12: BEGINNER EDUCATION & GLOSSARY */}
      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
        <h2 className="text-base font-semibold">AI Market Research Assistant ({experienceMode === "beginner" ? "Beginner" : "Professional"} Mode)</h2>
        <div className="flex flex-wrap gap-1.5 text-xs">
          {["What are the biggest risks?", "Why is the trend bullish or bearish?", "Explain this asset in beginner language"].map((qp) => (
            <button
              key={qp}
              onClick={() => {
                setAiQuestion(qp);
                askAI(qp);
              }}
              className="rounded border border-slate-700 bg-slate-800/80 px-2.5 py-1 text-slate-300 hover:bg-slate-700"
            >
              {qp}
            </button>
          ))}
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            askAI(aiQuestion);
          }}
          className="flex gap-2 text-xs"
        >
          <input
            value={aiQuestion}
            onChange={(e) => setAiQuestion(e.target.value)}
            placeholder={`Ask a grounded question about ${h.symbol}...`}
            className="flex-1 rounded border border-slate-700 bg-slate-950 px-3 py-1.5 text-white"
          />
          <button type="submit" disabled={aiAsking} className="rounded bg-sky-600 px-4 py-1.5 font-medium text-white disabled:opacity-50">
            {aiAsking ? "Researching..." : "Ask AI"}
          </button>
        </form>
        {aiAnswer && (
          <div className="rounded border border-slate-800 bg-slate-950/70 p-3.5 text-xs space-y-2">
            <div className="whitespace-pre-wrap text-slate-200 leading-relaxed">{aiAnswer.answer}</div>
            <div className="border-t border-slate-800 pt-2 text-[11px] text-slate-400">
              <div><strong>Citations:</strong> {(aiAnswer.citations || []).join(" · ")}</div>
              {(aiAnswer.missing_data || []).length > 0 && (
                <div className="text-amber-300 mt-0.5"><strong>Missing Data:</strong> {aiAnswer.missing_data.join(" ")}</div>
              )}
            </div>
          </div>
        )}
      </div>

      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
        <h2 className="text-base font-semibold">Beginner Guide & Metric Glossary</h2>
        <div className="grid grid-cols-1 gap-2 md:grid-cols-3 text-xs">
          {(d.beginner_glossary || []).map((g: any, i: number) => (
            <div key={i} className="rounded border border-slate-800/80 bg-slate-950/50 p-3">
              <div className="font-semibold text-sky-300">{g.term}</div>
              <p className="mt-1 text-slate-300">{g.meaning}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
