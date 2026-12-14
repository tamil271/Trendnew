import { create } from "zustand";
import { getAuthToken, setAuthToken } from "../lib/api";

export type NavKey =
  | "dashboard"
  | "asset_intelligence"
  | "compare"
  | "wizard"
  | "sip_planner"
  | "global_markets"
  | "equities"
  | "etfs"
  | "mutual_funds"
  | "crypto"
  | "forex"
  | "commodities"
  | "indices"
  | "bonds"
  | "options_futures"
  | "ai_analysis"
  | "screeners"
  | "watchlists"
  | "portfolio"
  | "backtesting"
  | "news"
  | "calendar"
  | "alerts"
  | "research"
  | "learn"
  | "settings";

export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  role: string;
}

export interface DashboardWidgetConfig {
  id: "summary" | "recent" | "chart" | "sessions" | "calendar_health" | "news";
  label: string;
  visible: boolean;
}

export const DEFAULT_DASHBOARD_WIDGETS: DashboardWidgetConfig[] = [
  { id: "summary", label: "Market & Quote Summary", visible: true },
  { id: "recent", label: "Recently Viewed Assets", visible: true },
  { id: "chart", label: "Interactive Price Chart", visible: true },
  { id: "sessions", label: "Global Exchange Sessions", visible: true },
  { id: "calendar_health", label: "Economic Calendar & Provider Health", visible: true },
  { id: "news", label: "Latest Market Headlines", visible: true },
];

function loadJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

interface AppState {
  activeNav: NavKey;
  setActiveNav: (nav: NavKey) => void;
  selectedSymbol: string;
  setSelectedSymbol: (sym: string) => void;
  recentSymbols: string[];
  timeframe: string;
  setTimeframe: (tf: string) => void;
  timezone: string;
  setTimezone: (tz: string) => void;
  theme: "dark" | "light";
  toggleTheme: () => void;
  experienceMode: "beginner" | "pro";
  setExperienceMode: (m: "beginner" | "pro") => void;
  dashboardWidgets: DashboardWidgetConfig[];
  toggleDashboardWidget: (id: DashboardWidgetConfig["id"]) => void;
  moveDashboardWidget: (id: DashboardWidgetConfig["id"], dir: -1 | 1) => void;
  resetDashboardWidgets: () => void;
  token: string | null;
  user: UserProfile | null;
  setAuth: (token: string | null, user: UserProfile | null) => void;
  sidebarOpen: boolean;
  setSidebarOpen: (open: boolean) => void;
}

export const useAppStore = create<AppState>((set) => ({
  activeNav: "dashboard",
  setActiveNav: (activeNav) => set({ activeNav, sidebarOpen: false }),
  selectedSymbol: "BTC-USD",
  recentSymbols: loadJson<string[]>("trendnew_recent_symbols", ["BTC-USD", "NVDA", "SPY", "US10Y", "EURUSD"]),
  setSelectedSymbol: (selectedSymbol) =>
    set((s) => {
      const next = [selectedSymbol, ...s.recentSymbols.filter((x) => x !== selectedSymbol)].slice(0, 8);
      localStorage.setItem("trendnew_recent_symbols", JSON.stringify(next));
      return { selectedSymbol, recentSymbols: next };
    }),
  timeframe: "1d",
  setTimeframe: (timeframe) => set({ timeframe }),
  timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
  setTimezone: (timezone) => set({ timezone }),
  theme: "dark",
  toggleTheme: () =>
    set((s) => {
      const next = s.theme === "dark" ? "light" : "dark";
      document.documentElement.classList.toggle("dark", next === "dark");
      return { theme: next };
    }),
  experienceMode: "beginner",
  setExperienceMode: (experienceMode) => set({ experienceMode }),
  dashboardWidgets: loadJson<DashboardWidgetConfig[]>("trendnew_dashboard_widgets", DEFAULT_DASHBOARD_WIDGETS),
  toggleDashboardWidget: (id) =>
    set((s) => {
      const next = s.dashboardWidgets.map((w) => (w.id === id ? { ...w, visible: !w.visible } : w));
      localStorage.setItem("trendnew_dashboard_widgets", JSON.stringify(next));
      return { dashboardWidgets: next };
    }),
  moveDashboardWidget: (id, dir) =>
    set((s) => {
      const idx = s.dashboardWidgets.findIndex((w) => w.id === id);
      if (idx < 0 || idx + dir < 0 || idx + dir >= s.dashboardWidgets.length) return {};
      const next = [...s.dashboardWidgets];
      const [item] = next.splice(idx, 1);
      next.splice(idx + dir, 0, item);
      localStorage.setItem("trendnew_dashboard_widgets", JSON.stringify(next));
      return { dashboardWidgets: next };
    }),
  resetDashboardWidgets: () => {
    localStorage.removeItem("trendnew_dashboard_widgets");
    set({ dashboardWidgets: DEFAULT_DASHBOARD_WIDGETS });
  },
  token: getAuthToken(),
  user: null,
  setAuth: (token, user) => {
    setAuthToken(token);
    set({ token, user });
  },
  sidebarOpen: false,
  setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),
}));
