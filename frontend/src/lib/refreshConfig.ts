export function getRefreshIntervalMs(category?: string): number | false {
  if (typeof document !== "undefined" && document.hidden) {
    return false;
  }
  switch (category) {
    case "crypto":
    case "forex":
      return 45_000;
    case "equities":
    case "etfs":
    case "indices":
    case "commodities":
    case "options_futures":
      return 90_000;
    case "bonds":
    case "money_market":
    case "mutual_funds":
      return 300_000;
    case "news":
      return 120_000;
    case "calendar":
      return 600_000;
    default:
      return 90_000;
  }
}

export function freshnessBadgeClass(status: string): string {
  switch (status) {
    case "FRESH":
      return "bg-emerald-500/20 text-emerald-300";
    case "DELAYED":
      return "bg-sky-500/20 text-sky-300";
    case "CACHED":
    case "STALE":
      return "bg-amber-500/20 text-amber-300";
    case "UPDATING":
      return "bg-indigo-500/20 text-indigo-300";
    default:
      return "bg-slate-800 text-slate-400";
  }
}
