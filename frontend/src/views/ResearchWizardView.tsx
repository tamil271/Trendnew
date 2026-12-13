import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { useAppStore } from "../store/useAppStore";

interface Props {
  onRequireAuth: () => void;
}

export function ResearchWizardView({ onRequireAuth }: Props) {
  const { selectedSymbol, setSelectedSymbol, token, setActiveNav } = useAppStore();
  const [step, setStep] = useState(1);
  const [mode, setMode] = useState<"investment" | "trading">("investment");
  const [horizon, setHorizon] = useState("1 year");
  const [analysis, setAnalysis] = useState<any>(null);
  const [running, setRunning] = useState(false);
  const [noteSaved, setNoteSaved] = useState(false);
  const [error, setError] = useState("");

  const instrumentsQ = useQuery({
    queryKey: ["wizard-instruments"],
    queryFn: () => apiFetch("/markets/instruments?limit=50"),
  });

  async function runGuidedAnalysis() {
    setError("");
    setRunning(true);
    try {
      const intel = await apiFetch(`/assets/${encodeURIComponent(selectedSymbol)}/intelligence?timeframe=${mode === "investment" ? "1d" : "1h"}`);
      setAnalysis(intel);
      setStep(3);
    } catch (err: any) {
      setError(err.message || "Failed to retrieve evidence");
    } finally {
      setRunning(false);
    }
  }

  async function saveToJournal() {
    if (!token) {
      onRequireAuth();
      return;
    }
    const dec = mode === "investment" ? analysis?.decision_intelligence?.investment_mode : analysis?.decision_intelligence?.trading_mode;
    await apiFetch("/research/notes", {
      method: "POST",
      body: JSON.stringify({
        title: `Guided Research: ${selectedSymbol} (${mode.toUpperCase()} · ${horizon})`,
        symbol: selectedSymbol,
        content_md: `Assessment: ${dec?.classification}\nReasons:\n- ${(dec?.reasons || []).join("\n- ")}\n\nData Source: ${analysis?.header?.quote?.data_source}`,
        tags: [mode, "guided-wizard"],
      }),
    });
    setNoteSaved(true);
  }

  const dec = mode === "investment" ? analysis?.decision_intelligence?.investment_mode : analysis?.decision_intelligence?.trading_mode;

  return (
    <div className="max-w-3xl space-y-5">
      <div>
        <h1 className="text-xl font-semibold">Guided Research Wizard</h1>
        <p className="text-xs text-slate-400">Step-by-step evidence-based workflow without collecting unnecessary personal financial details.</p>
      </div>

      {/* Stepper */}
      <div className="flex items-center gap-2 text-xs">
        {[1, 2, 3].map((s) => (
          <button
            key={s}
            onClick={() => (s <= step || analysis ? setStep(s) : null)}
            className={`rounded-full px-3 py-1 font-mono ${step === s ? "bg-sky-600 text-white" : "bg-slate-800 text-slate-400"}`}
          >
            Step {s}: {s === 1 ? "Select Asset" : s === 2 ? "Mode & Horizon" : "Evidence & Save"}
          </button>
        ))}
      </div>

      {error && <div className="rounded border border-rose-800 bg-rose-950/40 p-3 text-xs text-rose-300">{error}</div>}

      {step === 1 && (
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-5 space-y-4 text-xs">
          <label className="block font-semibold text-sm">1. Choose a Financial Instrument</label>
          <select
            value={selectedSymbol}
            onChange={(e) => setSelectedSymbol(e.target.value)}
            className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-white"
          >
            {(instrumentsQ.data || []).map((i: any) => (
              <option key={i.symbol} value={i.symbol}>
                {i.symbol} — {i.name} ({i.asset_class})
              </option>
            ))}
          </select>
          <button onClick={() => setStep(2)} className="rounded bg-sky-600 px-4 py-2 font-medium text-white">
            Next: Choose Research Mode →
          </button>
        </div>
      )}

      {step === 2 && (
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-5 space-y-4 text-xs">
          <div className="font-semibold text-sm">2. Select Research Mode & Horizon for {selectedSymbol}</div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <button
              onClick={() => {
                setMode("investment");
                setHorizon("1 year");
              }}
              className={`rounded-lg border p-3.5 text-left ${mode === "investment" ? "border-sky-500 bg-sky-950/30" : "border-slate-800 bg-slate-950/50"}`}
            >
              <div className="font-semibold text-sky-300">Investment Mode</div>
              <p className="mt-1 text-slate-400">Long-term trend, drawdown, Sharpe, valuation & structural risks.</p>
            </button>
            <button
              onClick={() => {
                setMode("trading");
                setHorizon("Swing (1-4 weeks)");
              }}
              className={`rounded-lg border p-3.5 text-left ${mode === "trading" ? "border-sky-500 bg-sky-950/30" : "border-slate-800 bg-slate-950/50"}`}
            >
              <div className="font-semibold text-sky-300">Trading Mode</div>
              <p className="mt-1 text-slate-400">Short-term market structure, momentum, ATR stops & risk/reward.</p>
            </button>
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Research Horizon</label>
            <select value={horizon} onChange={(e) => setHorizon(e.target.value)} className="rounded border border-slate-700 bg-slate-950 px-3 py-1.5 text-white">
              {(mode === "investment" ? ["6 months", "1 year", "3 years", "5 years"] : ["Intraday", "Swing (1-4 weeks)", "Position (1-3 months)"]).map((h) => (
                <option key={h} value={h}>{h}</option>
              ))}
            </select>
          </div>
          <div className="flex gap-2">
            <button onClick={() => setStep(1)} className="rounded border border-slate-700 px-3 py-1.5">← Back</button>
            <button onClick={runGuidedAnalysis} disabled={running} className="rounded bg-sky-600 px-4 py-1.5 font-medium text-white disabled:opacity-50">
              {running ? "Evaluating Evidence..." : "Run Deterministic Analysis →"}
            </button>
          </div>
        </div>
      )}

      {step === 3 && analysis && (
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-5 space-y-4 text-xs">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm font-semibold">{analysis.header.name} ({selectedSymbol})</div>
              <div className="text-slate-400">Mode: {mode.toUpperCase()} · Horizon: {horizon} · Source: {analysis.header.quote?.data_source}</div>
            </div>
            <span className="rounded bg-sky-500/20 px-3 py-1 font-mono font-bold text-sky-300">{dec?.classification}</span>
          </div>

          <div className="rounded border border-slate-800 bg-slate-950/60 p-3 space-y-1">
            <div className="font-semibold text-slate-300">Supporting & Analytical Evidence</div>
            <ul className="list-disc pl-4 space-y-1 text-slate-300">
              {(dec?.reasons || []).map((r: string, i: number) => <li key={i}>{r}</li>)}
            </ul>
          </div>

          <div className="flex flex-wrap gap-2">
            <button onClick={saveToJournal} className="rounded bg-emerald-600 px-4 py-1.5 font-medium text-white">
              {noteSaved ? "Saved to Research Journal ✓" : "Save to Research Journal"}
            </button>
            <button onClick={() => setActiveNav("asset_intelligence")} className="rounded border border-slate-700 bg-slate-800 px-3 py-1.5 text-slate-200">
              Open Full Asset Intelligence
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
