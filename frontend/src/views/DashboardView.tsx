import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, RotateCcw, SlidersHorizontal } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useQuoteSocket } from "../hooks/useQuoteSocket";
import { useAppStore } from "../store/useAppStore";
import { CandlestickChart } from "../components/CandlestickChart";

export function DashboardView() {
  const {
    selectedSymbol,
    setSelectedSymbol,
    recentSymbols,
    timeframe,
    timezone,
    theme,
    setActiveNav,
    dashboardWidgets,
    toggleDashboardWidget,
    moveDashboardWidget,
    resetDashboardWidgets,
  } = useAppStore();

  const [customizing, setCustomizing] = useState(false);

  const overviewQ = useQuery({
    queryKey: ["markets-overview", timezone],
    queryFn: () => apiFetch(`/markets/overview?timezone=${encodeURIComponent(timezone)}`),
  });

  const quoteQ = useQuery({
    queryKey: ["quote", selectedSymbol],
    queryFn: () => apiFetch(`/markets/instruments/${encodeURIComponent(selectedSymbol)}/quote`),
    refetchInterval: 60_000,
    refetchOnWindowFocus: true,
  });

  const candlesQ = useQuery({
    queryKey: ["candles", selectedSymbol, timeframe],
    queryFn: () => apiFetch(`/markets/instruments/${encodeURIComponent(selectedSymbol)}/candles?timeframe=${timeframe}`),
    refetchInterval: 120_000,
  });

  const featuredQ = useQuery({
    queryKey: ["featured-instruments"],
    queryFn: () => apiFetch("/markets/instruments?limit=6"),
  });

  const newsQ = useQuery({
    queryKey: ["dashboard-news"],
    queryFn: () => apiFetch("/markets/news?category=all"),
    refetchInterval: 120_000,
  });

  const calendarQ = useQuery({
    queryKey: ["dashboard-calendar", timezone],
    queryFn: () => apiFetch(`/calendar/events?timezone=${encodeURIComponent(timezone)}`),
  });

  const healthQ = useQuery({
    queryKey: ["dashboard-health"],
    queryFn: () => apiFetch("/monitoring/health"),
  });

  const { liveQuote, wsStatus } = useQuoteSocket(selectedSymbol);

  const exchanges = overviewQ.data?.exchanges || [];
  const openCount = exchanges.filter((e: any) => e.is_open).length;
  const quote = liveQuote || quoteQ.data;
  const candles = candlesQ.data?.candles || [];
  const featuredSymbols: string[] = (featuredQ.data || []).map((i: any) => i.symbol);

  function renderWidget(id: string) {
    switch (id) {
      case "summary":
        return (
          <div key={id} className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3.5">
              <div className="text-xs text-slate-400">Global Exchanges Open</div>
              <div className="mt-1 font-mono text-lg font-semibold text-emerald-400">
                {openCount} / {exchanges.length || 12}
              </div>
              <div className="mt-1 text-[11px] text-slate-500">TZ: {timezone}</div>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3.5">
              <div className="text-xs text-slate-400">Active Symbol ({selectedSymbol})</div>
              <div className="mt-1 font-mono text-lg font-semibold">
                {quote?.available ? `$${Number(quote.price).toLocaleString()}` : "Unavailable"}
              </div>
              <div className="mt-1 text-[11px] text-slate-400">
                {quote?.available ? `${quote.data_source} · ${quote.freshness_status || "DELAYED"}` : quote?.message || "Configure API key"}
                <span className="ml-1.5 font-mono text-[10px] text-sky-400">({wsStatus === "connected" ? "WS Live" : "REST Poll"})</span>
              </div>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3.5">
              <div className="text-xs text-slate-400">24h / Session Change</div>
              <div className={`mt-1 font-mono text-lg font-semibold ${(quote?.change_pct || 0) >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
                {quote?.available && quote?.change_pct != null ? `${quote.change_pct.toFixed(2)}%` : "—"}
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                {quote?.fetched_at ? new Date(quote.fetched_at).toLocaleTimeString() : "No snapshot"}
              </div>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3.5 flex flex-col justify-between">
              <div className="text-xs text-slate-400">Decision & Research Tools</div>
              <div className="mt-2 flex gap-1.5">
                <button onClick={() => setActiveNav("asset_intelligence")} className="flex-1 rounded bg-sky-600 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-sky-500">
                  Intelligence
                </button>
                <button onClick={() => setActiveNav("wizard")} className="rounded border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs text-slate-200 hover:bg-slate-700">
                  Wizard
                </button>
              </div>
            </div>
          </div>
        );

      case "recent":
        return (
          <div key={id} className="rounded-lg border border-slate-800 bg-slate-900/60 p-3.5 flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-slate-400 mr-1">Recently Viewed:</span>
              {recentSymbols.map((sym) => (
                <button
                  key={sym}
                  onClick={() => {
                    setSelectedSymbol(sym);
                    setActiveNav("asset_intelligence");
                  }}
                  className={`rounded px-2.5 py-1 font-mono transition ${
                    selectedSymbol === sym ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                  }`}
                >
                  {sym}
                </button>
              ))}
            </div>
            <button onClick={() => setActiveNav("compare")} className="text-sky-400 hover:underline">
              Compare Assets →
            </button>
          </div>
        );

      case "chart":
        return (
          <div key={id} className="rounded-lg border border-slate-800 bg-slate-900/60 p-4">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="font-mono text-sm font-semibold">{selectedSymbol}</span>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">{timeframe}</span>
                {candlesQ.data?.data_source && <span className="text-[11px] text-slate-400">Source: {candlesQ.data.data_source}</span>}
              </div>
              <button onClick={() => setActiveNav("asset_intelligence")} className="text-xs text-sky-400 hover:underline">
                Open Full Asset Intelligence →
              </button>
            </div>
            <CandlestickChart candles={candles} theme={theme} height={340} />
          </div>
        );

      case "sessions":
        return (
          <div key={id} className="rounded-lg border border-slate-800 bg-slate-900/60 p-4">
            <h2 className="mb-3 text-sm font-semibold">Global Exchange Sessions</h2>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
              {exchanges.slice(0, 8).map((ex: any) => (
                <div key={ex.exchange_code} className="flex items-center justify-between rounded border border-slate-800/80 bg-slate-950/60 px-3 py-2">
                  <div>
                    <div className="font-mono text-xs font-semibold">{ex.exchange_code}</div>
                    <div className="text-[11px] text-slate-400">{ex.session_label}</div>
                  </div>
                  <span className={`rounded px-2 py-0.5 text-[10px] font-medium ${ex.is_open ? "bg-emerald-500/15 text-emerald-400" : "bg-slate-800 text-slate-400"}`}>
                    {ex.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        );

      case "calendar_health":
        return (
          <div key={id} className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold">Upcoming Macro Schedule</h2>
                <button onClick={() => setActiveNav("calendar")} className="text-sky-400 hover:underline">Full Calendar →</button>
              </div>
              {(calendarQ.data || []).slice(0, 4).map((ev: any) => (
                <div key={ev.id} className="flex items-center justify-between rounded border border-slate-800/70 bg-slate-950/50 px-3 py-2">
                  <span>{ev.title} ({ev.currency})</span>
                  <span className="font-mono text-slate-400">{new Date(ev.event_time_local).toLocaleDateString()}</span>
                </div>
              ))}
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold">Data Provider Health</h2>
                <button onClick={() => setActiveNav("settings")} className="text-sky-400 hover:underline">System Health →</button>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {(healthQ.data?.providers || []).slice(0, 4).map((p: any) => (
                  <div key={p.provider} className="flex items-center justify-between rounded border border-slate-800/70 bg-slate-950/50 px-3 py-2">
                    <span className="font-medium">{p.provider}</span>
                    <span className={`font-mono text-[11px] ${p.connected ? "text-emerald-400" : "text-slate-500"}`}>{p.status}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        );

      case "news":
        return (
          <div key={id} className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-2">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Latest Market Headlines</h2>
              <button onClick={() => setActiveNav("news")} className="text-xs text-sky-400 hover:underline">View All News →</button>
            </div>
            <div className="grid grid-cols-1 gap-2 md:grid-cols-2 text-xs">
              {(newsQ.data?.articles || []).slice(0, 4).map((a: any, i: number) => (
                <a key={i} href={a.link} target="_blank" rel="noreferrer" className="rounded border border-slate-800/80 bg-slate-950/60 p-2.5 hover:border-sky-600 block">
                  <div className="font-medium text-sky-300">{a.title}</div>
                  <div className="mt-1 text-[10px] text-slate-400">{a.publisher} · {a.published_at ? new Date(a.published_at).toLocaleString() : ""}</div>
                </a>
              ))}
            </div>
          </div>
        );
      default:
        return null;
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Market & Investment Overview</h1>
          <p className="text-xs text-slate-400">
            Track global markets, research investments, and plan long-term wealth. Educational & analytical research only.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {featuredSymbols.map((sym) => (
            <button
              key={sym}
              onClick={() => setSelectedSymbol(sym)}
              className={`rounded px-2.5 py-1 text-xs font-mono transition ${
                selectedSymbol === sym ? "bg-sky-600 text-white" : "bg-slate-800/80 text-slate-300 hover:bg-slate-700"
              }`}
            >
              {sym}
            </button>
          ))}
          <button
            onClick={() => setCustomizing(!customizing)}
            className="flex items-center gap-1 rounded border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs text-slate-200 hover:bg-slate-700"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" /> Customize
          </button>
        </div>
      </div>

      {customizing && (
        <div className="rounded-lg border border-sky-800/50 bg-slate-900/90 p-3.5 text-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-sky-300">Customize Dashboard Widgets</span>
            <button onClick={resetDashboardWidgets} className="flex items-center gap-1 text-slate-400 hover:text-white">
              <RotateCcw className="h-3 w-3" /> Restore Default
            </button>
          </div>
          <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2 lg:grid-cols-3">
            {dashboardWidgets.map((w, idx) => (
              <div key={w.id} className="flex items-center justify-between rounded border border-slate-800 bg-slate-950/60 px-2.5 py-1.5">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input type="checkbox" checked={w.visible} onChange={() => toggleDashboardWidget(w.id)} />
                  <span>{w.label}</span>
                </label>
                <div className="flex gap-1">
                  <button disabled={idx === 0} onClick={() => moveDashboardWidget(w.id, -1)} aria-label={`Move ${w.label} up`} className="p-0.5 text-slate-400 hover:text-white disabled:opacity-30">
                    <ArrowUp className="h-3.5 w-3.5" />
                  </button>
                  <button disabled={idx === dashboardWidgets.length - 1} onClick={() => moveDashboardWidget(w.id, 1)} aria-label={`Move ${w.label} down`} className="p-0.5 text-slate-400 hover:text-white disabled:opacity-30">
                    <ArrowDown className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Goal-Oriented Quick Actions */}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-5 text-xs">
        <button
          onClick={() => setActiveNav("global_markets")}
          className="rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-left hover:border-sky-500/40 hover:bg-slate-800/70"
        >
          <div className="font-semibold text-sky-300">Explore Markets</div>
          <div className="text-[10px] text-slate-400">Stocks, ETFs, Bonds & FX</div>
        </button>
        <button
          onClick={() => setActiveNav("asset_intelligence")}
          className="rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-left hover:border-sky-500/40 hover:bg-slate-800/70"
        >
          <div className="font-semibold text-sky-300">Investment Insights</div>
          <div className="text-[10px] text-slate-400">Deep dive on {selectedSymbol}</div>
        </button>
        <button
          onClick={() => setActiveNav("sip_planner")}
          className="rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-left hover:border-sky-500/40 hover:bg-slate-800/70"
        >
          <div className="font-semibold text-emerald-400">Smart SIP Planner</div>
          <div className="text-[10px] text-slate-400">SIP, Step-Up & Goal Solver</div>
        </button>
        <button
          onClick={() => setActiveNav("compare")}
          className="rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-left hover:border-sky-500/40 hover:bg-slate-800/70"
        >
          <div className="font-semibold text-sky-300">Compare Investments</div>
          <div className="text-[10px] text-slate-400">Side-by-side metrics</div>
        </button>
        <button
          onClick={() => setActiveNav("portfolio")}
          className="rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-left hover:border-sky-500/40 hover:bg-slate-800/70 col-span-2 sm:col-span-1"
        >
          <div className="font-semibold text-sky-300">My Portfolio</div>
          <div className="text-[10px] text-slate-400">Holdings, Risk & Stress Test</div>
        </button>
      </div>

      {dashboardWidgets.filter((w) => w.visible).map((w) => renderWidget(w.id))}
    </div>
  );
}
