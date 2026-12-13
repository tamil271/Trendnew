from dataclasses import dataclass
from datetime import datetime, timezone
import time
from typing import Any
import httpx
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models import HistoricalCandle, Instrument, MarketData
from app.services.health_monitor import health_monitor


def compute_freshness(provider_ts_iso: str | None, is_delayed: bool) -> tuple[float | None, str]:
    if not provider_ts_iso:
        return None, "DELAYED" if is_delayed else "UNKNOWN"
    try:
        pt = datetime.fromisoformat(provider_ts_iso.replace("Z", "+00:00"))
        if pt.tzinfo is None:
            pt = pt.replace(tzinfo=timezone.utc)
        age = max(0.0, (datetime.now(timezone.utc) - pt).total_seconds())
        if age >= 3600:
            return round(age, 1), "STALE"
        if is_delayed or age >= 120:
            return round(age, 1), "DELAYED"
        return round(age, 1), "FRESH"
    except Exception:
        return None, "UNKNOWN"


@dataclass
class QuoteResult:
    symbol: str
    available: bool
    price: float | None = None
    change_pct: float | None = None
    change_abs: float | None = None
    previous_close: float | None = None
    open_price: float | None = None
    day_high: float | None = None
    day_low: float | None = None
    fifty_two_week_high: float | None = None
    fifty_two_week_low: float | None = None
    volume: float | None = None
    market_cap: float | None = None
    data_source: str = "none"
    is_delayed: bool = True
    delay_minutes: int = 15
    provider_timestamp: str | None = None
    fetched_at: str | None = None
    data_age_seconds: float | None = None
    freshness_status: str = "UNAVAILABLE"
    message: str | None = None


@dataclass
class CandleBar:
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float


class TTLCache:
    def __init__(self, ttl_seconds: int = 60):
        self.ttl = ttl_seconds
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:
        item = self._store.get(key)
        if not item:
            return None
        ts, val = item
        if time.time() - ts > self.ttl:
            self._store.pop(key, None)
            return None
        return val

    def set(self, key: str, val: Any) -> None:
        self._store[key] = (time.time(), val)


_quote_cache = TTLCache(ttl_seconds=45)
_candle_cache = TTLCache(ttl_seconds=120)

YAHOO_SYMBOL_MAP = {
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "USDJPY": "USDJPY=X",
    "USDINR": "USDINR=X",
    "XAUUSD": "GC=F",
    "XAGUSD": "SI=F",
    "WTI": "CL=F",
    "NG": "NG=F",
    "HG": "HG=F",
    "ES1!": "ES=F",
    "NIFTY-FUT": "^NSEI",
    "US10Y": "^TNX",
    "US05Y": "^FVX",
    "US30Y": "^TYX",
    "US02Y": "^IRX",
    "US3M-TBILL": "^IRX",
}


class MarketDataRouter:
    """Provider-independent market data router with strict non-fabrication policy."""

    def __init__(self) -> None:
        self.settings = get_settings()

    async def get_quote(self, db: Session, instrument: Instrument) -> QuoteResult:
        cache_key = f"quote:{instrument.symbol}"
        cached = _quote_cache.get(cache_key)
        if cached:
            return cached

        asset_code = instrument.asset_class.code if instrument.asset_class else ""

        # 1. Crypto via CoinGecko (works without key on public tier, or with demo/pro key)
        if asset_code == "crypto":
            cg_id = (instrument.metadata_json or {}).get("coingecko_id")
            if cg_id:
                res = await self._fetch_coingecko_quote(instrument.symbol, cg_id)
                if res.available:
                    self._persist_quote(db, instrument, res)
                    _quote_cache.set(cache_key, res)
                    return res

        # 2. Twelve Data (if key configured)
        if self.settings.TWELVE_DATA_API_KEY:
            res = await self._fetch_twelvedata_quote(instrument.symbol)
            if res.available:
                self._persist_quote(db, instrument, res)
                _quote_cache.set(cache_key, res)
                return res

        # 3. Finnhub (if key configured)
        if self.settings.FINNHUB_API_KEY:
            res = await self._fetch_finnhub_quote(instrument.symbol)
            if res.available:
                self._persist_quote(db, instrument, res)
                _quote_cache.set(cache_key, res)
                return res

        # 4. Alpha Vantage (if key configured)
        if self.settings.ALPHA_VANTAGE_API_KEY:
            res = await self._fetch_alphavantage_quote(instrument.symbol)
            if res.available:
                self._persist_quote(db, instrument, res)
                _quote_cache.set(cache_key, res)
                return res

        # 5. Yahoo Finance public chart API (real delayed market data for equities, ETFs, indices, FX, commodities)
        res = await self._fetch_yahoo_quote(instrument.symbol)
        if res.available:
            self._persist_quote(db, instrument, res)
            _quote_cache.set(cache_key, res)
            return res

        # 6. Fallback to last persisted database quote (explicitly labeled delayed/cached)
        stored = db.query(MarketData).filter(MarketData.instrument_id == instrument.id).first()
        if stored:
            fetched_iso = stored.fetched_at.isoformat() if stored.fetched_at else None
            age_s, fresh = compute_freshness(fetched_iso, is_delayed=True)
            return QuoteResult(
                symbol=instrument.symbol,
                available=True,
                price=stored.price,
                change_pct=stored.change_pct,
                volume=stored.volume,
                market_cap=stored.market_cap,
                data_source=f"{stored.data_source} (cached)",
                is_delayed=True,
                delay_minutes=max(stored.delay_minutes, 15),
                provider_timestamp=fetched_iso,
                fetched_at=fetched_iso,
                data_age_seconds=age_s,
                freshness_status="STALE" if (age_s is None or age_s >= 3600) else fresh,
                message="Showing last stored market snapshot.",
            )

        return QuoteResult(
            symbol=instrument.symbol,
            available=False,
            data_source="unconfigured",
            message="No live market data provider key configured or provider unreachable for this asset class.",
        )

    async def get_candles(self, db: Session, instrument: Instrument, timeframe: str = "1d", limit: int = 120) -> dict[str, Any]:
        cache_key = f"candles:{instrument.symbol}:{timeframe}:{limit}"
        cached = _candle_cache.get(cache_key)
        if cached:
            return cached

        asset_code = instrument.asset_class.code if instrument.asset_class else ""

        # 1. CoinGecko OHLC for crypto
        if asset_code == "crypto":
            cg_id = (instrument.metadata_json or {}).get("coingecko_id")
            if cg_id:
                bars = await self._fetch_coingecko_candles(cg_id, days=90 if timeframe in ("1d", "4h") else 30)
                if bars:
                    payload = {
                        "symbol": instrument.symbol,
                        "timeframe": timeframe,
                        "available": True,
                        "data_source": "CoinGecko",
                        "is_delayed": False,
                        "fetched_at": datetime.now(timezone.utc).isoformat(),
                        "candles": [b.__dict__ for b in bars[-limit:]],
                    }
                    _candle_cache.set(cache_key, payload)
                    return payload

        # 2. Twelve Data candles if configured
        if self.settings.TWELVE_DATA_API_KEY:
            bars = await self._fetch_twelvedata_candles(instrument.symbol, timeframe, limit)
            if bars:
                payload = {
                    "symbol": instrument.symbol,
                    "timeframe": timeframe,
                    "available": True,
                    "data_source": "TwelveData",
                    "is_delayed": True,
                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                    "candles": [b.__dict__ for b in bars[-limit:]],
                }
                _candle_cache.set(cache_key, payload)
                return payload

        # 3. Yahoo Finance public chart API
        bars = await self._fetch_yahoo_candles(instrument.symbol, timeframe, limit)
        if bars:
            self._persist_candles(db, instrument, timeframe, bars, "Yahoo Finance")
            payload = {
                "symbol": instrument.symbol,
                "timeframe": timeframe,
                "available": True,
                "data_source": "Yahoo Finance",
                "is_delayed": True,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "candles": [b.__dict__ for b in bars[-limit:]],
            }
            _candle_cache.set(cache_key, payload)
            return payload

        # 4. Stored HistoricalCandle rows in DB
        rows = (
            db.query(HistoricalCandle)
            .filter(HistoricalCandle.instrument_id == instrument.id, HistoricalCandle.timeframe == timeframe)
            .order_by(HistoricalCandle.timestamp_utc.asc())
            .limit(limit)
            .all()
        )
        if rows:
            return {
                "symbol": instrument.symbol,
                "timeframe": timeframe,
                "available": True,
                "data_source": rows[-1].data_source,
                "is_delayed": True,
                "fetched_at": rows[-1].timestamp_utc.isoformat(),
                "candles": [
                    {
                        "timestamp": r.timestamp_utc.isoformat(),
                        "open": r.open,
                        "high": r.high,
                        "low": r.low,
                        "close": r.close,
                        "volume": r.volume,
                    }
                    for r in rows
                ],
            }

        return {
            "symbol": instrument.symbol,
            "timeframe": timeframe,
            "available": False,
            "data_source": "unconfigured",
            "is_delayed": True,
            "fetched_at": None,
            "candles": [],
            "message": "No historical candles available. Configure a market data provider API key in .env or upload OHLCV data.",
        }

    def _persist_quote(self, db: Session, instrument: Instrument, res: QuoteResult) -> None:
        if res.price is None:
            return
        existing = db.query(MarketData).filter(MarketData.instrument_id == instrument.id).first()
        now = datetime.now(timezone.utc)
        if existing:
            existing.price = res.price
            existing.change_pct = res.change_pct or 0.0
            existing.volume = res.volume or 0.0
            existing.market_cap = res.market_cap
            existing.data_source = res.data_source
            existing.is_delayed = res.is_delayed
            existing.delay_minutes = res.delay_minutes
            existing.fetched_at = now
        else:
            db.add(
                MarketData(
                    instrument_id=instrument.id,
                    price=res.price,
                    change_pct=res.change_pct or 0.0,
                    volume=res.volume or 0.0,
                    market_cap=res.market_cap,
                    data_source=res.data_source,
                    is_delayed=res.is_delayed,
                    delay_minutes=res.delay_minutes,
                    fetched_at=now,
                )
            )
        db.commit()

    def _persist_candles(self, db: Session, instrument: Instrument, timeframe: str, bars: list[CandleBar], source: str) -> None:
        if not bars:
            return
        try:
            existing_ts = {
                r[0].replace(tzinfo=timezone.utc) if r[0].tzinfo is None else r[0]
                for r in db.query(HistoricalCandle.timestamp_utc)
                .filter(HistoricalCandle.instrument_id == instrument.id, HistoricalCandle.timeframe == timeframe)
                .all()
            }
            for b in bars[-60:]:
                dt = datetime.fromisoformat(b.timestamp.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                if dt not in existing_ts:
                    db.add(
                        HistoricalCandle(
                            instrument_id=instrument.id,
                            timeframe=timeframe,
                            timestamp_utc=dt,
                            open=b.open,
                            high=b.high,
                            low=b.low,
                            close=b.close,
                            volume=b.volume,
                            data_source=source,
                        )
                    )
                    existing_ts.add(dt)
            db.commit()
        except Exception:
            db.rollback()

    async def _fetch_coingecko_quote(self, symbol: str, cg_id: str) -> QuoteResult:
        headers = {}
        if self.settings.COINGECKO_API_KEY:
            headers["x-cg-demo-api-key"] = self.settings.COINGECKO_API_KEY
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={cg_id}&vs_currencies=usd&include_market_cap=true&include_24hr_vol=true&include_24hr_change=true&include_last_updated_at=true"
        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.get(url, headers=headers)
                lat = (time.perf_counter() - t0) * 1000
                if r.status_code != 200:
                    health_monitor.record("CoinGecko", False, lat, "crypto", error_msg=f"HTTP {r.status_code}")
                    return QuoteResult(symbol=symbol, available=False, data_source="CoinGecko", message=f"HTTP {r.status_code}")
                data = r.json().get(cg_id)
                if not data or "usd" not in data:
                    health_monitor.record("CoinGecko", False, lat, "crypto", error_msg="Missing usd field")
                    return QuoteResult(symbol=symbol, available=False, data_source="CoinGecko")
                upd = data.get("last_updated_at")
                prov_ts = datetime.fromtimestamp(upd, tz=timezone.utc).isoformat() if upd else None
                age_s, fresh = compute_freshness(prov_ts, is_delayed=False)
                health_monitor.record("CoinGecko", True, lat, "crypto", data_age_seconds=age_s, is_delayed=False)
                return QuoteResult(
                    symbol=symbol,
                    available=True,
                    price=float(data["usd"]),
                    change_pct=float(data.get("usd_24h_change") or 0.0),
                    volume=float(data.get("usd_24h_vol") or 0.0),
                    market_cap=float(data.get("usd_market_cap") or 0.0),
                    data_source="CoinGecko",
                    is_delayed=False,
                    delay_minutes=0,
                    provider_timestamp=prov_ts,
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                    data_age_seconds=age_s,
                    freshness_status=fresh,
                )
        except Exception as exc:
            health_monitor.record("CoinGecko", False, (time.perf_counter() - t0) * 1000, "crypto", error_msg=str(exc))
            return QuoteResult(symbol=symbol, available=False, data_source="CoinGecko", message=str(exc))

    async def _fetch_coingecko_candles(self, cg_id: str, days: int = 90) -> list[CandleBar]:
        headers = {}
        if self.settings.COINGECKO_API_KEY:
            headers["x-cg-demo-api-key"] = self.settings.COINGECKO_API_KEY
        url = f"https://api.coingecko.com/api/v3/coins/{cg_id}/ohlc?vs_currency=usd&days={days}"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.get(url, headers=headers)
                if r.status_code != 200:
                    return []
                raw = r.json()
                bars = []
                for row in raw:
                    if len(row) >= 5:
                        ts = datetime.fromtimestamp(row[0] / 1000.0, tz=timezone.utc).isoformat()
                        bars.append(CandleBar(timestamp=ts, open=float(row[1]), high=float(row[2]), low=float(row[3]), close=float(row[4]), volume=0.0))
                return bars
        except Exception:
            return []

    async def _fetch_twelvedata_quote(self, symbol: str) -> QuoteResult:
        url = f"https://api.twelvedata.com/quote?symbol={symbol}&apikey={self.settings.TWELVE_DATA_API_KEY}"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.get(url)
                d = r.json()
                if "close" not in d:
                    return QuoteResult(symbol=symbol, available=False, data_source="TwelveData")
                return QuoteResult(
                    symbol=symbol,
                    available=True,
                    price=float(d["close"]),
                    change_pct=float(d.get("percent_change") or 0.0),
                    volume=float(d.get("volume") or 0.0),
                    data_source="TwelveData",
                    is_delayed=True,
                    delay_minutes=15,
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                )
        except Exception as exc:
            return QuoteResult(symbol=symbol, available=False, data_source="TwelveData", message=str(exc))

    async def _fetch_twelvedata_candles(self, symbol: str, timeframe: str, limit: int) -> list[CandleBar]:
        tf_map = {"1m": "1min", "5m": "5min", "15m": "15min", "1h": "1h", "4h": "4h", "1d": "1day"}
        interval = tf_map.get(timeframe, "1day")
        url = f"https://api.twelvedata.com/time_series?symbol={symbol}&interval={interval}&outputsize={limit}&apikey={self.settings.TWELVE_DATA_API_KEY}"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.get(url)
                values = r.json().get("values") or []
                bars = []
                for row in reversed(values):
                    bars.append(
                        CandleBar(
                            timestamp=row["datetime"],
                            open=float(row["open"]),
                            high=float(row["high"]),
                            low=float(row["low"]),
                            close=float(row["close"]),
                            volume=float(row.get("volume") or 0.0),
                        )
                    )
                return bars
        except Exception:
            return []

    async def _fetch_finnhub_quote(self, symbol: str) -> QuoteResult:
        url = f"https://finnhub.io/api/v1/quote?symbol={symbol}&token={self.settings.FINNHUB_API_KEY}"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.get(url)
                d = r.json()
                if not d.get("c"):
                    return QuoteResult(symbol=symbol, available=False, data_source="Finnhub")
                return QuoteResult(
                    symbol=symbol,
                    available=True,
                    price=float(d["c"]),
                    change_pct=float(d.get("dp") or 0.0),
                    data_source="Finnhub",
                    is_delayed=False,
                    delay_minutes=0,
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                )
        except Exception as exc:
            return QuoteResult(symbol=symbol, available=False, data_source="Finnhub", message=str(exc))

    async def _fetch_alphavantage_quote(self, symbol: str) -> QuoteResult:
        url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={self.settings.ALPHA_VANTAGE_API_KEY}"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.get(url)
                q = r.json().get("Global Quote") or {}
                if "05. price" not in q:
                    return QuoteResult(symbol=symbol, available=False, data_source="AlphaVantage")
                chg = str(q.get("10. change percent", "0")).replace("%", "")
                return QuoteResult(
                    symbol=symbol,
                    available=True,
                    price=float(q["05. price"]),
                    change_pct=float(chg or 0.0),
                    volume=float(q.get("06. volume") or 0.0),
                    data_source="AlphaVantage",
                    is_delayed=True,
                    delay_minutes=15,
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                )
        except Exception as exc:
            return QuoteResult(symbol=symbol, available=False, data_source="AlphaVantage", message=str(exc))

    async def _fetch_yahoo_quote(self, symbol: str) -> QuoteResult:
        y_sym = YAHOO_SYMBOL_MAP.get(symbol, f"{symbol}=X" if (len(symbol) == 6 and symbol.isalpha() and symbol.isupper() and symbol not in ("NIFTY",)) else symbol)
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{y_sym}?interval=1d&range=5d"
        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "Mozilla/5.0"}) as client:
                r = await client.get(url)
                lat = (time.perf_counter() - t0) * 1000
                if r.status_code != 200:
                    health_monitor.record("Yahoo Finance", False, lat, error_msg=f"HTTP {r.status_code} for {y_sym}")
                    return QuoteResult(symbol=symbol, available=False, data_source="Yahoo Finance")
                res = (r.json().get("chart", {}).get("result") or [None])[0]
                if not res:
                    health_monitor.record("Yahoo Finance", False, lat, error_msg=f"Empty chart result for {y_sym}")
                    return QuoteResult(symbol=symbol, available=False, data_source="Yahoo Finance")
                meta = res.get("meta", {})
                price = meta.get("regularMarketPrice")
                prev_close = meta.get("chartPreviousClose") or meta.get("previousClose")
                if price is None:
                    health_monitor.record("Yahoo Finance", False, lat, error_msg=f"Missing regularMarketPrice for {y_sym}")
                    return QuoteResult(symbol=symbol, available=False, data_source="Yahoo Finance")
                rmt = meta.get("regularMarketTime")
                prov_ts = datetime.fromtimestamp(rmt, tz=timezone.utc).isoformat() if rmt else None
                age_s, fresh = compute_freshness(prov_ts, is_delayed=True)
                health_monitor.record("Yahoo Finance", True, lat, data_age_seconds=age_s, is_delayed=True)
                chg_pct = ((float(price) - float(prev_close)) / float(prev_close) * 100.0) if prev_close else 0.0
                chg_abs = (float(price) - float(prev_close)) if prev_close else None
                return QuoteResult(
                    symbol=symbol,
                    available=True,
                    price=float(price),
                    change_pct=round(chg_pct, 2),
                    change_abs=round(chg_abs, 4) if chg_abs is not None else None,
                    previous_close=float(prev_close) if prev_close is not None else None,
                    open_price=float(meta.get("regularMarketOpen")) if meta.get("regularMarketOpen") is not None else None,
                    day_high=float(meta.get("regularMarketDayHigh")) if meta.get("regularMarketDayHigh") is not None else None,
                    day_low=float(meta.get("regularMarketDayLow")) if meta.get("regularMarketDayLow") is not None else None,
                    fifty_two_week_high=float(meta.get("fiftyTwoWeekHigh")) if meta.get("fiftyTwoWeekHigh") is not None else None,
                    fifty_two_week_low=float(meta.get("fiftyTwoWeekLow")) if meta.get("fiftyTwoWeekLow") is not None else None,
                    volume=float(meta.get("regularMarketVolume") or 0.0),
                    data_source="Yahoo Finance",
                    is_delayed=True,
                    delay_minutes=15,
                    provider_timestamp=prov_ts,
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                    data_age_seconds=age_s,
                    freshness_status=fresh,
                )
        except Exception as exc:
            health_monitor.record("Yahoo Finance", False, (time.perf_counter() - t0) * 1000, error_msg=str(exc))
            return QuoteResult(symbol=symbol, available=False, data_source="Yahoo Finance", message=str(exc))

    async def _fetch_yahoo_candles(self, symbol: str, timeframe: str, limit: int) -> list[CandleBar]:
        y_sym = YAHOO_SYMBOL_MAP.get(symbol, f"{symbol}=X" if (len(symbol) == 6 and symbol.isalpha() and symbol.isupper()) else symbol)
        tf_cfg = {
            "1m": ("1m", "1d"),
            "5m": ("5m", "5d"),
            "15m": ("15m", "5d"),
            "30m": ("30m", "1mo"),
            "1h": ("1h", "1mo"),
            "4h": ("1h", "3mo"),
            "1d": ("1d", "6mo"),
            "1wk": ("1wk", "2y"),
            "1mo": ("1d", "1mo"),
            "3mo": ("1d", "3mo"),
            "6mo": ("1d", "6mo"),
            "1y": ("1d", "1y"),
            "5y": ("1wk", "5y"),
            "max": ("1mo", "max"),
        }
        interval, rng = tf_cfg.get(timeframe, ("1d", "6mo"))
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{y_sym}?interval={interval}&range={rng}"
        try:
            async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": "Mozilla/5.0"}) as client:
                r = await client.get(url)
                if r.status_code != 200:
                    return []
                res = (r.json().get("chart", {}).get("result") or [None])[0]
                if not res:
                    return []
                timestamps = res.get("timestamp") or []
                quote = (res.get("indicators", {}).get("quote") or [{}])[0]
                opens = quote.get("open") or []
                highs = quote.get("high") or []
                lows = quote.get("low") or []
                closes = quote.get("close") or []
                vols = quote.get("volume") or []
                bars = []
                for i, ts in enumerate(timestamps):
                    o, h, l, c = opens[i], highs[i], lows[i], closes[i]
                    if o is None or h is None or l is None or c is None:
                        continue
                    v = vols[i] if i < len(vols) and vols[i] is not None else 0.0
                    bars.append(
                        CandleBar(
                            timestamp=datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(),
                            open=float(o),
                            high=float(h),
                            low=float(l),
                            close=float(c),
                            volume=float(v),
                        )
                    )
                return bars[-limit:]
        except Exception:
            return []

    async def fetch_asset_news(self, symbol: str, name: str = "") -> list[dict[str, Any]]:
        queries = [YAHOO_SYMBOL_MAP.get(symbol, symbol)]
        if name:
            queries.append(name)
        for query in queries:
            url = f"https://query1.finance.yahoo.com/v1/finance/search?q={query}&quotesCount=0&newsCount=6"
            try:
                async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "Mozilla/5.0"}) as client:
                    r = await client.get(url)
                    if r.status_code != 200:
                        continue
                    items = r.json().get("news") or []
                    if items:
                        out = []
                        for item in items:
                            pub_ts = item.get("providerPublishTime")
                            out.append({
                                "title": item.get("title", ""),
                                "publisher": item.get("publisher", "Unknown"),
                                "link": item.get("link", ""),
                                "published_at": datetime.fromtimestamp(pub_ts, tz=timezone.utc).isoformat() if pub_ts else None,
                            })
                        return out
            except Exception:
                continue
        return []

    async def fetch_global_news(self, category: str = "all") -> list[dict[str, Any]]:
        cat_queries = {
            "all": ["SPY", "NVDA", "BTC-USD", "GC=F"],
            "equities": ["SPY", "QQQ", "NVDA", "AAPL"],
            "macro": ["^TNX", "TLT", "EURUSD=X"],
            "crypto": ["Bitcoin", "Ethereum", "Solana"],
            "commodities": ["GC=F", "CL=F", "SI=F"],
        }
        queries = cat_queries.get(category, cat_queries["all"])
        seen_links: set[str] = set()
        articles: list[dict[str, Any]] = []
        async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "Mozilla/5.0"}) as client:
            for q in queries:
                url = f"https://query1.finance.yahoo.com/v1/finance/search?q={q}&quotesCount=0&newsCount=6"
                try:
                    r = await client.get(url)
                    if r.status_code != 200:
                        continue
                    for item in r.json().get("news") or []:
                        link = item.get("link", "")
                        if not link or link in seen_links:
                            continue
                        seen_links.add(link)
                        pub_ts = item.get("providerPublishTime")
                        articles.append({
                            "title": item.get("title", ""),
                            "publisher": item.get("publisher", "Unknown"),
                            "link": link,
                            "category": category if category != "all" else q.split()[0],
                            "published_at": datetime.fromtimestamp(pub_ts, tz=timezone.utc).isoformat() if pub_ts else None,
                            "data_source": "Yahoo Finance News",
                        })
                except Exception:
                    continue
        articles.sort(key=lambda x: x["published_at"] or "", reverse=True)
        return articles[:20]


market_data_router = MarketDataRouter()
