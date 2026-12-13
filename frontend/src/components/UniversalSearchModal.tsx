import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search, X } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAppStore } from "../store/useAppStore";

interface Props {
  open: boolean;
  onClose: () => void;
}

export function UniversalSearchModal({ open, onClose }: Props) {
  const { setSelectedSymbol, setActiveNav, recentSymbols } = useAppStore();
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape" && open) onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const searchQ = useQuery({
    queryKey: ["universal-search", query, category],
    queryFn: () => {
      const params = new URLSearchParams({ paginated: "true", limit: "15" });
      if (query.trim()) params.set("q", query.trim());
      if (category) params.set("asset_class", category);
      return apiFetch(`/markets/instruments?${params.toString()}`);
    },
    enabled: open,
  });

  if (!open) return null;

  const items = searchQ.data?.items || [];

  function selectAsset(sym: string) {
    setSelectedSymbol(sym);
    setActiveNav("asset_intelligence");
    onClose();
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Universal Asset Search"
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/75 p-4 pt-16"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl rounded-xl border border-slate-700 bg-slate-900 shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 border-b border-slate-800 px-4 py-3">
          <Search className="h-4 w-4 text-slate-400" />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search symbol, company, ETF, ISIN, FIGI, CUSIP..."
            className="flex-1 bg-transparent text-sm text-white outline-none placeholder:text-slate-500"
          />
          <button onClick={onClose} aria-label="Close search" className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex flex-wrap gap-1.5 border-b border-slate-800 bg-slate-950/50 px-4 py-2 text-[11px]">
          {["", "equities", "etfs", "bonds", "crypto", "forex", "commodities", "indices"].map((cat) => (
            <button
              key={cat || "all"}
              onClick={() => setCategory(cat)}
              className={`rounded px-2.5 py-0.5 capitalize ${category === cat ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-300"}`}
            >
              {cat || "All Assets"}
            </button>
          ))}
        </div>

        {!query.trim() && recentSymbols.length > 0 && (
          <div className="border-b border-slate-800 px-4 py-2 text-xs">
            <span className="mr-2 text-slate-400">Recent:</span>
            {recentSymbols.map((sym) => (
              <button
                key={sym}
                onClick={() => selectAsset(sym)}
                className="mr-1.5 rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-sky-300 hover:bg-slate-700"
              >
                {sym}
              </button>
            ))}
          </div>
        )}

        <div className="max-h-80 overflow-y-auto divide-y divide-slate-800/70">
          {searchQ.isLoading ? (
            <div className="p-6 text-center text-xs text-slate-400">Searching global Asset Master...</div>
          ) : items.length === 0 ? (
            <div className="p-6 text-center text-xs text-slate-400">No matching instruments found.</div>
          ) : (
            items.map((inst: any) => (
              <button
                key={inst.symbol}
                onClick={() => selectAsset(inst.symbol)}
                className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs hover:bg-slate-800/60"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono font-semibold text-sky-400">{inst.symbol}</span>
                    <span className="text-slate-200">{inst.name}</span>
                  </div>
                  <div className="mt-0.5 text-[10px] text-slate-500">
                    {inst.isin ? `ISIN: ${inst.isin} · ` : ""}
                    {inst.provider_id ? `ID: ${inst.provider_id} · ` : ""}
                    Source: {inst.data_provider}
                  </div>
                </div>
                <div className="text-right font-mono text-[11px] text-slate-400">
                  <div>{inst.exchange} · {inst.quote_currency}</div>
                  <div className="capitalize text-slate-500">{inst.asset_class}</div>
                </div>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
