from collections import deque
from datetime import datetime, timezone
from typing import Any


class HealthMonitor:
    """Tracks live provider telemetry, latencies, error counts, and per-asset-class status."""

    def __init__(self) -> None:
        self.providers: dict[str, dict[str, Any]] = {
            "CoinGecko": {
                "name": "CoinGecko",
                "connection_type": "REST (Public / Demo Key)",
                "supported_categories": ["crypto"],
                "rate_limit": "~30 req/min (Public) / 30 req/min (Demo)",
                "last_successful_request": None,
                "last_successful_data_update": None,
                "data_age_seconds": None,
                "latencies_ms": deque(maxlen=50),
                "error_count": 0,
                "request_count": 0,
                "status": "Unverified",
            },
            "Yahoo Finance": {
                "name": "Yahoo Finance",
                "connection_type": "REST (v8 Chart & Search)",
                "supported_categories": ["equities", "etfs", "bonds", "forex", "commodities", "indices", "options_futures", "money_market", "mutual_funds"],
                "rate_limit": "Unofficial public rate limit (TTL cached 45s-120s)",
                "last_successful_request": None,
                "last_successful_data_update": None,
                "data_age_seconds": None,
                "latencies_ms": deque(maxlen=50),
                "error_count": 0,
                "request_count": 0,
                "status": "Unverified",
            },
            "TwelveData": {
                "name": "TwelveData",
                "connection_type": "REST (API Key)",
                "supported_categories": ["equities", "etfs", "forex", "crypto"],
                "rate_limit": "8 req/min, 800 req/day (Free tier)",
                "last_successful_request": None,
                "last_successful_data_update": None,
                "data_age_seconds": None,
                "latencies_ms": deque(maxlen=50),
                "error_count": 0,
                "request_count": 0,
                "status": "Disconnected",
            },
            "Finnhub": {
                "name": "Finnhub",
                "connection_type": "REST (API Key)",
                "supported_categories": ["equities", "forex", "crypto"],
                "rate_limit": "60 req/min (Free tier)",
                "last_successful_request": None,
                "last_successful_data_update": None,
                "data_age_seconds": None,
                "latencies_ms": deque(maxlen=50),
                "error_count": 0,
                "request_count": 0,
                "status": "Disconnected",
            },
            "AlphaVantage": {
                "name": "AlphaVantage",
                "connection_type": "REST (API Key)",
                "supported_categories": ["equities", "forex", "crypto", "commodities"],
                "rate_limit": "25 req/day (Free tier)",
                "last_successful_request": None,
                "last_successful_data_update": None,
                "data_age_seconds": None,
                "latencies_ms": deque(maxlen=50),
                "error_count": 0,
                "request_count": 0,
                "status": "Disconnected",
            },
        }
        self.error_logs: deque[dict[str, Any]] = deque(maxlen=50)
        self.history: deque[dict[str, Any]] = deque(maxlen=50)
        self.category_status: dict[str, dict[str, Any]] = {}

    def record(
        self,
        provider: str,
        success: bool,
        latency_ms: float,
        asset_class: str = "",
        data_age_seconds: float | None = None,
        is_delayed: bool = True,
        error_msg: str | None = None,
    ) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        p = self.providers.get(provider)
        if not p:
            return
        p["request_count"] += 1
        p["latencies_ms"].append(round(latency_ms, 1))
        if success:
            p["last_successful_request"] = now_iso
            p["last_successful_data_update"] = now_iso
            p["data_age_seconds"] = round(data_age_seconds, 1) if data_age_seconds is not None else None
            if data_age_seconds is not None and data_age_seconds > 3600:
                p["status"] = "Stale"
            elif is_delayed:
                p["status"] = "Delayed"
            else:
                p["status"] = "Healthy"
        else:
            p["error_count"] += 1
            p["status"] = "Degraded" if p["last_successful_request"] else "Disconnected"
            self.error_logs.appendleft({
                "timestamp": now_iso,
                "provider": provider,
                "asset_class": asset_class,
                "error": error_msg or "Request failed",
            })

        if asset_class:
            self.category_status[asset_class] = {
                "asset_class": asset_class,
                "provider": provider,
                "status": p["status"] if success else "Degraded",
                "last_checked": now_iso,
                "data_age_seconds": p["data_age_seconds"],
            }

        self.history.appendleft({
            "timestamp": now_iso,
            "provider": provider,
            "asset_class": asset_class,
            "success": success,
            "latency_ms": round(latency_ms, 1),
        })

    def snapshot(self, configured_keys: dict[str, bool]) -> dict[str, Any]:
        providers_out = []
        for name, p in self.providers.items():
            lats = list(p["latencies_ms"])
            avg_lat = round(sum(lats) / len(lats), 1) if lats else None
            connected = name in ("CoinGecko", "Yahoo Finance") or configured_keys.get(name, False)
            providers_out.append({
                "provider": name,
                "connected": connected,
                "status": p["status"] if connected else "Disconnected",
                "connection_type": p["connection_type"],
                "supported_categories": p["supported_categories"],
                "rate_limit": p["rate_limit"],
                "last_successful_request": p["last_successful_request"],
                "last_successful_data_update": p["last_successful_data_update"],
                "data_age_seconds": p["data_age_seconds"],
                "avg_response_time_ms": avg_lat,
                "request_count": p["request_count"],
                "error_count": p["error_count"],
            })
        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "providers": providers_out,
            "categories": list(self.category_status.values()),
            "error_logs": list(self.error_logs),
            "recent_history": list(self.history)[:20],
        }


health_monitor = HealthMonitor()
