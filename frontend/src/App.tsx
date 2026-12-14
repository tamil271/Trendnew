import { useCallback, useEffect, useState } from "react";
import { apiFetch } from "./lib/api";
import {
  Activity,
  BarChart3,
  Bell,
  BookOpen,
  Briefcase,
  Calendar,
  ChevronDown,
  ChevronRight,
  Coins,
  Cpu,
  DollarSign,
  Filter,
  Globe,
  Landmark,
  Layers,
  LayoutDashboard,
  LineChart,
  Menu,
  PieChart,
  Search,
  Settings,
  Star,
  TrendingUp,
} from "lucide-react";
import { AuthModal } from "./components/AuthModal";
import { FaqAssistantWidget } from "./components/FaqAssistantWidget";
import { SplashScreen } from "./components/SplashScreen";
import { UniversalSearchModal } from "./components/UniversalSearchModal";
import { NavKey, useAppStore } from "./store/useAppStore";
import { DashboardView } from "./views/DashboardView";
import { MarketsView } from "./views/MarketsView";
import { AIAnalysisView } from "./views/AIAnalysisView";
import { AssetIntelligenceView } from "./views/AssetIntelligenceView";
import { CompareAssetsView } from "./views/CompareAssetsView";
import { ResearchWizardView } from "./views/ResearchWizardView";
import { SipPlannerView } from "./views/SipPlannerView";
import {
  AlertsView,
  BacktestingView,
  CalendarView,
  GlobalNewsView,
  LearnView,
  PortfolioView,
  ResearchView,
  ScreenerView,
  SettingsView,
  WatchlistsView,
} from "./views/WorkspaceViews";

type NavGroup = {
  id: string;
  title: string;
  items: { key: NavKey; label: string; icon: any }[];
};

const NAV_GROUPS: NavGroup[] = [
  {
    id: "research",
    title: "Research & Insights",
    items: [
      { key: "dashboard", label: "Dashboard", icon: LayoutDashboard },
      { key: "asset_intelligence", label: "Investment Insights", icon: Cpu },
      { key: "compare", label: "Compare Investments", icon: BarChart3 },
      { key: "wizard", label: "Guided Research", icon: BookOpen },
      { key: "ai_analysis", label: "AI Market Analysis", icon: Cpu },
      { key: "screeners", label: "Investment Finder", icon: Filter },
    ],
  },
  {
    id: "discover",
    title: "Discover Markets",
    items: [
      { key: "global_markets", label: "Market Overview", icon: Globe },
      { key: "equities", label: "Stocks", icon: TrendingUp },
      { key: "etfs", label: "ETFs", icon: Layers },
      { key: "mutual_funds", label: "Mutual Funds", icon: Layers },
      { key: "bonds", label: "Bonds", icon: Landmark },
      { key: "crypto", label: "Crypto", icon: Coins },
      { key: "forex", label: "Forex", icon: DollarSign },
      { key: "commodities", label: "Commodities", icon: Activity },
      { key: "indices", label: "Indices", icon: BarChart3 },
      { key: "options_futures", label: "Options & Futures", icon: PieChart },
    ],
  },
  {
    id: "plan",
    title: "Plan & Simulate",
    items: [
      { key: "sip_planner", label: "Smart SIP Planner", icon: TrendingUp },
      { key: "backtesting", label: "Strategy Backtesting", icon: LineChart },
    ],
  },
  {
    id: "portfolio",
    title: "Portfolio & Alerts",
    items: [
      { key: "portfolio", label: "My Portfolio", icon: Briefcase },
      { key: "watchlists", label: "Watchlists", icon: Star },
      { key: "alerts", label: "Price Alerts", icon: Bell },
    ],
  },
  {
    id: "intel",
    title: "News, Learn & System",
    items: [
      { key: "news", label: "Financial News", icon: BookOpen },
      { key: "calendar", label: "Economic & Earnings", icon: Calendar },
      { key: "research", label: "Research Notes", icon: BookOpen },
      { key: "learn", label: "Learning Center", icon: BookOpen },
      { key: "settings", label: "Settings & Data Status", icon: Settings },
    ],
  },
];

export default function App() {
  const { activeNav, setActiveNav, sidebarOpen, setSidebarOpen, user, token, theme, setAuth, experienceMode, setExperienceMode } = useAppStore();
  const [authOpen, setAuthOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [showSplash, setShowSplash] = useState(true);
  const [collapsedGroups, setCollapsedGroups] = useState<Record<string, boolean>>({});
  const handleSplashComplete = useCallback(() => setShowSplash(false), []);

  const toggleGroup = (id: string) =>
    setCollapsedGroups((prev) => ({ ...prev, [id]: !prev[id] }));

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    const onExpired = () => {
      setAuth(null, null);
      setAuthOpen(true);
    };
    window.addEventListener("meridian:auth-expired", onExpired);
    if (token && !user) {
      apiFetch("/auth/me")
        .then((u) => setAuth(token, u))
        .catch(() => setAuth(null, null));
    }
    return () => window.removeEventListener("meridian:auth-expired", onExpired);
  }, [token, user, setAuth]);

  function renderView() {
    switch (activeNav) {
      case "dashboard":
        return <DashboardView />;
      case "asset_intelligence":
        return <AssetIntelligenceView />;
      case "compare":
        return <CompareAssetsView />;
      case "wizard":
        return <ResearchWizardView onRequireAuth={() => setAuthOpen(true)} />;
      case "sip_planner":
        return <SipPlannerView />;
      case "global_markets":
        return <MarketsView mode="overview" />;
      case "equities":
        return <MarketsView mode="asset" assetClass="equities" title="Global Equities" />;
      case "etfs":
        return <MarketsView mode="asset" assetClass="etfs" title="Exchange-Traded Funds (ETFs)" />;
      case "mutual_funds":
        return <MarketsView mode="asset" assetClass="mutual_funds" title="Mutual Funds" />;
      case "crypto":
        return <MarketsView mode="asset" assetClass="crypto" title="Cryptocurrency" />;
      case "forex":
        return <MarketsView mode="asset" assetClass="forex" title="Foreign Exchange (Forex)" />;
      case "commodities":
        return <MarketsView mode="asset" assetClass="commodities" title="Commodities" />;
      case "indices":
        return <MarketsView mode="asset" assetClass="indices" title="Global Indices" />;
      case "bonds":
        return <MarketsView mode="asset" assetClass="bonds" title="Bonds & Fixed Income" />;
      case "options_futures":
        return <MarketsView mode="asset" assetClass="options_futures" title="Options & Futures" />;
      case "ai_analysis":
        return <AIAnalysisView onRequireAuth={() => setAuthOpen(true)} />;
      case "screeners":
        return <ScreenerView />;
      case "watchlists":
        return <WatchlistsView onRequireAuth={() => setAuthOpen(true)} />;
      case "portfolio":
        return <PortfolioView onRequireAuth={() => setAuthOpen(true)} />;
      case "backtesting":
        return <BacktestingView onRequireAuth={() => setAuthOpen(true)} />;
      case "news":
        return <GlobalNewsView />;
      case "calendar":
        return <CalendarView />;
      case "alerts":
        return <AlertsView onRequireAuth={() => setAuthOpen(true)} />;
      case "research":
        return <ResearchView onRequireAuth={() => setAuthOpen(true)} />;
      case "learn":
        return <LearnView />;
      case "settings":
        return <SettingsView />;
    }
  }

  return (
    <div className={`min-h-screen flex ${theme === "dark" ? "bg-slate-950 text-slate-100" : "bg-slate-50 text-slate-900"}`}>
      {showSplash && <SplashScreen onComplete={handleSplashComplete} />}
      {/* Mobile Sidebar Backdrop */}
      {sidebarOpen && (
        <div onClick={() => setSidebarOpen(false)} className="fixed inset-0 z-30 bg-black/60 lg:hidden" />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-60 transform border-r border-slate-800 bg-slate-900/95 transition-transform lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-14 items-center justify-between border-b border-slate-800 px-4">
          <div className="flex items-center gap-2.5">
            <img src="/logo.jpg" alt="TrendNew logo" className="h-7 w-7 rounded-md bg-white object-contain p-0.5" />
            <div className="font-mono text-sm font-bold tracking-tight text-sky-400">TRENDNEW</div>
          </div>
        </div>
        <nav className="h-[calc(100vh-3.5rem)] overflow-y-auto p-2 space-y-3">
          {NAV_GROUPS.map((group) => {
            const hasActive = group.items.some((item) => item.key === activeNav);
            const isCollapsed = Boolean(collapsedGroups[group.id]) && !hasActive;
            return (
              <div key={group.id} className="space-y-0.5">
                <button
                  type="button"
                  onClick={() => toggleGroup(group.id)}
                  className="flex w-full items-center justify-between px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500 hover:text-slate-300"
                >
                  <span>{group.title}</span>
                  {isCollapsed ? (
                    <ChevronRight className="h-3 w-3" />
                  ) : (
                    <ChevronDown className="h-3 w-3" />
                  )}
                </button>
                {!isCollapsed &&
                  group.items.map(({ key, label, icon: Icon }) => (
                    <button
                      key={key}
                      onClick={() => setActiveNav(key)}
                      className={`flex w-full items-center gap-2.5 rounded px-3 py-1.5 text-xs font-medium transition ${
                        activeNav === key
                          ? "bg-sky-600/20 text-sky-300 border border-sky-500/30"
                          : "text-slate-400 hover:bg-slate-800/70 hover:text-slate-100"
                      }`}
                    >
                      <Icon className="h-3.5 w-3.5 shrink-0" />
                      <span>{label}</span>
                    </button>
                  ))}
              </div>
            );
          })}
        </nav>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="flex h-14 items-center justify-between gap-2 border-b border-slate-800 bg-slate-900/70 px-4">
          <div className="flex items-center gap-3 flex-1">
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              aria-label="Toggle navigation sidebar"
              className="rounded p-1.5 text-slate-300 hover:bg-slate-800 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <button
              onClick={() => setSearchOpen(true)}
              aria-label="Open universal asset search"
              className="flex w-full max-w-sm items-center justify-between rounded border border-slate-700 bg-slate-950/80 px-3 py-1.5 text-xs text-slate-400 hover:border-sky-500"
            >
              <span className="flex items-center gap-2">
                <Search className="h-3.5 w-3.5" />
                <span className="truncate">Search symbol, name, ISIN, CUSIP...</span>
              </span>
              <kbd className="hidden sm:inline rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">Ctrl+K</kbd>
            </button>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setExperienceMode(experienceMode === "beginner" ? "pro" : "beginner")}
              className="hidden sm:inline-block rounded border border-slate-700 bg-slate-800 px-2.5 py-1 text-[11px] font-medium text-slate-200 hover:bg-slate-700"
            >
              {experienceMode === "beginner" ? "Beginner Mode" : "Pro Mode"}
            </button>
            {token ? (
              <span className="rounded border border-slate-700 bg-slate-800 px-3 py-1 text-xs text-slate-200">
                {user?.email || "Authenticated"}
              </span>
            ) : (
              <button
                onClick={() => setAuthOpen(true)}
                className="rounded bg-sky-600 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-sky-500"
              >
                Sign In / Register
              </button>
            )}
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-4 lg:p-6">{renderView()}</main>
      </div>

      <AuthModal open={authOpen} onClose={() => setAuthOpen(false)} />
      <UniversalSearchModal open={searchOpen} onClose={() => setSearchOpen(false)} />
      <FaqAssistantWidget />
    </div>
  );
}
