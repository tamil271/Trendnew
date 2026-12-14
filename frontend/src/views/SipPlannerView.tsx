import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  Calculator,
  CheckCircle2,
  Compass,
  Layers,
  PieChart,
  Plus,
  Save,
  Search,
  ShieldCheck,
  Sparkles,
  Target,
  Trash2,
} from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAppStore } from "../store/useAppStore";

type PlannerTab = "calculator" | "goals" | "risk" | "portfolio" | "saved";

interface AllocationRow {
  symbol: string;
  name?: string;
  asset_class_code: string;
  weight_pct: number;
  expense_ratio_pct?: number;
  currency?: string;
}

export function SipPlannerView() {
  const { experienceMode, token, setSelectedSymbol, setActiveNav } = useAppStore();
  const [tab, setTab] = useState<PlannerTab>("calculator");

  // 1. SIP / Step-Up / Lumpsum Calculator state
  const [currency, setCurrency] = useState("USD");
  const [monthlySip, setMonthlySip] = useState(500);
  const [lumpsum, setLumpsum] = useState(5000);
  const [horizonYears, setHorizonYears] = useState(10);
  const [annualReturn, setAnnualReturn] = useState(10.5);
  const [stepUpPct, setStepUpPct] = useState(10);
  const [inflationPct, setInflationPct] = useState(5.0);
  const [expenseRatioPct, setExpenseRatioPct] = useState(0.2);
  const [txCostPct, setTxCostPct] = useState(0.05);
  const [timing, setTiming] = useState<"start" | "end">("start");
  const [projection, setProjection] = useState<any>(null);
  const [calcLoading, setCalcLoading] = useState(false);

  // 2. Goal Planner state
  const [goalName, setGoalName] = useState("Financial Independence / Retirement");
  const [goalTarget, setGoalTarget] = useState(250000);
  const [goalHorizon, setGoalHorizon] = useState(15);
  const [goalAdjustInflation, setGoalAdjustInflation] = useState(true);
  const [goalResult, setGoalResult] = useState<any>(null);
  const [goalMsg, setGoalMsg] = useState("");

  // 3. Risk Profiler state
  const [riskTolerance, setRiskTolerance] = useState(6);
  const [incomeStability, setIncomeStability] = useState<"stable" | "moderate" | "variable">("stable");
  const [emergencyMonths, setEmergencyMonths] = useState(6);
  const [liquidityNeed, setLiquidityNeed] = useState<"low" | "medium" | "high">("low");
  const [riskResult, setRiskResult] = useState<any>(null);

  // 4. Portfolio Builder & Overlap Analyzer state
  const [planName, setPlanName] = useState("Global Core SIP Plan");
  const [planningMode, setPlanningMode] = useState<"hybrid" | "ai_assisted" | "manual">("hybrid");
  const [allocations, setAllocations] = useState<AllocationRow[]>([]);
  const [instQuery, setInstQuery] = useState("");
  const [instAssetClass, setInstAssetClass] = useState("");
  const [analysis, setAnalysis] = useState<any>(null);
  const [aiExplanation, setAiExplanation] = useState<string>("");
  const [saveMsg, setSaveMsg] = useState<string>("");
  const [analyzing, setAnalyzing] = useState(false);

  const catalogQ = useQuery({
    queryKey: ["sip-catalog", instQuery, instAssetClass],
    queryFn: () =>
      apiFetch(
        `/sip-planning/instruments?q=${encodeURIComponent(instQuery)}&asset_class=${encodeURIComponent(instAssetClass)}&limit=24`
      ),
    enabled: tab === "portfolio",
  });

  const savedPlansQ = useQuery({
    queryKey: ["sip-saved-plans", token],
    queryFn: () => apiFetch("/sip-planning/plans"),
    enabled: Boolean(token) && tab === "saved",
  });

  async function runCalculation() {
    setCalcLoading(true);
    try {
      const res = await apiFetch("/sip-planning/calculate", {
        method: "POST",
        body: JSON.stringify({
          monthly_sip: monthlySip,
          lumpsum,
          horizon_years: horizonYears,
          annual_return_pct: annualReturn,
          annual_step_up_pct: stepUpPct,
          inflation_rate_pct: inflationPct,
          expense_ratio_pct: expenseRatioPct,
          transaction_cost_pct: txCostPct,
          contribution_timing: timing,
          currency,
        }),
      });
      setProjection(res);
    } finally {
      setCalcLoading(false);
    }
  }

  async function solveGoal() {
    setGoalMsg("");
    const res = await apiFetch("/sip-planning/goal-required-sip", {
      method: "POST",
      body: JSON.stringify({
        target_amount: goalTarget,
        horizon_years: goalHorizon,
        annual_return_pct: annualReturn,
        annual_step_up_pct: stepUpPct,
        lumpsum,
        inflation_rate_pct: inflationPct,
        adjust_target_for_inflation: goalAdjustInflation,
        expense_ratio_pct: expenseRatioPct,
        transaction_cost_pct: txCostPct,
      }),
    });
    setGoalResult(res);
  }

  async function saveGoal() {
    if (!token) {
      setGoalMsg("Please Sign In (top right) to save financial goals.");
      return;
    }
    try {
      await apiFetch("/sip-planning/goals", {
        method: "POST",
        body: JSON.stringify({
          name: goalName,
          goal_type: "retirement",
          target_amount: goalTarget,
          currency,
          horizon_years: goalHorizon,
          inflation_rate_pct: inflationPct,
          priority: "high",
        }),
      });
      setGoalMsg("Goal saved to your TrendNew account.");
    } catch (err: any) {
      setGoalMsg(err?.message || "Failed to save goal.");
    }
  }

  async function runRiskProfiling() {
    const endpoint = token ? "/sip-planning/risk-assessment" : "/sip-planning/risk-assessment/preview";
    const res = await apiFetch(endpoint, {
      method: "POST",
      body: JSON.stringify({
        horizon_years: horizonYears,
        risk_tolerance_score: riskTolerance,
        income_stability: incomeStability,
        emergency_fund_months: emergencyMonths,
        liquidity_need: liquidityNeed,
        investment_experience: experienceMode === "pro" ? "advanced" : "beginner",
      }),
    });
    setRiskResult(res);
    if (res.estimated_portfolio_return_pct) {
      setAnnualReturn(res.estimated_portfolio_return_pct);
    }
    if (Array.isArray(res.suggested_instruments) && res.suggested_instruments.length > 0 && allocations.length === 0) {
      setAllocations(
        res.suggested_instruments.map((s: any) => ({
          symbol: s.symbol,
          name: s.name,
          asset_class_code: s.asset_class_code,
          weight_pct: s.weight_pct,
          currency: s.currency,
        }))
      );
    }
  }

  function applySuggestedInstruments() {
    if (!riskResult?.suggested_instruments) return;
    setAllocations(
      riskResult.suggested_instruments.map((s: any) => ({
        symbol: s.symbol,
        name: s.name,
        asset_class_code: s.asset_class_code,
        weight_pct: s.weight_pct,
        currency: s.currency,
      }))
    );
    setTab("portfolio");
  }

  function addInstrumentToPortfolio(item: any) {
    if (allocations.some((a) => a.symbol === item.symbol)) return;
    const remaining = Math.max(5, Math.round((100 - allocations.reduce((s, a) => s + a.weight_pct, 0)) * 10) / 10);
    setAllocations((prev) => [
      ...prev,
      {
        symbol: item.symbol,
        name: item.name,
        asset_class_code: item.asset_class,
        weight_pct: remaining,
        expense_ratio_pct: item.expense_ratio_pct ?? 0.2,
        currency: item.currency,
      },
    ]);
  }

  async function analyzePortfolio() {
    if (allocations.length === 0) return;
    setAnalyzing(true);
    setSaveMsg("");
    try {
      const res = await apiFetch("/sip-planning/portfolio/analyze", {
        method: "POST",
        body: JSON.stringify({
          base_currency: currency,
          allocations,
        }),
      });
      setAnalysis(res);

      // Ensure projection exists & generate grounded AI explanation
      const proj =
        projection ||
        (await apiFetch("/sip-planning/calculate", {
          method: "POST",
          body: JSON.stringify({
            monthly_sip: monthlySip,
            lumpsum,
            horizon_years: horizonYears,
            annual_return_pct: annualReturn,
            annual_step_up_pct: stepUpPct,
            inflation_rate_pct: inflationPct,
            expense_ratio_pct: res.weighted_expense_ratio_pct ?? expenseRatioPct,
            transaction_cost_pct: txCostPct,
            contribution_timing: timing,
            currency,
          }),
        }));
      if (!projection) setProjection(proj);

      const expl = await apiFetch("/sip-planning/explain", {
        method: "POST",
        body: JSON.stringify({
          mode: experienceMode,
          risk_profile: riskResult?.risk_profile || "Custom",
          base_currency: currency,
          projection: proj,
          portfolio_analysis: res,
        }),
      });
      setAiExplanation(expl.summary_text || "");
    } finally {
      setAnalyzing(false);
    }
  }

  async function savePlan() {
    if (!token) {
      setSaveMsg("Please Sign In (top right) to save your Investment Plan.");
      return;
    }
    if (allocations.length === 0) {
      setSaveMsg("Add at least one instrument from the TrendNew catalogue first.");
      return;
    }
    setSaveMsg("");
    try {
      await apiFetch("/sip-planning/plans", {
        method: "POST",
        body: JSON.stringify({
          name: planName,
          planning_mode: planningMode,
          risk_assessment_id: riskResult?.id ?? null,
          base_currency: currency,
          monthly_sip_amount: monthlySip,
          lumpsum_amount: lumpsum,
          annual_step_up_pct: stepUpPct,
          horizon_years: horizonYears,
          expected_return_pct: annualReturn,
          inflation_rate_pct: inflationPct,
          expense_ratio_pct: analysis?.weighted_expense_ratio_pct ?? expenseRatioPct,
          transaction_cost_pct: txCostPct,
          contribution_timing: timing,
          allocations,
          mode: experienceMode,
        }),
      });
      setSaveMsg("Investment plan saved with calculation & portfolio snapshots.");
      setTab("saved");
    } catch (err: any) {
      setSaveMsg(err?.message || "Failed to save plan.");
    }
  }

  async function deletePlan(id: number) {
    await apiFetch(`/sip-planning/plans/${id}`, { method: "DELETE" });
    savedPlansQ.refetch();
  }

  const totalWeight = Math.round(allocations.reduce((s, a) => s + Number(a.weight_pct || 0), 0) * 100) / 100;

  const tabs: { id: PlannerTab; label: string; icon: any }[] = [
    { id: "calculator", label: "SIP & Step-Up Calculator", icon: Calculator },
    { id: "goals", label: "Goal & Retirement", icon: Target },
    { id: "risk", label: "Risk & AI Allocation", icon: ShieldCheck },
    { id: "portfolio", label: "Portfolio & Overlap", icon: PieChart },
    { id: "saved", label: "Saved Plans & Tracker", icon: Layers },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Global Smart SIP & Portfolio Intelligence</h1>
          <p className="text-xs text-slate-400">
            Deterministic SIP, Step-Up, XIRR, risk-scored allocation, and real TrendNew catalogue portfolio analytics.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            aria-label="Plan base currency"
            className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-100"
          >
            <option value="USD">USD</option>
            <option value="INR">INR</option>
            <option value="EUR">EUR</option>
            <option value="GBP">GBP</option>
            <option value="JPY">JPY</option>
          </select>
        </div>
      </div>

      {/* Sub-navigation */}
      <div className="flex flex-wrap gap-1.5 border-b border-slate-800 pb-2">
        {tabs.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
              tab === id
                ? "bg-sky-600/20 text-sky-300 border border-sky-500/40"
                : "text-slate-400 hover:bg-slate-800/70 hover:text-slate-100"
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
            <span>{label}</span>
          </button>
        ))}
      </div>

      {/* TAB 1: SIP & STEP-UP CALCULATOR */}
      {tab === "calculator" && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3 text-xs">
            <div className="text-sm font-semibold text-sky-300">SIP, Step-Up & Lumpsum Inputs</div>
            <div className="grid grid-cols-2 gap-2.5">
              <label className="space-y-1">
                <span className="text-slate-400">Monthly SIP ({currency})</span>
                <input
                  type="number"
                  min={0}
                  value={monthlySip}
                  onChange={(e) => setMonthlySip(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Initial Lumpsum ({currency})</span>
                <input
                  type="number"
                  min={0}
                  value={lumpsum}
                  onChange={(e) => setLumpsum(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Horizon (Years)</span>
                <input
                  type="number"
                  min={1}
                  max={60}
                  value={horizonYears}
                  onChange={(e) => setHorizonYears(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Expected Return (%/yr)</span>
                <input
                  type="number"
                  step="0.5"
                  value={annualReturn}
                  onChange={(e) => setAnnualReturn(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Annual Step-Up (%)</span>
                <input
                  type="number"
                  min={0}
                  max={50}
                  value={stepUpPct}
                  onChange={(e) => setStepUpPct(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Inflation (%/yr)</span>
                <input
                  type="number"
                  min={0}
                  step="0.5"
                  value={inflationPct}
                  onChange={(e) => setInflationPct(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Annual Fund Fee (%)</span>
                <input
                  type="number"
                  min={0}
                  step="0.05"
                  value={expenseRatioPct}
                  onChange={(e) => setExpenseRatioPct(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Trading Fee (%)</span>
                <input
                  type="number"
                  min={0}
                  step="0.05"
                  value={txCostPct}
                  onChange={(e) => setTxCostPct(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
            </div>
            <label className="block space-y-1">
              <span className="text-slate-400">When Do You Invest Each Month?</span>
              <select
                value={timing}
                onChange={(e) => setTiming(e.target.value as "start" | "end")}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
              >
                <option value="start">Start of Month</option>
                <option value="end">End of Month</option>
              </select>
            </label>
            <button
              onClick={runCalculation}
              disabled={calcLoading}
              className="w-full rounded bg-sky-600 px-3 py-2 font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
            >
              {calcLoading ? "Calculating..." : "Calculate Estimated Growth"}
            </button>
          </div>

          <div className="lg:col-span-2 rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-4 text-xs">
            {!projection ? (
              <div className="flex h-full min-h-[240px] flex-col items-center justify-center text-slate-400 gap-2">
                <Calculator className="h-8 w-8 text-sky-400/70" />
                <p>Click "Calculate Deterministic Projection" to model SIP, Step-Up, inflation & fee drag.</p>
              </div>
            ) : (
              <>
                <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
                  <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-[10px] text-slate-400">Total Invested</div>
                    <div className="mt-0.5 font-mono text-sm font-semibold text-slate-100">
                      {projection.summary.total_invested.toLocaleString()} {projection.currency}
                    </div>
                  </div>
                  <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-[10px] text-slate-400">Projected Corpus</div>
                    <div className="mt-0.5 font-mono text-sm font-semibold text-emerald-400">
                      {projection.summary.projected_value.toLocaleString()} {projection.currency}
                    </div>
                  </div>
                  <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-[10px] text-slate-400">Inflation-Adjusted</div>
                    <div className="mt-0.5 font-mono text-sm font-semibold text-sky-300">
                      {projection.summary.inflation_adjusted_corpus.toLocaleString()} {projection.currency}
                    </div>
                  </div>
                  <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-[10px] text-slate-400">Fee + Tx Drag</div>
                    <div className="mt-0.5 font-mono text-sm font-semibold text-amber-300">
                      -{projection.summary.total_fee_drag.toLocaleString()} {projection.currency}
                    </div>
                  </div>
                </div>

                {/* Scenarios */}
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                  {(["conservative", "base", "optimistic"] as const).map((sc) => {
                    const s = projection.scenarios[sc];
                    return (
                      <div key={sc} className="rounded border border-slate-800 bg-slate-950/50 p-2.5">
                        <div className="flex items-center justify-between">
                          <span className="uppercase font-semibold text-[10px] text-slate-400">{sc}</span>
                          <span className="font-mono text-[10px] text-sky-400">{s.assumed_return_pct}% p.a.</span>
                        </div>
                        <div className="mt-1 font-mono text-xs font-semibold text-slate-100">
                          {s.projected_value.toLocaleString()} {projection.currency}
                        </div>
                        <div className="text-[10px] text-slate-400">
                          Real: {s.inflation_adjusted_value.toLocaleString()} {projection.currency}
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Yearly Schedule */}
                <div className="max-h-56 overflow-y-auto rounded border border-slate-800">
                  <table className="w-full text-left text-[11px]">
                    <thead className="sticky top-0 bg-slate-950 text-slate-400">
                      <tr>
                        <th className="px-2.5 py-1.5">Year</th>
                        <th className="px-2.5 py-1.5">Monthly SIP</th>
                        <th className="px-2.5 py-1.5">Invested</th>
                        <th className="px-2.5 py-1.5">Projected</th>
                        <th className="px-2.5 py-1.5">Real Value</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {projection.yearly_schedule.map((r: any) => (
                        <tr key={r.year}>
                          <td className="px-2.5 py-1 font-mono">Y{r.year}</td>
                          <td className="px-2.5 py-1 font-mono">{r.monthly_sip.toLocaleString()}</td>
                          <td className="px-2.5 py-1 font-mono">{r.total_invested.toLocaleString()}</td>
                          <td className="px-2.5 py-1 font-mono text-emerald-400">{r.projected_value.toLocaleString()}</td>
                          <td className="px-2.5 py-1 font-mono text-sky-300">{r.inflation_adjusted_value.toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: GOAL & RETIREMENT PLANNER */}
      {tab === "goals" && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 text-xs">
          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <div className="text-sm font-semibold text-sky-300">Goal / Retirement Target Solver</div>
            <label className="block space-y-1">
              <span className="text-slate-400">Goal Name</span>
              <input
                type="text"
                value={goalName}
                onChange={(e) => setGoalName(e.target.value)}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
              />
            </label>
            <div className="grid grid-cols-2 gap-2.5">
              <label className="space-y-1">
                <span className="text-slate-400">Target Amount ({currency})</span>
                <input
                  type="number"
                  value={goalTarget}
                  onChange={(e) => setGoalTarget(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Horizon (Years)</span>
                <input
                  type="number"
                  value={goalHorizon}
                  onChange={(e) => setGoalHorizon(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
            </div>
            <label className="flex items-center gap-2 text-slate-300">
              <input
                type="checkbox"
                checked={goalAdjustInflation}
                onChange={(e) => setGoalAdjustInflation(e.target.checked)}
              />
              <span>Adjust target for {inflationPct}% annual inflation</span>
            </label>
            <div className="flex gap-2">
              <button
                onClick={solveGoal}
                className="flex-1 rounded bg-sky-600 px-3 py-2 font-semibold text-white hover:bg-sky-500"
              >
                Compute Required Monthly SIP
              </button>
              <button
                onClick={saveGoal}
                className="rounded border border-slate-700 bg-slate-800 px-3 py-2 font-medium text-slate-200 hover:bg-slate-700"
              >
                Save Goal
              </button>
            </div>
            {goalMsg && <div className="text-sky-300">{goalMsg}</div>}
          </div>

          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <div className="text-sm font-semibold text-sky-300">Required Contribution Result</div>
            {!goalResult ? (
              <p className="text-slate-400">Run the solver to calculate the exact monthly SIP needed for your goal.</p>
            ) : (
              <div className="space-y-2.5">
                <div className="rounded border border-slate-800 bg-slate-950/70 p-3">
                  <div className="text-[10px] text-slate-400">Required Starting Monthly SIP</div>
                  <div className="mt-1 font-mono text-lg font-bold text-emerald-400">
                    {goalResult.required_monthly_sip.toLocaleString()} {currency} / mo
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-[10px] text-slate-400">Target (Today's Money)</div>
                    <div className="font-mono font-semibold">{goalResult.target_today.toLocaleString()} {currency}</div>
                  </div>
                  <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-[10px] text-slate-400">Inflation-Adjusted Target</div>
                    <div className="font-mono font-semibold text-sky-300">
                      {goalResult.inflation_adjusted_target.toLocaleString()} {currency}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: RISK PROFILER & AI ALLOCATION */}
      {tab === "risk" && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 text-xs">
          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <div className="text-sm font-semibold text-sky-300">Deterministic Risk Questionnaire (v1.0)</div>
            <label className="block space-y-1">
              <span className="text-slate-400">Risk Tolerance Score (1 = Conservative, 10 = Aggressive): {riskTolerance}</span>
              <input
                type="range"
                min={1}
                max={10}
                value={riskTolerance}
                onChange={(e) => setRiskTolerance(Number(e.target.value))}
                className="w-full"
              />
            </label>
            <div className="grid grid-cols-2 gap-2.5">
              <label className="space-y-1">
                <span className="text-slate-400">Emergency Fund (Months)</span>
                <input
                  type="number"
                  min={0}
                  value={emergencyMonths}
                  onChange={(e) => setEmergencyMonths(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Income Stability</span>
                <select
                  value={incomeStability}
                  onChange={(e) => setIncomeStability(e.target.value as any)}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                >
                  <option value="stable">Stable</option>
                  <option value="moderate">Moderate</option>
                  <option value="variable">Variable</option>
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Liquidity Need</span>
                <select
                  value={liquidityNeed}
                  onChange={(e) => setLiquidityNeed(e.target.value as any)}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Horizon (Years)</span>
                <input
                  type="number"
                  min={1}
                  value={horizonYears}
                  onChange={(e) => setHorizonYears(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
              </label>
            </div>
            <button
              onClick={runRiskProfiling}
              className="w-full rounded bg-sky-600 px-3 py-2 font-semibold text-white hover:bg-sky-500"
            >
              Evaluate Risk & Suggest Catalogue Allocation
            </button>
          </div>

          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <div className="text-sm font-semibold text-sky-300">Risk Assessment & Asset Allocation</div>
            {!riskResult ? (
              <p className="text-slate-400">Complete the questionnaire to generate your risk score and verified TrendNew instruments.</p>
            ) : (
              <div className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 bg-slate-950/70 p-3">
                  <div>
                    <div className="text-[10px] text-slate-400">Profile ({riskResult.model_version})</div>
                    <div className="text-base font-bold text-emerald-400">{riskResult.risk_profile}</div>
                  </div>
                  <div className="text-right font-mono text-[11px]">
                    <div>Overall Risk Score: {riskResult.composite_score}/10</div>
                    <div className="text-slate-400">Financial Capacity: {riskResult.risk_capacity_score}/10</div>
                  </div>
                </div>

                {riskResult.constraints_applied?.length > 0 && (
                  <div className="rounded border border-amber-500/30 bg-amber-950/30 p-2.5 text-amber-200">
                    {riskResult.constraints_applied.map((c: string) => (
                      <div key={c} className="flex items-start gap-1.5">
                        <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                        <span>{c}</span>
                      </div>
                    ))}
                  </div>
                )}

                <div className="space-y-1.5">
                  <div className="font-semibold text-slate-300">Suggested Verified TrendNew Instruments</div>
                  {riskResult.suggested_instruments?.map((s: any) => (
                    <div key={s.symbol} className="flex items-center justify-between rounded border border-slate-800 bg-slate-950/50 px-2.5 py-1.5">
                      <div>
                        <span className="font-mono font-semibold text-sky-300">{s.symbol}</span>{" "}
                        <span className="text-slate-300">{s.name}</span>
                        <span className="ml-1.5 text-[10px] text-slate-500">({s.asset_class_code})</span>
                      </div>
                      <span className="font-mono font-semibold text-emerald-400">{s.weight_pct}%</span>
                    </div>
                  ))}
                </div>

                <button
                  onClick={applySuggestedInstruments}
                  className="w-full rounded border border-sky-500/40 bg-sky-600/20 px-3 py-2 font-semibold text-sky-300 hover:bg-sky-600/30"
                >
                  Load Into Portfolio Builder & Overlap Analyzer
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: PORTFOLIO BUILDER & OVERLAP ANALYZER */}
      {tab === "portfolio" && (
        <div className="space-y-4 text-xs">
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {/* Catalogue Picker */}
            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
              <div className="text-sm font-semibold text-sky-300">1. Select Real Instruments (TrendNew Asset Master)</div>
              <div className="flex gap-2">
                <div className="relative flex-1">
                  <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-500" />
                  <input
                    type="text"
                    value={instQuery}
                    onChange={(e) => setInstQuery(e.target.value)}
                    placeholder="Search symbol, name, ISIN..."
                    className="w-full rounded border border-slate-700 bg-slate-950 pl-8 pr-2.5 py-1.5 text-slate-100"
                  />
                </div>
                <select
                  value={instAssetClass}
                  onChange={(e) => setInstAssetClass(e.target.value)}
                  className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-slate-100"
                >
                  <option value="">All Classes</option>
                  <option value="equities">Stocks</option>
                  <option value="etfs">ETFs</option>
                  <option value="mutual_funds">Mutual Funds</option>
                  <option value="bonds">Bonds</option>
                  <option value="commodities">Commodities</option>
                  <option value="crypto">Crypto</option>
                </select>
              </div>
              <div className="max-h-60 overflow-y-auto space-y-1.5">
                {(catalogQ.data?.items ?? []).map((item: any) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between rounded border border-slate-800 bg-slate-950/60 px-2.5 py-1.5"
                  >
                    <div className="min-w-0 pr-2">
                      <div className="truncate font-semibold text-slate-200">
                        <span className="font-mono text-sky-300">{item.symbol}</span> · {item.name}
                      </div>
                      <div className="text-[10px] text-slate-500">
                        {item.asset_class} · {item.exchange} · {item.currency} · {item.data_provider}
                      </div>
                    </div>
                    <button
                      onClick={() => addInstrumentToPortfolio(item)}
                      className="flex shrink-0 items-center gap-1 rounded bg-sky-600/20 px-2 py-1 text-[11px] font-medium text-sky-300 hover:bg-sky-600/30"
                    >
                      <Plus className="h-3 w-3" /> Add
                    </button>
                  </div>
                ))}
              </div>
            </div>

            {/* Allocation Editor */}
            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div className="text-sm font-semibold text-sky-300">2. Customize Allocation Weights</div>
                <span className={`font-mono font-semibold ${Math.abs(totalWeight - 100) <= 0.5 ? "text-emerald-400" : "text-amber-400"}`}>
                  Total: {totalWeight}%
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="text"
                  value={planName}
                  onChange={(e) => setPlanName(e.target.value)}
                  placeholder="Investment Plan Name"
                  className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                />
                <select
                  value={planningMode}
                  onChange={(e) => setPlanningMode(e.target.value as any)}
                  className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100"
                >
                  <option value="hybrid">Hybrid (AI + Manual)</option>
                  <option value="ai_assisted">AI-Assisted</option>
                  <option value="manual">Manual</option>
                </select>
              </div>
              <div className="max-h-48 overflow-y-auto space-y-1.5">
                {allocations.length === 0 ? (
                  <p className="text-slate-500">No instruments added yet. Add from the left or run Risk & AI Allocation.</p>
                ) : (
                  allocations.map((a, idx) => (
                    <div key={a.symbol} className="flex items-center gap-2 rounded border border-slate-800 bg-slate-950/60 px-2.5 py-1.5">
                      <button
                        onClick={() => {
                          setSelectedSymbol(a.symbol);
                          setActiveNav("asset_intelligence");
                        }}
                        className="font-mono font-semibold text-sky-300 hover:underline w-24 text-left truncate"
                      >
                        {a.symbol}
                      </button>
                      <span className="flex-1 truncate text-slate-400">{a.asset_class_code}</span>
                      <input
                        type="number"
                        min={1}
                        max={100}
                        value={a.weight_pct}
                        onChange={(e) => {
                          const val = Number(e.target.value);
                          setAllocations((prev) =>
                            prev.map((row, i) => (i === idx ? { ...row, weight_pct: val } : row))
                          );
                        }}
                        className="w-16 rounded border border-slate-700 bg-slate-900 px-1.5 py-1 text-right font-mono text-slate-100"
                      />
                      <span className="text-slate-500">%</span>
                      <button
                        onClick={() => setAllocations((prev) => prev.filter((_, i) => i !== idx))}
                        className="text-slate-500 hover:text-rose-400"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))
                )}
              </div>
              <div className="flex gap-2">
                <button
                  onClick={analyzePortfolio}
                  disabled={analyzing || allocations.length === 0}
                  className="flex-1 rounded bg-sky-600 px-3 py-2 font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
                >
                  {analyzing ? "Analyzing Live Data..." : "Analyze Portfolio & Overlap"}
                </button>
                <button
                  onClick={savePlan}
                  disabled={allocations.length === 0}
                  className="flex items-center gap-1 rounded border border-emerald-500/40 bg-emerald-600/20 px-3 py-2 font-semibold text-emerald-300 hover:bg-emerald-600/30 disabled:opacity-50"
                >
                  <Save className="h-3.5 w-3.5" /> Save Plan
                </button>
              </div>
              {saveMsg && <div className="text-sky-300">{saveMsg}</div>}
            </div>
          </div>

          {analysis && (
            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div className="text-sm font-semibold text-sky-300">Portfolio Breakdown, Overlap & Historical Risk</div>
                <span className="font-mono text-slate-400">
                  Estimated Annual Fund Fee: {analysis.weighted_expense_ratio_pct}%
                </span>
              </div>

              {aiExplanation && (
                <div className="rounded border border-sky-500/30 bg-sky-950/20 p-3 text-slate-200 leading-relaxed">
                  <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold text-sky-300">
                    <Sparkles className="h-3.5 w-3.5" /> AI Planning Summary (Grounded in TrendNew Data)
                  </div>
                  <p>{aiExplanation}</p>
                </div>
              )}

              <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                <div className="rounded border border-slate-800 bg-slate-950/60 p-3 space-y-1">
                  <div className="font-semibold text-slate-300">Where Your Money Goes</div>
                  {Object.entries(analysis.exposures.asset_class).map(([k, v]: any) => (
                    <div key={k} className="flex justify-between font-mono text-[11px]">
                      <span>{k}</span>
                      <span className="text-sky-300">{v}%</span>
                    </div>
                  ))}
                </div>
                <div className="rounded border border-slate-800 bg-slate-950/60 p-3 space-y-1">
                  <div className="font-semibold text-slate-300">Currency & Country</div>
                  {Object.entries(analysis.exposures.currency).map(([k, v]: any) => (
                    <div key={k} className="flex justify-between font-mono text-[11px]">
                      <span>{k}</span>
                      <span className="text-emerald-400">{v}%</span>
                    </div>
                  ))}
                </div>
                <div className="rounded border border-slate-800 bg-slate-950/60 p-3 space-y-1">
                  <div className="font-semibold text-slate-300">Historical Price Behavior</div>
                  {analysis.historical_metrics?.available ? (
                    <div className="space-y-0.5 font-mono text-[11px]">
                      <div>
                        {experienceMode === "beginner" ? "Price Fluctuation" : "Volatility"}:{" "}
                        {analysis.historical_metrics.annualized_volatility_pct}%
                      </div>
                      <div>
                        {experienceMode === "beginner" ? "Largest Historical Fall" : "Max Drawdown"}:{" "}
                        {analysis.historical_metrics.max_drawdown_pct}%
                      </div>
                      <div>Sharpe Ratio: {analysis.historical_metrics.sharpe_ratio}</div>
                    </div>
                  ) : (
                    <div className="text-slate-400">{analysis.historical_metrics?.reason || "Unavailable"}</div>
                  )}
                </div>
              </div>

              {(analysis.warnings?.length > 0 || analysis.overlap_findings?.length > 0) && (
                <div className="rounded border border-amber-500/30 bg-amber-950/20 p-3 space-y-1 text-amber-200">
                  {[...(analysis.warnings || []), ...(analysis.overlap_findings || [])].map((w: string) => (
                    <div key={w} className="flex items-start gap-1.5">
                      <Compass className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                      <span>{w}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 5: SAVED PLANS & TRACKER */}
      {tab === "saved" && (
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-3 text-xs">
          <div className="text-sm font-semibold text-sky-300">Saved Investment Plans & Snapshots</div>
          {!token ? (
            <p className="text-slate-400">Sign in (top right) to view and manage your saved SIP investment plans.</p>
          ) : savedPlansQ.isLoading ? (
            <p className="text-slate-400">Loading saved plans...</p>
          ) : (savedPlansQ.data ?? []).length === 0 ? (
            <p className="text-slate-400">No saved plans yet. Build one in Portfolio & Overlap and click Save Plan.</p>
          ) : (
            <div className="space-y-3">
              {(savedPlansQ.data ?? []).map((p: any) => (
                <div key={p.id} className="rounded border border-slate-800 bg-slate-950/60 p-3 space-y-2">
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="text-sm font-semibold text-slate-100">{p.name}</span>
                      <span className="ml-2 rounded bg-sky-600/20 px-1.5 py-0.5 text-[10px] text-sky-300">
                        {p.planning_mode}
                      </span>
                    </div>
                    <button
                      onClick={() => deletePlan(p.id)}
                      className="text-slate-500 hover:text-rose-400"
                      aria-label={`Delete ${p.name}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                  <div className="font-mono text-[11px] text-slate-300">
                    SIP: {p.monthly_sip_amount} {p.base_currency}/mo · Step-up: {p.annual_step_up_pct}% · Horizon: {p.horizon_years}y
                    {p.latest_summary && (
                      <span className="ml-2 text-emerald-400">
                        · Projected: {p.latest_summary.projected_value?.toLocaleString()} {p.base_currency}
                      </span>
                    )}
                  </div>
                  {p.ai_explanation && <p className="text-slate-400 leading-relaxed">{p.ai_explanation}</p>}
                  <div className="flex flex-wrap gap-1.5">
                    {p.allocations?.map((a: any) => (
                      <span key={a.symbol} className="rounded border border-slate-800 bg-slate-900 px-2 py-0.5 font-mono text-[10px] text-sky-300">
                        <CheckCircle2 className="mr-1 inline h-2.5 w-2.5 text-emerald-400" />
                        {a.symbol}: {a.weight_pct}%
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
