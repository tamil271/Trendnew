import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { useAppStore } from "../store/useAppStore";
import { CandlestickChart } from "../components/CandlestickChart";

interface Props {
  onRequireAuth: () => void;
}

export function AIAnalysisView({ onRequireAuth }: Props) {
  const { selectedSymbol, setSelectedSymbol, timeframe, setTimeframe, theme, token } = useAppStore();
  const [depth, setDepth] = useState("standard");
  const [reportData, setReportData] = useState<any>(null);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);

  // Position size calculator state
  const [acctSize, setAcctSize] = useState("10000");
  const [riskPct, setRiskPct] = useState("1");
  const [entryPrice, setEntryPrice] = useState("100");
  const [stopPrice, setStopPrice] = useState("95");
  const [posResult, setPosResult] = useState<any>(null);

  const instrumentsQ = useQuery({
    queryKey: ["all-instruments"],
    queryFn: () => apiFetch("/markets/instruments"),
  });

  const candlesQ = useQuery({
    queryKey: ["candles", selectedSymbol, timeframe],
    queryFn: () => apiFetch(`/markets/instruments/${encodeURIComponent(selectedSymbol)}/candles?timeframe=${timeframe}`),
  });

  const historyQ = useQuery({
    queryKey: ["analysis-history", token],
    queryFn: () => apiFetch("/analysis/history"),
    enabled: Boolean(token),
  });

  async function handleRunAnalysis() {
    if (!token) {
      onRequireAuth();
      return;
    }
    setError("");
    setRunning(true);
    try {
      const res = await apiFetch("/analysis/run", {
        method: "POST",
        body: JSON.stringify({ symbol: selectedSymbol, timeframe, depth }),
      });
      setReportData(res);
      historyQ.refetch();
    } catch (err: any) {
      setError(err.message || "Analysis failed");
    } finally {
      setRunning(false);
    }
  }

  async function handleChartUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!token) {
      onRequireAuth();
      return;
    }
    setError("");
    setRunning(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("symbol", selectedSymbol);
      fd.append("timeframe", timeframe);
      const res = await apiFetch("/analysis/upload-chart", { method: "POST", body: fd });
      setReportData(res);
      historyQ.refetch();
    } catch (err: any) {
      setError(err.message || "Chart upload failed");
    } finally {
      setRunning(false);
    }
  }

  async function handlePositionCalc(e: React.FormEvent) {
    e.preventDefault();
    const res = await apiFetch("/analysis/position-size", {
      method: "POST",
      body: JSON.stringify({
        account_size: Number(acctSize),
        risk_pct: Number(riskPct),
        entry_price: Number(entryPrice),
        stop_price: Number(stopPrice),
      }),
    });
    setPosResult(res);
  }

  const report = reportData?.report;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">AI Market Intelligence Engine</h1>
          <p className="text-xs text-slate-400">
            Deterministic structure, smart money, momentum, volatility & risk engine with 19-section evidence-backed reports.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={selectedSymbol}
            onChange={(e) => setSelectedSymbol(e.target.value)}
            className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs font-mono text-white"
          >
            {(instrumentsQ.data || []).map((inst: any) => (
              <option key={inst.symbol} value={inst.symbol}>
                {inst.symbol} — {inst.name}
              </option>
            ))}
          </select>
          <select
            value={timeframe}
            onChange={(e) => setTimeframe(e.target.value)}
            className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs font-mono text-white"
          >
            {["15m", "1h", "4h", "1d"].map((tf) => (
              <option key={tf} value={tf}>
                {tf}
              </option>
            ))}
          </select>
          <select
            value={depth}
            onChange={(e) => setDepth(e.target.value)}
            className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-white"
          >
            <option value="standard">Standard Depth</option>
            <option value="deep">Deep Multi-Factor</option>
          </select>
          <button
            onClick={handleRunAnalysis}
            disabled={running}
            className="rounded bg-sky-600 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-sky-500 disabled:opacity-50"
          >
            {running ? "Analyzing..." : "Run AI Analysis"}
          </button>
          <label className="cursor-pointer rounded border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs text-slate-200 hover:bg-slate-700">
            Upload Chart PNG/JPG
            <input type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={handleChartUpload} />
          </label>
        </div>
      </div>

      {error && <div className="rounded border border-rose-800 bg-rose-950/40 p-3 text-xs text-rose-300">{error}</div>}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-lg border border-slate-800 bg-slate-900/60 p-4">
          <CandlestickChart candles={candlesQ.data?.candles || []} theme={theme} height={320} />
        </div>

        {/* Risk & Position Sizing Calculator */}
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4">
          <h2 className="mb-3 text-sm font-semibold">Risk & Position Size Calculator</h2>
          <form onSubmit={handlePositionCalc} className="space-y-2.5 text-xs">
            <div>
              <label className="text-slate-400">Account Size ($)</label>
              <input value={acctSize} onChange={(e) => setAcctSize(e.target.value)} type="number" className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono" />
            </div>
            <div>
              <label className="text-slate-400">Risk per Trade (%)</label>
              <input value={riskPct} onChange={(e) => setRiskPct(e.target.value)} type="number" step="0.1" className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono" />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="text-slate-400">Entry</label>
                <input value={entryPrice} onChange={(e) => setEntryPrice(e.target.value)} type="number" step="0.01" className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono" />
              </div>
              <div>
                <label className="text-slate-400">Invalidation Stop</label>
                <input value={stopPrice} onChange={(e) => setStopPrice(e.target.value)} type="number" step="0.01" className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono" />
              </div>
            </div>
            <button type="submit" className="w-full rounded bg-slate-800 py-1.5 font-medium hover:bg-slate-700">
              Calculate Position Size
            </button>
          </form>
          {posResult && (
            <div className="mt-3 rounded border border-slate-800 bg-slate-950/70 p-2.5 text-xs font-mono space-y-1">
              <div>Risk Amount: ${posResult.risk_amount}</div>
              <div>Stop Distance: {posResult.stop_distance}</div>
              <div className="text-sky-400">Max Units: {posResult.units}</div>
            </div>
          )}
        </div>
      </div>

      {/* 19-Section Structured Report */}
      {report && (
        <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
            <div>
              <h2 className="text-base font-semibold">19-Section Evidence-Backed Analysis Report</h2>
              <p className="text-xs text-slate-400">
                {report["1_instrument_information"]?.symbol} · {report["5_selected_timeframe"]} · Source:{" "}
                {report["4_data_source_and_freshness"]?.data_source}
              </p>
            </div>
            <span className="rounded bg-sky-500/20 px-3 py-1 font-mono text-xs font-semibold text-sky-300">
              Bias: {reportData.overall_bias}
            </span>
          </div>

          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3 text-xs">
            {Object.entries(report).map(([key, val]) => (
              <div key={key} className="rounded border border-slate-800/80 bg-slate-950/60 p-3.5">
                <div className="mb-2 font-mono text-[11px] font-semibold uppercase tracking-wide text-sky-400">
                  {key.replace(/^\d+_/, "").replace(/_/g, " ")}
                </div>
                {typeof val === "string" || typeof val === "number" ? (
                  <p className="leading-relaxed text-slate-200">{String(val)}</p>
                ) : Array.isArray(val) ? (
                  val.length === 0 ? (
                    <p className="text-slate-500">None detected</p>
                  ) : (
                    <ul className="space-y-1 text-slate-200 list-disc pl-4">
                      {val.map((item, idx) => (
                        <li key={idx}>{typeof item === "object" ? JSON.stringify(item) : String(item)}</li>
                      ))}
                    </ul>
                  )
                ) : val && typeof val === "object" ? (
                  <div className="space-y-1.5">
                    {Object.entries(val as Record<string, any>).map(([subK, subV]) => (
                      <div key={subK} className="flex items-start justify-between gap-2 border-b border-slate-800/50 pb-1 last:border-none">
                        <span className="text-slate-400 capitalize">{subK.replace(/_/g, " ")}</span>
                        <span className="font-mono text-right text-slate-200 max-w-[60%] break-words">
                          {subV === null || subV === undefined
                            ? "—"
                            : Array.isArray(subV)
                            ? subV.length === 0
                              ? "None"
                              : subV.map((x) => (typeof x === "object" ? JSON.stringify(x) : String(x))).join(", ")
                            : typeof subV === "object"
                            ? Object.entries(subV)
                                .map(([k2, v2]) => `${k2}: ${v2 ?? "—"}`)
                                .join(" · ")
                            : String(subV)}
                        </span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-slate-500">—</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Analysis History */}
      {historyQ.data && historyQ.data.length > 0 && (
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4">
          <h3 className="mb-2 text-sm font-semibold">Saved Analysis History</h3>
          <div className="space-y-1.5 text-xs">
            {historyQ.data.slice(0, 8).map((item: any) => (
              <div key={item.id} className="flex items-center justify-between rounded border border-slate-800/70 bg-slate-950/50 px-3 py-2">
                <span className="font-mono">
                  {item.symbol} ({item.timeframe}) · {item.data_source}
                </span>
                <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-sky-300">{item.overall_bias}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
