import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { useAppStore } from "../store/useAppStore";

interface AuthProps {
  onRequireAuth: () => void;
}

export function ScreenerView() {
  const { setSelectedSymbol, setActiveNav } = useAppStore();
  const [assetClass, setAssetClass] = useState("");
  const [country, setCountry] = useState("");
  const [maxPe, setMaxPe] = useState("");
  const [results, setResults] = useState<any[]>([]);

  async function runQuery(e: React.FormEvent) {
    e.preventDefault();
    const res = await apiFetch("/screeners/query", {
      method: "POST",
      body: JSON.stringify({
        asset_class: assetClass || null,
        country: country || null,
        max_pe: maxPe ? Number(maxPe) : null,
      }),
    });
    setResults(res.results || []);
  }

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Global Market Screener</h1>
      <form onSubmit={runQuery} className="flex flex-wrap items-end gap-3 rounded-lg border border-slate-800 bg-slate-900/60 p-4 text-xs">
        <div>
          <label className="block text-slate-400">Asset Class</label>
          <select value={assetClass} onChange={(e) => setAssetClass(e.target.value)} className="mt-1 rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5">
            <option value="">All</option>
            <option value="equities">Equities</option>
            <option value="etfs">ETFs</option>
            <option value="crypto">Crypto</option>
            <option value="forex">Forex</option>
            <option value="commodities">Commodities</option>
          </select>
        </div>
        <div>
          <label className="block text-slate-400">Country</label>
          <input value={country} onChange={(e) => setCountry(e.target.value)} placeholder="India, United States..." className="mt-1 rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5" />
        </div>
        <div>
          <label className="block text-slate-400">Max P/E Ratio</label>
          <input value={maxPe} onChange={(e) => setMaxPe(e.target.value)} type="number" placeholder="30" className="mt-1 w-24 rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono" />
        </div>
        <button type="submit" className="rounded bg-sky-600 px-4 py-1.5 font-medium text-white hover:bg-sky-500">
          Run Screen
        </button>
      </form>

      <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/60">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-800 bg-slate-950/60 text-slate-400">
            <tr>
              <th className="px-4 py-2.5">Symbol</th>
              <th className="px-4 py-2.5">Name</th>
              <th className="px-4 py-2.5">Exchange</th>
              <th className="px-4 py-2.5">Sector</th>
              <th className="px-4 py-2.5">P/E</th>
              <th className="px-4 py-2.5 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {results.map((r) => (
              <tr key={r.symbol}>
                <td className="px-4 py-2 font-mono text-sky-400">{r.symbol}</td>
                <td className="px-4 py-2">{r.name}</td>
                <td className="px-4 py-2 font-mono">{r.exchange}</td>
                <td className="px-4 py-2 text-slate-400">{r.sector}</td>
                <td className="px-4 py-2 font-mono">{r.pe_ratio ?? "—"}</td>
                <td className="px-4 py-2 text-right">
                  <button
                    onClick={() => {
                      setSelectedSymbol(r.symbol);
                      setActiveNav("ai_analysis");
                    }}
                    className="text-sky-400 hover:underline"
                  >
                    Analyze
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function WatchlistsView({ onRequireAuth }: AuthProps) {
  const { token } = useAppStore();
  const [name, setName] = useState("");
  const [symbol, setSymbol] = useState("BTC-USD");
  const [notes, setNotes] = useState("");

  const wlQ = useQuery({
    queryKey: ["watchlists", token],
    queryFn: () => apiFetch("/watchlists"),
    enabled: Boolean(token),
  });

  if (!token) {
    return (
      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-6 text-center text-sm">
        <p className="mb-3 text-slate-300">Sign in to create and manage multi-asset watchlists.</p>
        <button onClick={onRequireAuth} className="rounded bg-sky-600 px-4 py-1.5 text-xs font-medium text-white">
          Sign In
        </button>
      </div>
    );
  }

  async function createWl(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    await apiFetch("/watchlists", { method: "POST", body: JSON.stringify({ name }) });
    setName("");
    wlQ.refetch();
  }

  async function addItem(wlId: number) {
    await apiFetch(`/watchlists/${wlId}/items`, { method: "POST", body: JSON.stringify({ symbol, notes }) });
    setNotes("");
    wlQ.refetch();
  }

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Watchlists</h1>
      <form onSubmit={createWl} className="flex gap-2 text-xs">
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="New watchlist name..." className="rounded border border-slate-700 bg-slate-900 px-3 py-1.5" />
        <button type="submit" className="rounded bg-sky-600 px-3.5 py-1.5 font-medium text-white">Create Watchlist</button>
      </form>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {(wlQ.data || []).map((wl: any) => (
          <div key={wl.id} className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <div className="font-semibold text-sm">{wl.name}</div>
            <div className="flex gap-2 text-xs">
              <input value={symbol} onChange={(e) => setSymbol(e.target.value)} placeholder="Symbol (e.g. AAPL)" className="w-28 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono" />
              <input value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Note..." className="flex-1 rounded border border-slate-700 bg-slate-950 px-2 py-1" />
              <button onClick={() => addItem(wl.id)} className="rounded bg-slate-800 px-2.5 py-1 hover:bg-slate-700">Add</button>
            </div>
            <div className="space-y-1 text-xs">
              {wl.items.map((it: any) => (
                <div key={it.id} className="flex justify-between rounded border border-slate-800/70 bg-slate-950/60 px-2.5 py-1.5">
                  <span className="font-mono text-sky-400">{it.symbol}</span>
                  <span className="text-slate-400">{it.notes || it.asset_group}</span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function PortfolioView({ onRequireAuth }: AuthProps) {
  const { token } = useAppStore();
  const [name, setName] = useState("");
  const [activeId, setActiveId] = useState<number | null>(null);
  const [symbol, setSymbol] = useState("AAPL");
  const [txType, setTxType] = useState("BUY");
  const [qty, setQty] = useState("10");
  const [price, setPrice] = useState("180");
  const [txError, setTxError] = useState("");
  const [stressRes, setStressRes] = useState<any>(null);

  const pfQ = useQuery({
    queryKey: ["portfolios", token],
    queryFn: () => apiFetch("/portfolios"),
    enabled: Boolean(token),
  });

  const sumQ = useQuery({
    queryKey: ["portfolio-summary", activeId],
    queryFn: () => apiFetch(`/portfolios/${activeId}/summary`),
    enabled: Boolean(token && activeId),
  });

  if (!token) {
    return (
      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-6 text-center text-sm">
        <p className="mb-3 text-slate-300">Sign in to manage portfolios, transactions, P&L, and allocations.</p>
        <button onClick={onRequireAuth} className="rounded bg-sky-600 px-4 py-1.5 text-xs font-medium text-white">Sign In</button>
      </div>
    );
  }

  async function createPf(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setTxError("");
    try {
      const res = await apiFetch("/portfolios", { method: "POST", body: JSON.stringify({ name }) });
      setName("");
      setActiveId(res.id);
      pfQ.refetch();
    } catch (err: any) {
      setTxError(err.message || "Failed to create portfolio");
    }
  }

  async function addTx(e: React.FormEvent) {
    e.preventDefault();
    if (!activeId) return;
    setTxError("");
    try {
      await apiFetch(`/portfolios/${activeId}/transactions`, {
        method: "POST",
        body: JSON.stringify({ symbol, tx_type: txType, quantity: Number(qty), price: Number(price) }),
      });
      sumQ.refetch();
    } catch (err: any) {
      setTxError(err.message || "Transaction failed");
    }
  }

  async function runStressTest() {
    if (!activeId) return;
    try {
      const res = await apiFetch(`/portfolios/${activeId}/stress-test`, {
        method: "POST",
        body: JSON.stringify({ equity_shock_pct: -10, crypto_shock_pct: -25, rate_shock_bps: 100 }),
      });
      setStressRes(res);
    } catch (err: any) {
      setTxError(err.message || "Stress test failed");
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Portfolio Management</h1>
      <div className="flex flex-wrap gap-2 text-xs">
        <form onSubmit={createPf} className="flex gap-2">
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="New portfolio..." className="rounded border border-slate-700 bg-slate-900 px-3 py-1.5" />
          <button type="submit" className="rounded bg-sky-600 px-3 py-1.5 font-medium text-white">Create</button>
        </form>
        {(pfQ.data || []).map((p: any) => (
          <button
            key={p.id}
            onClick={() => setActiveId(p.id)}
            className={`rounded px-3 py-1.5 ${activeId === p.id ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"}`}
          >
            {p.name}
          </button>
        ))}
      </div>

      {activeId && (
        <div className="space-y-4">
          <form onSubmit={addTx} className="flex flex-wrap gap-2 rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-xs">
            <input value={symbol} onChange={(e) => setSymbol(e.target.value)} className="w-28 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono" />
            <select value={txType} onChange={(e) => setTxType(e.target.value)} className="rounded border border-slate-700 bg-slate-950 px-2 py-1">
              <option value="BUY">BUY</option>
              <option value="SELL">SELL</option>
            </select>
            <input value={qty} onChange={(e) => setQty(e.target.value)} type="number" step="0.01" placeholder="Qty" className="w-24 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono" />
            <input value={price} onChange={(e) => setPrice(e.target.value)} type="number" step="0.01" placeholder="Price" className="w-24 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono" />
            <button type="submit" className="rounded bg-emerald-600 px-3 py-1 font-medium text-white">Record Transaction</button>
            <button type="button" onClick={runStressTest} className="rounded border border-slate-700 bg-slate-800 px-3 py-1 text-slate-200 hover:bg-slate-700">
              Run Stress Test (-10% Eq / -25% Crypto / +100bps)
            </button>
          </form>

          {stressRes && (
            <div className="rounded border border-amber-800/60 bg-amber-950/20 p-3 text-xs space-y-1">
              <div className="font-semibold text-amber-300">
                Hypothetical Portfolio Stress Test: ${stressRes.base_value} → ${stressRes.stressed_value} ({stressRes.estimated_impact_pct}%)
              </div>
              <div className="text-slate-400">{(stressRes.assumptions || []).join(" · ")}</div>
            </div>
          )}

          {txError && (
            <div className="rounded border border-rose-800 bg-rose-950/40 p-2.5 text-xs text-rose-300">
              {txError}
            </div>
          )}

          {sumQ.data && (
            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-3 lg:grid-cols-4 text-xs">
                <div className="rounded border border-slate-800 bg-slate-900/70 p-3">
                  <div className="text-slate-400">Market Value</div>
                  <div className="mt-1 font-mono text-base font-semibold">${sumQ.data.total_value}</div>
                </div>
                <div className="rounded border border-slate-800 bg-slate-900/70 p-3">
                  <div className="text-slate-400">Cost Basis</div>
                  <div className="mt-1 font-mono text-base font-semibold">${sumQ.data.total_cost}</div>
                </div>
                <div className="rounded border border-slate-800 bg-slate-900/70 p-3">
                  <div className="text-slate-400">Unrealized P&L</div>
                  <div className="mt-1 font-mono text-base font-semibold text-sky-400">${sumQ.data.total_unrealized_pnl}</div>
                </div>
                <div className="rounded border border-slate-800 bg-slate-900/70 p-3">
                  <div className="text-slate-400">Realized P&L</div>
                  <div className="mt-1 font-mono text-base font-semibold text-emerald-400">${sumQ.data.total_realized_pnl}</div>
                </div>
              </div>

              {(sumQ.data.holdings || []).length > 0 && (
                <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/60">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 text-slate-400">
                      <tr>
                        <th className="px-3 py-2">Symbol</th>
                        <th className="px-3 py-2">Quantity</th>
                        <th className="px-3 py-2">Avg Cost</th>
                        <th className="px-3 py-2">Mark Price</th>
                        <th className="px-3 py-2">Unrealized P&L</th>
                        <th className="px-3 py-2">Realized P&L</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {sumQ.data.holdings.map((h: any) => (
                        <tr key={h.symbol}>
                          <td className="px-3 py-2 font-mono text-sky-400">{h.symbol}</td>
                          <td className="px-3 py-2 font-mono">{h.quantity}</td>
                          <td className="px-3 py-2 font-mono">${h.avg_cost}</td>
                          <td className="px-3 py-2 font-mono">${h.mark_price}</td>
                          <td className="px-3 py-2 font-mono">${h.unrealized_pnl}</td>
                          <td className="px-3 py-2 font-mono">${h.realized_pnl}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export function BacktestingView({ onRequireAuth }: AuthProps) {
  const { token, selectedSymbol } = useAppStore();
  const [strategy, setStrategy] = useState("ema_crossover");
  const [stopLoss, setStopLoss] = useState("2.0");
  const [takeProfit, setTakeProfit] = useState("4.0");
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState("");

  async function runBt(e: React.FormEvent) {
    e.preventDefault();
    if (!token) {
      onRequireAuth();
      return;
    }
    setError("");
    try {
      const res = await apiFetch("/backtests/run", {
        method: "POST",
        body: JSON.stringify({
          symbol: selectedSymbol,
          timeframe: "1d",
          strategy,
          stop_loss_pct: Number(stopLoss),
          take_profit_pct: Number(takeProfit),
        }),
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message || "Backtest failed");
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Historical Backtesting Engine</h1>
      <p className="text-xs text-slate-400">Look-ahead-free bar-by-bar execution (signals on bar i close execute on bar i+1 open) with slippage & fees.</p>

      <form onSubmit={runBt} className="flex flex-wrap items-end gap-3 rounded-lg border border-slate-800 bg-slate-900/60 p-4 text-xs">
        <div>
          <label className="block text-slate-400">Symbol</label>
          <div className="mt-1 rounded border border-slate-700 bg-slate-950 px-3 py-1.5 font-mono">{selectedSymbol}</div>
        </div>
        <div>
          <label className="block text-slate-400">Strategy</label>
          <select value={strategy} onChange={(e) => setStrategy(e.target.value)} className="mt-1 rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5">
            <option value="ema_crossover">EMA 9/21 Crossover</option>
            <option value="rsi_reversion">RSI(14) Mean Reversion</option>
            <option value="breakout">20-Bar High Breakout</option>
          </select>
        </div>
        <div>
          <label className="block text-slate-400">Stop Loss %</label>
          <input value={stopLoss} onChange={(e) => setStopLoss(e.target.value)} type="number" step="0.5" className="mt-1 w-20 rounded border border-slate-700 bg-slate-950 px-2 py-1.5 font-mono" />
        </div>
        <div>
          <label className="block text-slate-400">Take Profit %</label>
          <input value={takeProfit} onChange={(e) => setTakeProfit(e.target.value)} type="number" step="0.5" className="mt-1 w-20 rounded border border-slate-700 bg-slate-950 px-2 py-1.5 font-mono" />
        </div>
        <button type="submit" className="rounded bg-sky-600 px-4 py-1.5 font-medium text-white hover:bg-sky-500">Run Backtest</button>
      </form>

      {error && <div className="rounded border border-rose-800 bg-rose-950/40 p-3 text-xs text-rose-300">{error}</div>}

      {result && (
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-5 text-xs">
          <div className="rounded border border-slate-800 bg-slate-900/70 p-3">
            <div className="text-slate-400">Final Equity</div>
            <div className="mt-1 font-mono text-base font-semibold">${result.final_equity}</div>
          </div>
          <div className="rounded border border-slate-800 bg-slate-900/70 p-3">
            <div className="text-slate-400">Total Return</div>
            <div className="mt-1 font-mono text-base font-semibold text-sky-400">{result.total_return_pct}%</div>
          </div>
          <div className="rounded border border-slate-800 bg-slate-900/70 p-3">
            <div className="text-slate-400">Win Rate ({result.total_trades} trades)</div>
            <div className="mt-1 font-mono text-base font-semibold">{result.win_rate_pct}%</div>
          </div>
          <div className="rounded border border-slate-800 bg-slate-900/70 p-3">
            <div className="text-slate-400">Max Drawdown</div>
            <div className="mt-1 font-mono text-base font-semibold text-rose-400">{result.max_drawdown_pct}%</div>
          </div>
          <div className="rounded border border-slate-800 bg-slate-900/70 p-3">
            <div className="text-slate-400">Sharpe Ratio</div>
            <div className="mt-1 font-mono text-base font-semibold">{result.sharpe_ratio}</div>
          </div>
        </div>
      )}
    </div>
  );
}

export function GlobalNewsView() {
  const [category, setCategory] = useState("all");
  const newsQ = useQuery({
    queryKey: ["global-news", category],
    queryFn: () => apiFetch(`/markets/news?category=${encodeURIComponent(category)}`),
    refetchInterval: 120_000,
  });

  const articles = newsQ.data?.articles || [];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Global Financial News</h1>
          <p className="text-xs text-slate-400">
            Live publisher-attributed headlines across global equities, macro, crypto, and commodities.
          </p>
        </div>
        <div className="flex gap-1.5 text-xs">
          {["all", "equities", "macro", "crypto", "commodities"].map((c) => (
            <button
              key={c}
              onClick={() => setCategory(c)}
              className={`rounded px-3 py-1 capitalize ${category === c ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"}`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      {newsQ.isLoading ? (
        <div className="p-6 text-center text-xs text-slate-400">Fetching latest financial news...</div>
      ) : articles.length === 0 ? (
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-6 text-center text-xs text-slate-400">
          No articles returned by the news feed for this category.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {articles.map((a: any, i: number) => (
            <a
              key={i}
              href={a.link}
              target="_blank"
              rel="noreferrer"
              className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 hover:border-sky-600 transition block"
            >
              <div className="text-sm font-medium text-sky-300">{a.title}</div>
              <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400">
                <span>{a.publisher} · {a.data_source}</span>
                <span className="font-mono">{a.published_at ? new Date(a.published_at).toLocaleString() : ""}</span>
              </div>
            </a>
          ))}
        </div>
      )}
    </div>
  );
}


export function CalendarView() {
  const { timezone } = useAppStore();
  const [tab, setTab] = useState<"macro" | "earnings">("macro");
  const calQ = useQuery({
    queryKey: ["economic-calendar", timezone],
    queryFn: () => apiFetch(`/calendar/events?timezone=${encodeURIComponent(timezone)}`),
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold">Economic & Earnings Calendar</h1>
          <p className="text-xs text-slate-400">
            Macro releases converted to {timezone} (static Reference Macro Schedule until live calendar API key is configured).
          </p>
        </div>
        <div className="flex gap-1.5 text-xs">
          <button onClick={() => setTab("macro")} className={`rounded px-3 py-1 ${tab === "macro" ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"}`}>
            Economic Calendar
          </button>
          <button onClick={() => setTab("earnings")} className={`rounded px-3 py-1 ${tab === "earnings" ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"}`}>
            Earnings Calendar
          </button>
        </div>
      </div>

      {tab === "earnings" ? (
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-6 text-xs text-slate-300 space-y-2">
          <div className="font-semibold text-amber-300">Licensed Earnings Feed Required</div>
          <p className="text-slate-400">
            Global corporate earnings schedules and EPS estimates require a configured institutional calendar key (e.g.,{" "}
            <code className="font-mono text-slate-200">FINNHUB_API_KEY</code> or{" "}
            <code className="font-mono text-slate-200">FMP_API_KEY</code> in <code className="font-mono">.env</code>). No synthetic earnings dates are generated.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/60">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-950/60 text-slate-400">
              <tr>
                <th className="px-4 py-2.5">Local Time ({timezone})</th>
                <th className="px-4 py-2.5">Country / CCY</th>
                <th className="px-4 py-2.5">Event</th>
                <th className="px-4 py-2.5">Impact</th>
                <th className="px-4 py-2.5">Forecast / Previous</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {(calQ.data || []).map((ev: any) => (
                <tr key={ev.id}>
                  <td className="px-4 py-2.5 font-mono">{new Date(ev.event_time_local).toLocaleString()}</td>
                  <td className="px-4 py-2.5">{ev.country} ({ev.currency})</td>
                  <td className="px-4 py-2.5 font-medium">{ev.title}</td>
                  <td className="px-4 py-2.5">
                    <span className={`rounded px-2 py-0.5 text-[11px] ${ev.impact === "High" ? "bg-rose-500/20 text-rose-300" : "bg-amber-500/20 text-amber-300"}`}>
                      {ev.impact}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 font-mono text-slate-300">{ev.forecast || "—"} / {ev.previous || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export function AlertsView({ onRequireAuth }: AuthProps) {
  const { token, selectedSymbol } = useAppStore();
  const [cond, setCond] = useState("price_above");
  const [thresh, setThresh] = useState("100");
  const [evalRes, setEvalRes] = useState<any>(null);

  const alertsQ = useQuery({
    queryKey: ["alerts", token],
    queryFn: () => apiFetch("/alerts"),
    enabled: Boolean(token),
  });

  if (!token) {
    return (
      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-6 text-center text-sm">
        <p className="mb-3 text-slate-300">Sign in to configure price and indicator alerts.</p>
        <button onClick={onRequireAuth} className="rounded bg-sky-600 px-4 py-1.5 text-xs font-medium text-white">Sign In</button>
      </div>
    );
  }

  async function createAlert(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/alerts", {
      method: "POST",
      body: JSON.stringify({ symbol: selectedSymbol, condition_type: cond, threshold: Number(thresh) }),
    });
    alertsQ.refetch();
  }

  async function evaluateAll() {
    const res = await apiFetch("/alerts/evaluate", { method: "POST" });
    setEvalRes(res);
    alertsQ.refetch();
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Alert Engine</h1>
        <button onClick={evaluateAll} className="rounded border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs hover:bg-slate-700">
          Evaluate Active Alerts
        </button>
      </div>
      <form onSubmit={createAlert} className="flex flex-wrap gap-2 rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-xs">
        <span className="rounded bg-slate-950 px-3 py-1.5 font-mono">{selectedSymbol}</span>
        <select value={cond} onChange={(e) => setCond(e.target.value)} className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5">
          <option value="price_above">Price Above</option>
          <option value="price_below">Price Below</option>
          <option value="change_pct_above">% Move Above</option>
        </select>
        <input value={thresh} onChange={(e) => setThresh(e.target.value)} type="number" step="0.01" className="w-28 rounded border border-slate-700 bg-slate-950 px-2 py-1.5 font-mono" />
        <button type="submit" className="rounded bg-sky-600 px-3.5 py-1.5 font-medium text-white">Add Alert</button>
      </form>
      {evalRes && <div className="text-xs text-sky-300">Evaluated {evalRes.evaluated} alerts · Triggered: {evalRes.triggered.length}</div>}
      <div className="space-y-2 text-xs">
        {(alertsQ.data || []).map((a: any) => (
          <div key={a.id} className="flex justify-between rounded border border-slate-800 bg-slate-900/60 px-4 py-2.5">
            <span className="font-mono">{a.symbol} · {a.condition_type} {a.threshold}</span>
            <span className="text-slate-400">{a.last_triggered_at ? `Triggered ${new Date(a.last_triggered_at).toLocaleString()}` : "Armed"}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function ResearchView({ onRequireAuth }: AuthProps) {
  const { token, selectedSymbol } = useAppStore();
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");

  const notesQ = useQuery({
    queryKey: ["research-notes", token],
    queryFn: () => apiFetch("/research/notes"),
    enabled: Boolean(token),
  });

  if (!token) {
    return (
      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-6 text-center text-sm">
        <p className="mb-3 text-slate-300">Sign in to save research notes and export reports.</p>
        <button onClick={onRequireAuth} className="rounded bg-sky-600 px-4 py-1.5 text-xs font-medium text-white">Sign In</button>
      </div>
    );
  }

  async function saveNote(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    await apiFetch("/research/notes", {
      method: "POST",
      body: JSON.stringify({ title, content_md: content, symbol: selectedSymbol }),
    });
    setTitle("");
    setContent("");
    notesQ.refetch();
  }

  async function downloadCsv() {
    const csvText = await apiFetch<string>("/research/export/csv");
    const blob = new Blob([csvText], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "trendnew_research_notes.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Research Workspace</h1>
        <button onClick={downloadCsv} className="rounded border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs hover:bg-slate-700">
          Export Notes CSV
        </button>
      </div>
      <form onSubmit={saveNote} className="space-y-2 rounded-lg border border-slate-800 bg-slate-900/60 p-4 text-xs">
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Research thesis title..." className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-1.5" />
        <textarea value={content} onChange={(e) => setContent(e.target.value)} rows={3} placeholder="Markdown notes, key levels, macro context..." className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-1.5" />
        <button type="submit" className="rounded bg-sky-600 px-4 py-1.5 font-medium text-white">Save Research Note</button>
      </form>
      <div className="space-y-2 text-xs">
        {(notesQ.data || []).map((n: any) => (
          <div key={n.id} className="rounded border border-slate-800 bg-slate-900/60 p-3.5">
            <div className="font-semibold text-sm">{n.title}</div>
            <p className="mt-1 whitespace-pre-wrap text-slate-300">{n.content_md}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

export function LearnView() {
  const topics = [
    { title: "Stocks & Equities", desc: "Ownership shares in a corporation. Evaluated via revenue growth, margins, cash flow, P/E, and technical trend." },
    { title: "ETFs & Mutual Funds", desc: "Pooled baskets of assets. Compare expense ratios, AUM, benchmark tracking error, and diversification." },
    { title: "Bonds & Fixed Income", desc: "Debt instruments paying coupons until maturity. Bond prices move inversely to interest rates based on modified duration." },
    { title: "Forex & Currencies", desc: "Currency pairs driven by central bank interest-rate differentials, inflation, GDP, and capital flows." },
    { title: "Cryptocurrencies", desc: "24/7 digital assets with high volatility and drawdown risk; distinguish spot exchange data from on-chain metrics." },
    { title: "Technical & Risk Analysis", desc: "Deterministic indicators (RSI, MACD, ATR, Bollinger), market structure (BOS/CHoCH), VaR, Sortino, and position sizing." },
  ];
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">TrendNew Learning Center</h1>
        <p className="text-xs text-slate-400">Educational foundations for global financial markets, risk management, and evidence-based research.</p>
      </div>
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3 text-xs">
        {topics.map((t) => (
          <div key={t.title} className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-1.5">
            <div className="text-sm font-semibold text-sky-300">{t.title}</div>
            <p className="text-slate-300 leading-relaxed">{t.desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}


export function SettingsView() {
  const { theme, toggleTheme, timezone, setTimezone, timeframe, setTimeframe, user, setAuth, token } = useAppStore();
  const [probing, setProbing] = useState(false);
  const [discovering, setDiscovering] = useState(false);
  const [discMsg, setDiscMsg] = useState("");

  const healthQ = useQuery({
    queryKey: ["api-health"],
    queryFn: () => apiFetch("/monitoring/health"),
    refetchInterval: 30_000,
  });

  const discQ = useQuery({
    queryKey: ["discovery-dashboard"],
    queryFn: () => apiFetch("/monitoring/discovery"),
    refetchInterval: 60_000,
  });

  async function refreshHealth() {
    setProbing(true);
    try {
      await apiFetch("/monitoring/refresh", { method: "POST" });
      await healthQ.refetch();
    } finally {
      setProbing(false);
    }
  }

  async function runDiscovery(mode: "incremental" | "reconciliation") {
    if (!token) {
      setDiscMsg("Sign in required to trigger admin discovery jobs.");
      return;
    }
    setDiscovering(true);
    setDiscMsg("");
    try {
      await apiFetch(`/monitoring/discovery/run?mode=${mode}`, { method: "POST" });
      setDiscMsg(`Completed ${mode} discovery run.`);
      await discQ.refetch();
    } catch (err: any) {
      setDiscMsg(err.message || "Discovery failed");
    } finally {
      setDiscovering(false);
    }
  }

  async function changeLifecycle(sym: string, nextStatus: string) {
    if (!token) {
      setDiscMsg("Sign in required to verify or update asset lifecycle status.");
      return;
    }
    await apiFetch(`/monitoring/discovery/status/${encodeURIComponent(sym)}?status=${encodeURIComponent(nextStatus)}`, {
      method: "POST",
    });
    await discQ.refetch();
  }

  function statusBadge(st: string) {
    if (st === "Healthy") return "bg-emerald-500/20 text-emerald-300";
    if (st === "Delayed") return "bg-sky-500/20 text-sky-300";
    if (st === "Stale" || st === "Degraded") return "bg-amber-500/20 text-amber-300";
    return "bg-rose-500/20 text-rose-300";
  }

  const hData = healthQ.data;

  return (
    <div className="space-y-6">
      <div className="max-w-xl space-y-4">
        <h1 className="text-xl font-semibold">Terminal Settings</h1>
        <div className="space-y-3 rounded-lg border border-slate-800 bg-slate-900/60 p-4 text-xs">
          <div className="flex items-center justify-between">
            <span>Appearance Theme</span>
            <button onClick={toggleTheme} className="rounded border border-slate-700 bg-slate-800 px-3 py-1.5 capitalize">
              {theme} Mode
            </button>
          </div>
          <div className="flex items-center justify-between gap-4">
            <span>Display Timezone</span>
            <select value={timezone} onChange={(e) => setTimezone(e.target.value)} className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5">
              {["UTC", "America/New_York", "Asia/Kolkata", "Europe/London", "Asia/Tokyo", "Asia/Hong_Kong"].map((tz) => (
                <option key={tz} value={tz}>{tz}</option>
              ))}
            </select>
          </div>
          <div className="flex items-center justify-between gap-4">
            <span>Default Chart Timeframe</span>
            <select value={timeframe} onChange={(e) => setTimeframe(e.target.value)} className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono">
              {["15m", "1h", "4h", "1d"].map((tf) => (
                <option key={tf} value={tf}>{tf}</option>
              ))}
            </select>
          </div>
          {user && (
            <div className="border-t border-slate-800 pt-3 flex items-center justify-between">
              <span className="text-slate-400">Signed in as {user.email}</span>
              <button onClick={() => setAuth(null, null)} className="rounded bg-rose-600/80 px-3 py-1 text-white">
                Sign Out
              </button>
            </div>
          )}
        </div>
      </div>

      {/* System Health -> API Monitoring */}
      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold">System Health → API Monitoring</h2>
            <p className="text-xs text-slate-400">
              Live provider connectivity, data age, latency, rate limits, and per-asset-category status.
            </p>
            {hData?.audit_summary && (
              <div className="mt-1.5 flex flex-wrap gap-2 font-mono text-[11px] text-slate-300">
                <span className="rounded bg-slate-800 px-2 py-0.5">Mock Data (Prod): {hData.audit_summary.mock_data_in_prod}</span>
                <span className="rounded bg-slate-800 px-2 py-0.5">Hardcoded Ratios: {hData.audit_summary.hardcoded_ratios_count}</span>
                <span className="rounded bg-slate-800 px-2 py-0.5">MarketData DB: {hData.audit_summary.market_data_rows}</span>
                <span className="rounded bg-slate-800 px-2 py-0.5">Candles DB: {hData.audit_summary.historical_candles_rows}</span>
              </div>
            )}
          </div>
          <button
            onClick={refreshHealth}
            disabled={probing}
            className="rounded bg-sky-600 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-sky-500 disabled:opacity-50"
          >
            {probing ? "Probing Providers..." : "Refresh Health Check"}
          </button>
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3 text-xs">
          {(hData?.providers || []).map((p: any) => (
            <div key={p.provider} className="rounded border border-slate-800 bg-slate-950/60 p-3.5 space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sm">{p.provider}</span>
                <span className={`rounded px-2 py-0.5 font-mono text-[11px] ${statusBadge(p.status)}`}>{p.status}</span>
              </div>
              <div className="text-slate-400">{p.connection_type} · {p.connected ? "Connected" : "Disconnected"}</div>
              <div className="font-mono text-[11px] text-slate-300">
                Avg Latency: {p.avg_response_time_ms != null ? `${p.avg_response_time_ms} ms` : "—"} · Errors: {p.error_count}
              </div>
              <div className="font-mono text-[11px] text-slate-400">
                Data Age: {p.data_age_seconds != null ? `${p.data_age_seconds}s` : "—"}
              </div>
              <div className="text-[11px] text-slate-500">Rate Limit: {p.rate_limit}</div>
              <div className="text-[11px] text-slate-400">Categories: {p.supported_categories.join(", ")}</div>
            </div>
          ))}
        </div>

        {(hData?.categories || []).length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2">Asset Category</th>
                  <th className="py-2">Provider</th>
                  <th className="py-2">Status</th>
                  <th className="py-2">Data Age</th>
                  <th className="py-2">Last Checked</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {hData.categories.map((c: any) => (
                  <tr key={c.asset_class}>
                    <td className="py-2 font-mono capitalize">{c.asset_class}</td>
                    <td className="py-2">{c.provider}</td>
                    <td className="py-2"><span className={`rounded px-2 py-0.5 text-[11px] ${statusBadge(c.status)}`}>{c.status}</span></td>
                    <td className="py-2 font-mono">{c.data_age_seconds != null ? `${c.data_age_seconds}s` : "—"}</td>
                    <td className="py-2 font-mono text-slate-400">{new Date(c.last_checked).toLocaleTimeString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {(hData?.error_logs || []).length > 0 && (
          <div className="border-t border-slate-800 pt-3 text-xs space-y-1">
            <div className="font-semibold text-rose-300">Recent Provider Error Logs</div>
            {hData.error_logs.slice(0, 5).map((err: any, i: number) => (
              <div key={i} className="font-mono text-[11px] text-slate-400">
                [{err.timestamp}] {err.provider}: {err.error}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Asset Discovery Monitoring */}
      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold">Admin → Asset Discovery Monitoring</h2>
            <p className="text-xs text-slate-400">
              Automatic new-listing discovery, lifecycle verification queue, duplicate prevention, and provider coverage.
            </p>
          </div>
          <div className="flex gap-2 text-xs">
            <button
              onClick={() => runDiscovery("incremental")}
              disabled={discovering}
              className="rounded bg-sky-600 px-3 py-1.5 font-medium text-white hover:bg-sky-500 disabled:opacity-50"
            >
              {discovering ? "Running..." : "Run Incremental Discovery"}
            </button>
            <button
              onClick={() => runDiscovery("reconciliation")}
              disabled={discovering}
              className="rounded border border-slate-700 bg-slate-800 px-3 py-1.5 text-slate-200 hover:bg-slate-700 disabled:opacity-50"
            >
              Daily Reconciliation
            </button>
          </div>
        </div>

        {discMsg && <div className="text-xs text-sky-300">{discMsg}</div>}

        {discQ.data && (
          <div className="space-y-4 text-xs">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              <div className="rounded border border-slate-800 bg-slate-950/60 p-3">
                <div className="text-slate-400">Total Assets</div>
                <div className="mt-1 font-mono text-base font-semibold">{discQ.data.total_assets}</div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-950/60 p-3">
                <div className="text-slate-400">New (24h)</div>
                <div className="mt-1 font-mono text-base font-semibold text-emerald-400">{discQ.data.newly_discovered_24h}</div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-950/60 p-3">
                <div className="text-slate-400">Pending Verification</div>
                <div className="mt-1 font-mono text-base font-semibold text-amber-300">{discQ.data.pending_verification_count}</div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-950/60 p-3">
                <div className="text-slate-400">Failed Sync Jobs</div>
                <div className="mt-1 font-mono text-base font-semibold text-rose-400">{discQ.data.failed_sync_jobs}</div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-950/60 p-3">
                <div className="text-slate-400">Duplicates Skipped</div>
                <div className="mt-1 font-mono text-base font-semibold">{discQ.data.duplicates_skipped}</div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-950/60 p-3">
                <div className="text-slate-400">Delisted / Expired</div>
                <div className="mt-1 font-mono text-base font-semibold">{discQ.data.delisted_or_expired_count}</div>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              <div className="rounded border border-slate-800 bg-slate-950/50 p-3">
                <div className="mb-2 font-semibold text-slate-300">Provider Coverage</div>
                <div className="space-y-1 font-mono text-[11px]">
                  {(discQ.data.provider_coverage || []).map((p: any) => (
                    <div key={p.provider} className="flex justify-between">
                      <span>{p.provider}</span>
                      <span className="text-sky-400">{p.count}</span>
                    </div>
                  ))}
                </div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-950/50 p-3">
                <div className="mb-2 font-semibold text-slate-300">Category Coverage</div>
                <div className="space-y-1 font-mono text-[11px]">
                  {(discQ.data.category_coverage || []).map((c: any) => (
                    <div key={c.category} className="flex justify-between">
                      <span>{c.category}</span>
                      <span className="text-sky-400">{c.count}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {(discQ.data.pending_verification || []).length > 0 && (
              <div className="overflow-x-auto">
                <div className="mb-2 font-semibold text-amber-300">Assets Pending Verification</div>
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-800 text-slate-400">
                    <tr>
                      <th className="py-2">Symbol</th>
                      <th className="py-2">Name</th>
                      <th className="py-2">Provider</th>
                      <th className="py-2 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {discQ.data.pending_verification.map((item: any) => (
                      <tr key={item.symbol}>
                        <td className="py-2 font-mono text-sky-400">{item.symbol}</td>
                        <td className="py-2">{item.name}</td>
                        <td className="py-2 text-slate-400">{item.data_provider}</td>
                        <td className="py-2 text-right space-x-2">
                          <button onClick={() => changeLifecycle(item.symbol, "Verified")} className="rounded bg-emerald-600 px-2 py-0.5 text-[11px] text-white">
                            Verify
                          </button>
                          <button onClick={() => changeLifecycle(item.symbol, "Delisted")} className="rounded bg-rose-600/80 px-2 py-0.5 text-[11px] text-white">
                            Delist
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
