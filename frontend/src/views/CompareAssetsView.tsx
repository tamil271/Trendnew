import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { freshnessBadgeClass } from "../lib/refreshConfig";
import { useAppStore } from "../store/useAppStore";

export function CompareAssetsView() {
  const { recentSymbols, setSelectedSymbol, setActiveNav } = useAppStore();
  const [symbolsInput, setSymbolsInput] = useState(recentSymbols.slice(0, 4).join(",") || "NVDA,AAPL,BTC-USD");
  const [querySymbols, setQuerySymbols] = useState(symbolsInput);

  const cmpQ = useQuery({
    queryKey: ["universal-compare", querySymbols],
    queryFn: () => apiFetch(`/assets/compare/universal?symbols=${encodeURIComponent(querySymbols)}`),
  });

  const rows = cmpQ.data?.compared || [];

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Multi-Asset Side-by-Side Comparison</h1>
        <p className="text-xs text-slate-400">Compare 2–5 stocks, ETFs, bonds, crypto, forex, or commodities using verified backend metrics.</p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          setQuerySymbols(symbolsInput);
        }}
        className="flex flex-wrap gap-2 text-xs"
      >
        <input
          value={symbolsInput}
          onChange={(e) => setSymbolsInput(e.target.value)}
          placeholder="Comma-separated symbols (up to 5), e.g. NVDA,SPY,US10Y,BTC-USD"
          className="flex-1 min-w-[260px] rounded border border-slate-700 bg-slate-900 px-3 py-1.5 font-mono text-white"
        />
        <button type="submit" className="rounded bg-sky-600 px-4 py-1.5 font-medium text-white hover:bg-sky-500">
          Compare Assets
        </button>
      </form>

      {cmpQ.isLoading ? (
        <div className="p-6 text-center text-xs text-slate-400">Comparing instruments...</div>
      ) : rows.length === 0 ? (
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-6 text-center text-xs text-slate-400">
          Enter 2–5 valid symbols above to compare.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/60">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-950/60 text-slate-400">
              <tr>
                <th className="px-4 py-3">Metric</th>
                {rows.map((r: any) => (
                  <th key={r.symbol} className="px-4 py-3">
                    <button
                      onClick={() => {
                        setSelectedSymbol(r.symbol);
                        setActiveNav("asset_intelligence");
                      }}
                      className="font-mono text-sky-400 hover:underline"
                    >
                      {r.symbol}
                    </button>
                    <div className="text-[10px] font-normal text-slate-400">{r.asset_class} · {r.exchange}</div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {[
                { label: "Name", key: "name" },
                { label: "Price", render: (r: any) => (r.price != null ? `${Number(r.price).toLocaleString()} ${r.currency}` : "Unavailable") },
                { label: "Change %", render: (r: any) => (r.change_pct != null ? `${r.change_pct >= 0 ? "+" : ""}${r.change_pct}%` : "—") },
                { label: "Freshness", render: (r: any) => <span className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${freshnessBadgeClass(r.freshness_status)}`}>{r.freshness_status}</span> },
                { label: "RSI (14)", render: (r: any) => r.rsi_14 ?? "—" },
                { label: "Annualized Volatility", render: (r: any) => (r.hist_volatility_pct != null ? `${r.hist_volatility_pct}%` : "—") },
                { label: "Max Drawdown", render: (r: any) => (r.max_drawdown_pct != null ? `${r.max_drawdown_pct}%` : "—") },
                { label: "Sharpe / Sortino", render: (r: any) => `${r.sharpe_ratio ?? "—"} / ${r.sortino_ratio ?? "—"}` },
                { label: "Investment Mode", key: "investment_assessment" },
                { label: "Trading Mode", key: "trading_assessment" },
                { label: "Data Source", key: "data_source" },
              ].map((row) => (
                <tr key={row.label} className="hover:bg-slate-800/20">
                  <td className="px-4 py-2.5 font-medium text-slate-400">{row.label}</td>
                  {rows.map((r: any) => (
                    <td key={r.symbol} className="px-4 py-2.5 font-mono text-slate-200">
                      {row.render ? row.render(r) : r[row.key!] ?? "—"}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
