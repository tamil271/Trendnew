import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { freshnessBadgeClass, getRefreshIntervalMs } from "../lib/refreshConfig";
import { useAppStore } from "../store/useAppStore";

interface GlobalMarketsProps {
  mode: "overview" | "asset";
  assetClass?: string;
  title?: string;
}

const OVERVIEW_INDICES = ["^GSPC", "^NDX", "^NSEI", "^FTSE", "^N225"];

export function MarketsView({ mode, assetClass, title }: GlobalMarketsProps) {
  const { timezone, setSelectedSymbol, setActiveNav } = useAppStore();
  const [search, setSearch] = useState("");
  const [country, setCountry] = useState("");
  const [exchange, setExchange] = useState("");
  const [offset, setOffset] = useState(0);
  const limit = 20;

  const [syncing, setSyncing] = useState(false);
  const [syncMsg, setSyncMsg] = useState("");

  // Global Markets Overview parallel widgets
  const overviewQ = useQuery({
    queryKey: ["markets-overview", timezone],
    queryFn: () => apiFetch(`/markets/overview?timezone=${encodeURIComponent(timezone)}`),
    enabled: mode === "overview",
    refetchInterval: () => getRefreshIntervalMs("indices"),
  });

  const overviewIndicesQ = useQuery({
    queryKey: ["overview-indices-quotes"],
    queryFn: () =>
      apiFetch("/markets/quotes/batch", {
        method: "POST",
        body: JSON.stringify({ symbols: OVERVIEW_INDICES }),
      }),
    enabled: mode === "overview",
    refetchInterval: () => getRefreshIntervalMs("indices"),
  });

  const overviewNewsQ = useQuery({
    queryKey: ["overview-macro-news"],
    queryFn: () => apiFetch("/markets/news?category=macro"),
    enabled: mode === "overview",
    refetchInterval: () => getRefreshIntervalMs("news"),
  });

  const pulseQ = useQuery({
    queryKey: ["markets-pulse"],
    queryFn: () => apiFetch("/markets/pulse"),
    enabled: mode === "overview",
    refetchInterval: () => getRefreshIntervalMs("indices"),
  });

  // Asset Master Catalogue Query
  const instrumentsQ = useQuery({
    queryKey: ["instruments", assetClass, search, country, exchange, offset],
    queryFn: () => {
      const params = new URLSearchParams();
      params.set("paginated", "true");
      params.set("limit", String(limit));
      params.set("offset", String(offset));
      if (assetClass) params.set("asset_class", assetClass);
      if (search.trim()) params.set("q", search.trim());
      if (country.trim()) params.set("country", country.trim());
      if (exchange.trim()) params.set("exchange", exchange.trim());
      return apiFetch(`/markets/instruments?${params.toString()}`);
    },
    enabled: mode === "asset",
  });

  const list: any[] = instrumentsQ.data?.items || [];
  const visibleSymbols = list.map((i) => i.symbol);

  // Automatic Background Batch Quote Fetcher for visible page rows
  const batchQuotesQ = useQuery({
    queryKey: ["batch-quotes", assetClass, visibleSymbols.join(",")],
    queryFn: () =>
      apiFetch("/markets/quotes/batch", {
        method: "POST",
        body: JSON.stringify({ symbols: visibleSymbols }),
      }),
    enabled: mode === "asset" && visibleSymbols.length > 0,
    refetchInterval: () => getRefreshIntervalMs(assetClass),
  });

  async function handleProviderSync() {
    setSyncing(true);
    setSyncMsg("");
    try {
      if (search.trim()) {
        const res = await apiFetch(`/markets/assets/discover?q=${encodeURIComponent(search.trim())}`);
        setSyncMsg(`Yahoo Finance discovery: ${res.created || 0} created, ${res.updated || 0} updated.`);
      } else {
        const cat = assetClass || "all";
        const res = await apiFetch(`/markets/assets/sync?category=${encodeURIComponent(cat)}`, { method: "POST" });
        const summary = (res.results || [])
          .map((r: any) => `${r.provider}: +${r.created || 0}/${r.updated || 0} (${r.status})`)
          .join(" · ");
        setSyncMsg(summary || "Sync complete.");
      }
      setOffset(0);
      await instrumentsQ.refetch();
    } catch (err: any) {
      setSyncMsg(`Sync error: ${err.message}`);
    } finally {
      setSyncing(false);
    }
  }

  if (mode === "overview") {
    const exchanges = overviewQ.data?.exchanges || [];
    const idxQuotes = overviewIndicesQ.data?.quotes || {};
    const newsList = overviewNewsQ.data?.articles || [];

    return (
      <div className="space-y-5">
        <div>
          <h1 className="text-xl font-semibold">Global Market Overview</h1>
          <p className="text-xs text-slate-400">
            Auto-refreshing global indices, timezone-aware exchange sessions ({timezone}), and macro headlines.
          </p>
        </div>

        {/* Global Indices Strip */}
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5 text-xs">
          {OVERVIEW_INDICES.map((sym) => {
            const q = idxQuotes[sym];
            return (
              <button
                key={sym}
                onClick={() => {
                  setSelectedSymbol(sym);
                  setActiveNav("asset_intelligence");
                }}
                className="rounded-lg border border-slate-800 bg-slate-900/70 p-3 text-left hover:border-sky-500 transition"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono font-semibold text-sky-400">{sym}</span>
                  <span className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${freshnessBadgeClass(overviewIndicesQ.isFetching ? "UPDATING" : q?.freshness_status || "UNAVAILABLE")}`}>
                    {overviewIndicesQ.isFetching && !q ? "UPDATING" : q?.freshness_status || "UNAVAILABLE"}
                  </span>
                </div>
                <div className="mt-1 font-mono text-base font-bold">
                  {q?.available ? Number(q.price).toLocaleString() : overviewIndicesQ.isLoading ? "Loading..." : "Unavailable"}
                </div>
                <div className={`mt-0.5 font-mono text-[11px] ${(q?.change_pct || 0) >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
                  {q?.change_pct != null ? `${q.change_pct >= 0 ? "+" : ""}${q.change_pct}%` : "—"}
                </div>
              </button>
            );
          })}
        </div>

        {/* Exchange Sessions Table */}
        <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/60">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-950/60 text-slate-400">
              <tr>
                <th className="px-4 py-3">Exchange</th>
                <th className="px-4 py-3">Country / CCY</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Exchange Local Time</th>
                <th className="px-4 py-3">Next Open / Close (UTC)</th>
                <th className="px-4 py-3">Upcoming Holidays</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {exchanges.map((ex: any) => (
                <tr key={ex.exchange_code} className="hover:bg-slate-800/30">
                  <td className="px-4 py-3">
                    <div className="font-mono font-semibold text-white">{ex.exchange_code}</div>
                    <div className="text-[11px] text-slate-400">{ex.exchange_name}</div>
                  </td>
                  <td className="px-4 py-3">
                    {ex.country} ({ex.currency})
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded px-2 py-0.5 text-[11px] font-medium ${
                        ex.is_open ? "bg-emerald-500/15 text-emerald-400" : "bg-slate-800 text-slate-300"
                      }`}
                    >
                      {ex.status} · {ex.session_label}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-300">
                    {new Date(ex.exchange_local_time).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-400">
                    {ex.is_open
                      ? ex.next_close_utc
                        ? `Closes ${new Date(ex.next_close_utc).toLocaleTimeString()}`
                        : "24/7"
                      : ex.next_open_utc
                      ? `Opens ${new Date(ex.next_open_utc).toLocaleString()}`
                      : "24/7"}
                  </td>
                  <td className="px-4 py-3 text-[11px] text-slate-400">
                    {(ex.upcoming_holidays || []).length > 0
                      ? ex.upcoming_holidays.map((h: any) => `${h.date} (${h.name})`).join(", ")
                      : "None scheduled"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Market Pulse, Breadth & Movers */}
        {pulseQ.data && (
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-3 text-xs">
            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-2">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold">Market Pulse & Breadth</h2>
                <span className="rounded bg-sky-600/20 px-2 py-0.5 font-mono text-[10px] text-sky-300">
                  {pulseQ.data.condition}
                </span>
              </div>
              <p className="text-slate-300">{pulseQ.data.explanation}</p>
              <div className="grid grid-cols-3 gap-2 pt-1 font-mono text-[11px]">
                <div className="rounded bg-slate-950/70 p-2">
                  <div className="text-[10px] text-slate-400">Rising</div>
                  <div className="text-emerald-400 font-semibold">{pulseQ.data.breadth?.advancing ?? 0}</div>
                </div>
                <div className="rounded bg-slate-950/70 p-2">
                  <div className="text-[10px] text-slate-400">Falling</div>
                  <div className="text-rose-400 font-semibold">{pulseQ.data.breadth?.declining ?? 0}</div>
                </div>
                <div className="rounded bg-slate-950/70 p-2">
                  <div className="text-[10px] text-slate-400">Flat</div>
                  <div className="text-slate-300 font-semibold">{pulseQ.data.breadth?.unchanged ?? 0}</div>
                </div>
              </div>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-1.5">
              <h2 className="text-sm font-semibold text-emerald-400">Top Gainers</h2>
              {(pulseQ.data.top_gainers || []).length === 0 ? (
                <p className="text-slate-500">No positive movers recorded yet.</p>
              ) : (
                (pulseQ.data.top_gainers || []).map((m: any) => (
                  <button
                    key={m.symbol}
                    onClick={() => {
                      setSelectedSymbol(m.symbol);
                      setActiveNav("asset_intelligence");
                    }}
                    className="flex w-full items-center justify-between rounded px-2 py-1 hover:bg-slate-800/70 text-left"
                  >
                    <span className="font-mono font-semibold text-slate-200">{m.symbol}</span>
                    <span className="font-mono text-emerald-400">+{m.change_pct}%</span>
                  </button>
                ))
              )}
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-1.5">
              <h2 className="text-sm font-semibold text-rose-400">Top Losers</h2>
              {(pulseQ.data.top_losers || []).length === 0 ? (
                <p className="text-slate-500">No negative movers recorded yet.</p>
              ) : (
                (pulseQ.data.top_losers || []).map((m: any) => (
                  <button
                    key={m.symbol}
                    onClick={() => {
                      setSelectedSymbol(m.symbol);
                      setActiveNav("asset_intelligence");
                    }}
                    className="flex w-full items-center justify-between rounded px-2 py-1 hover:bg-slate-800/70 text-left"
                  >
                    <span className="font-mono font-semibold text-slate-200">{m.symbol}</span>
                    <span className="font-mono text-rose-400">{m.change_pct}%</span>
                  </button>
                ))
              )}
            </div>
          </div>
        )}

        {/* Parallel Macro News Widget */}
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">Macro & Markets Headlines</h2>
            <span className="text-[11px] text-slate-400">
              {overviewNewsQ.isFetching ? "Updating..." : overviewNewsQ.data?.fetched_at ? `Updated ${new Date(overviewNewsQ.data.fetched_at).toLocaleTimeString()}` : ""}
            </span>
          </div>
          {overviewNewsQ.isLoading ? (
            <p className="text-xs text-slate-400">Loading macro headlines...</p>
          ) : (
            <div className="grid grid-cols-1 gap-2 md:grid-cols-2 text-xs">
              {newsList.slice(0, 6).map((a: any, i: number) => (
                <a key={i} href={a.link} target="_blank" rel="noreferrer" className="rounded border border-slate-800/80 bg-slate-950/60 p-2.5 hover:border-sky-600 block">
                  <div className="font-medium text-sky-300">{a.title}</div>
                  <div className="mt-1 text-[10px] text-slate-400">{a.publisher} · {a.published_at ? new Date(a.published_at).toLocaleString() : ""}</div>
                </a>
              ))}
            </div>
          )}
        </div>
      </div>
    );
  }

  const total = instrumentsQ.data?.total || 0;
  const liveQuotes = batchQuotesQ.data?.quotes || {};

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">{title}</h1>
          <p className="text-xs text-slate-400">
            Verified Global Catalogue ({total} investments) · Live prices update automatically{" "}
            {batchQuotesQ.isFetching ? "(Updating...)" : batchQuotesQ.data?.fetched_at ? `(Last updated: ${new Date(batchQuotesQ.data.fetched_at).toLocaleTimeString()})` : ""}
          </p>
        </div>
        <button
          onClick={handleProviderSync}
          disabled={syncing}
          className="rounded bg-sky-600 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-sky-500 disabled:opacity-50"
        >
          {syncing ? "Updating..." : search.trim() ? `Find "${search.trim()}"` : "Refresh Live Prices"}
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-2 text-xs">
        <input
          type="text"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setOffset(0);
          }}
          placeholder="Search symbol, name, or ISIN..."
          className="w-full max-w-xs rounded border border-slate-700 bg-slate-900 px-3 py-1.5 text-white"
        />
        <input
          type="text"
          value={country}
          onChange={(e) => {
            setCountry(e.target.value);
            setOffset(0);
          }}
          placeholder="Filter country (e.g. India, United States)"
          className="w-48 rounded border border-slate-700 bg-slate-900 px-3 py-1.5 text-white"
        />
        <input
          type="text"
          value={exchange}
          onChange={(e) => {
            setExchange(e.target.value.toUpperCase());
            setOffset(0);
          }}
          placeholder="Exchange (NSE, NASDAQ...)"
          className="w-40 rounded border border-slate-700 bg-slate-900 px-3 py-1.5 font-mono text-white"
        />
      </div>

      {syncMsg && <div className="rounded border border-sky-800/60 bg-sky-950/30 p-2.5 text-xs text-sky-300">{syncMsg}</div>}

      {instrumentsQ.isLoading ? (
        <div className="p-6 text-center text-xs text-slate-400">Loading dynamic asset records...</div>
      ) : instrumentsQ.error ? (
        <div className="rounded border border-rose-800 bg-rose-950/40 p-3 text-xs text-rose-300">
          Failed to load assets: {(instrumentsQ.error as Error).message}
        </div>
      ) : list.length === 0 ? (
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-6 text-center text-xs text-slate-400">
          No matching assets in local Asset Master. Click <strong>Discover / Sync Live Assets</strong> above to fetch from providers.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/60">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-950/60 text-slate-400">
              <tr>
                <th className="px-4 py-3">Symbol</th>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Exchange</th>
                <th className="px-4 py-3">Price</th>
                <th className="px-4 py-3">24h / Day Chg</th>
                <th className="px-4 py-3">Last Updated & Source</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {list.map((inst: any) => {
                const live = liveQuotes[inst.symbol];
                const cached = inst.cached_quote;
                const price = live?.available ? live.price : cached?.price;
                const chg = live?.available ? live.change_pct : cached?.change_pct;
                const src = live?.data_source || cached?.data_source || inst.data_provider;
                const fresh = batchQuotesQ.isLoading && !cached ? "UPDATING" : live?.freshness_status || (cached ? "CACHED" : "UNAVAILABLE");

                return (
                  <tr key={inst.symbol} className="hover:bg-slate-800/30">
                    <td className="px-4 py-2.5 font-mono font-semibold text-sky-400">
                      <button
                        onClick={() => {
                          setSelectedSymbol(inst.symbol);
                          setActiveNav("asset_intelligence");
                        }}
                        className="hover:underline"
                      >
                        {inst.symbol}
                      </button>
                    </td>
                    <td className="px-4 py-2.5 text-slate-200">
                      <div>{inst.name}</div>
                      {inst.isin && <div className="font-mono text-[10px] text-slate-500">ISIN: {inst.isin}</div>}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-slate-300">
                      {inst.exchange} · {inst.quote_currency}
                    </td>
                    <td className="px-4 py-2.5 font-mono font-semibold text-white">
                      {price != null ? Number(price).toLocaleString() : batchQuotesQ.isLoading ? "..." : "Unavailable"}
                    </td>
                    <td className={`px-4 py-2.5 font-mono ${(chg || 0) >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
                      {chg != null ? `${chg >= 0 ? "+" : ""}${Number(chg).toFixed(2)}%` : "—"}
                    </td>
                    <td className="px-4 py-2.5">
                      <div className="flex items-center gap-1.5">
                        <span className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${freshnessBadgeClass(fresh)}`}>
                          {fresh}
                        </span>
                        <span className="text-[11px] text-slate-400">{src}</span>
                      </div>
                      <div className="font-mono text-[10px] text-slate-500">
                        {live?.fetched_at
                          ? new Date(live.fetched_at).toLocaleTimeString()
                          : cached?.fetched_at
                          ? new Date(cached.fetched_at).toLocaleTimeString()
                          : "—"}
                      </div>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <button
                        onClick={() => {
                          setSelectedSymbol(inst.symbol);
                          setActiveNav("asset_intelligence");
                        }}
                        className="rounded bg-sky-600/80 px-2.5 py-1 text-[11px] text-white hover:bg-sky-500"
                      >
                        View Insights
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Pagination */}
      {total > limit && (
        <div className="flex items-center justify-between text-xs text-slate-400">
          <span>
            Showing {offset + 1}–{Math.min(offset + limit, total)} of {total}
          </span>
          <div className="space-x-2">
            <button
              disabled={offset === 0}
              onClick={() => setOffset(Math.max(0, offset - limit))}
              className="rounded border border-slate-700 px-3 py-1 disabled:opacity-40"
            >
              Previous
            </button>
            <button
              disabled={offset + limit >= total}
              onClick={() => setOffset(offset + limit)}
              className="rounded border border-slate-700 px-3 py-1 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
