from datetime import date, datetime, time, timezone
from sqlalchemy.orm import Session
from app.models import AssetClass, EconomicEvent, Exchange, Instrument, MarketHoliday


EXCHANGES = [
    {"code": "NSE", "name": "National Stock Exchange of India", "country": "India", "timezone": "Asia/Kolkata", "currency": "INR", "is_24_7": False, "open_time": time(9, 15), "close_time": time(15, 30), "pre_market_open": time(9, 0), "post_market_close": time(16, 0)},
    {"code": "BSE", "name": "Bombay Stock Exchange", "country": "India", "timezone": "Asia/Kolkata", "currency": "INR", "is_24_7": False, "open_time": time(9, 15), "close_time": time(15, 30), "pre_market_open": time(9, 0), "post_market_close": time(16, 0)},
    {"code": "NYSE", "name": "New York Stock Exchange", "country": "United States", "timezone": "America/New_York", "currency": "USD", "is_24_7": False, "open_time": time(9, 30), "close_time": time(16, 0), "pre_market_open": time(4, 0), "post_market_close": time(20, 0)},
    {"code": "NASDAQ", "name": "NASDAQ Stock Market", "country": "United States", "timezone": "America/New_York", "currency": "USD", "is_24_7": False, "open_time": time(9, 30), "close_time": time(16, 0), "pre_market_open": time(4, 0), "post_market_close": time(20, 0)},
    {"code": "LSE", "name": "London Stock Exchange", "country": "United Kingdom", "timezone": "Europe/London", "currency": "GBP", "is_24_7": False, "open_time": time(8, 0), "close_time": time(16, 30), "pre_market_open": time(5, 5), "post_market_close": time(17, 15)},
    {"code": "TSE", "name": "Tokyo Stock Exchange", "country": "Japan", "timezone": "Asia/Tokyo", "currency": "JPY", "is_24_7": False, "open_time": time(9, 0), "close_time": time(15, 30), "pre_market_open": time(8, 0), "post_market_close": time(15, 30)},
    {"code": "HKEX", "name": "Hong Kong Exchanges", "country": "Hong Kong", "timezone": "Asia/Hong_Kong", "currency": "HKD", "is_24_7": False, "open_time": time(9, 30), "close_time": time(16, 0), "pre_market_open": time(9, 0), "post_market_close": time(16, 10)},
    {"code": "SSE", "name": "Shanghai Stock Exchange", "country": "China", "timezone": "Asia/Shanghai", "currency": "CNY", "is_24_7": False, "open_time": time(9, 30), "close_time": time(15, 0), "pre_market_open": time(9, 15), "post_market_close": time(15, 30)},
    {"code": "XETRA", "name": "Deutsche Boerse Xetra", "country": "Germany", "timezone": "Europe/Berlin", "currency": "EUR", "is_24_7": False, "open_time": time(9, 0), "close_time": time(17, 30), "pre_market_open": time(8, 0), "post_market_close": time(20, 0)},
    {"code": "CRYPTO", "name": "Global Crypto Spot", "country": "Global", "timezone": "UTC", "currency": "USD", "is_24_7": True, "open_time": None, "close_time": None, "pre_market_open": None, "post_market_close": None},
    {"code": "FOREX", "name": "Global FX Interbank", "country": "Global", "timezone": "America/New_York", "currency": "USD", "is_24_7": True, "open_time": None, "close_time": None, "pre_market_open": None, "post_market_close": None},
    {"code": "COMEX", "name": "CME / COMEX Commodities", "country": "United States", "timezone": "America/Chicago", "currency": "USD", "is_24_7": False, "open_time": time(8, 20), "close_time": time(13, 30), "pre_market_open": time(6, 0), "post_market_close": time(17, 0)},
]

ASSET_CLASSES = [
    {"code": "equities", "name": "Global Equities", "description": "Listed common stocks across global exchanges"},
    {"code": "etfs", "name": "ETFs", "description": "Exchange-traded funds covering indices, sectors, bonds, and commodities"},
    {"code": "crypto", "name": "Cryptocurrency", "description": "Digital assets and layer-1/layer-2 tokens"},
    {"code": "forex", "name": "Forex", "description": "Major, minor, and exotic currency pairs"},
    {"code": "commodities", "name": "Commodities", "description": "Precious metals, energy, and industrial commodities"},
    {"code": "indices", "name": "Indices", "description": "Benchmark equity and volatility indices"},
    {"code": "bonds", "name": "Bonds & Fixed Income", "description": "Sovereign treasuries, corporate bonds, and yield benchmarks"},
    {"code": "options_futures", "name": "Options & Futures", "description": "Listed derivatives, futures basis, and options chains"},
    {"code": "money_market", "name": "Money Market", "description": "Treasury bills, short-term rates, and money market instruments"},
    {"code": "mutual_funds", "name": "Mutual Funds", "description": "Open-ended index and actively managed mutual funds"},
]

INSTRUMENTS = [
    # Equities
    ("RELIANCE.NS", "Reliance Industries Ltd", "NSE", "equities", "INR", "INR", "Energy", "India", {}),
    ("HDFCBANK.NS", "HDFC Bank Ltd", "NSE", "equities", "INR", "INR", "Financials", "India", {}),
    ("INFY.NS", "Infosys Ltd", "NSE", "equities", "INR", "INR", "Technology", "India", {}),
    ("TCS.BO", "Tata Consultancy Services", "BSE", "equities", "INR", "INR", "Technology", "India", {}),
    ("AAPL", "Apple Inc.", "NASDAQ", "equities", "USD", "USD", "Technology", "United States", {}),
    ("NVDA", "NVIDIA Corporation", "NASDAQ", "equities", "USD", "USD", "Semiconductors", "United States", {}),
    ("MSFT", "Microsoft Corporation", "NASDAQ", "equities", "USD", "USD", "Technology", "United States", {}),
    ("JPM", "JPMorgan Chase & Co.", "NYSE", "equities", "USD", "USD", "Financials", "United States", {}),
    ("AZN.L", "AstraZeneca PLC", "LSE", "equities", "GBP", "GBP", "Healthcare", "United Kingdom", {}),
    ("7203.T", "Toyota Motor Corp", "TSE", "equities", "JPY", "JPY", "Automotive", "Japan", {}),
    ("0700.HK", "Tencent Holdings Ltd", "HKEX", "equities", "HKD", "HKD", "Technology", "Hong Kong", {}),
    # ETFs
    ("SPY", "SPDR S&P 500 ETF Trust", "NYSE", "etfs", "USD", "USD", "Index ETF", "United States", {"issuer": "State Street", "benchmark": "S&P 500 Index", "category": "Large Blend"}),
    ("QQQ", "Invesco QQQ Trust", "NASDAQ", "etfs", "USD", "USD", "Index ETF", "United States", {"issuer": "Invesco", "benchmark": "NASDAQ-100 Index", "category": "Large Growth"}),
    ("NIFTYBEES.NS", "Nippon India ETF Nifty 50 BeES", "NSE", "etfs", "INR", "INR", "Index ETF", "India", {"issuer": "Nippon India", "benchmark": "NIFTY 50 TRI", "category": "India Large Cap"}),
    ("GLD", "SPDR Gold Shares", "NYSE", "etfs", "USD", "USD", "Commodity ETF", "United States", {"issuer": "State Street", "benchmark": "LBMA Gold Price", "category": "Precious Metals"}),
    ("TLT", "iShares 20+ Year Treasury Bond ETF", "NASDAQ", "etfs", "USD", "USD", "Bond ETF", "United States", {"issuer": "BlackRock iShares", "benchmark": "ICE U.S. Treasury 20+ Year", "category": "Long Government"}),
    # Crypto
    ("BTC-USD", "Bitcoin", "CRYPTO", "crypto", "BTC", "USD", "Layer 1", "Global", {"coingecko_id": "bitcoin"}),
    ("ETH-USD", "Ethereum", "CRYPTO", "crypto", "ETH", "USD", "Layer 1", "Global", {"coingecko_id": "ethereum"}),
    ("SOL-USD", "Solana", "CRYPTO", "crypto", "SOL", "USD", "Layer 1", "Global", {"coingecko_id": "solana"}),
    ("XRP-USD", "XRP", "CRYPTO", "crypto", "XRP", "USD", "Payments", "Global", {"coingecko_id": "ripple"}),
    # Forex
    ("EURUSD", "EUR / USD", "FOREX", "forex", "EUR", "USD", "Major Pair", "Global", {"pip_size": 0.0001}),
    ("GBPUSD", "GBP / USD", "FOREX", "forex", "GBP", "USD", "Major Pair", "Global", {"pip_size": 0.0001}),
    ("USDJPY", "USD / JPY", "FOREX", "forex", "USD", "JPY", "Major Pair", "Global", {"pip_size": 0.01}),
    ("USDINR", "USD / INR", "FOREX", "forex", "USD", "INR", "Emerging Pair", "India", {"pip_size": 0.0025}),
    # Commodities
    ("XAUUSD", "Gold Spot / Futures", "COMEX", "commodities", "XAU", "USD", "Precious Metals", "Global", {"unit": "oz"}),
    ("XAGUSD", "Silver Spot / Futures", "COMEX", "commodities", "XAG", "USD", "Precious Metals", "Global", {"unit": "oz"}),
    ("WTI", "Crude Oil WTI", "COMEX", "commodities", "WTI", "USD", "Energy", "United States", {"unit": "bbl"}),
    ("NG", "Natural Gas", "COMEX", "commodities", "NG", "USD", "Energy", "United States", {"unit": "MMBtu"}),
    ("HG", "Copper High Grade", "COMEX", "commodities", "HG", "USD", "Industrial Metals", "Global", {"unit": "lb"}),
    # Indices
    ("^NSEI", "NIFTY 50", "NSE", "indices", "INR", "INR", "Benchmark Index", "India", {}),
    ("^NSEBANK", "BANK NIFTY", "NSE", "indices", "INR", "INR", "Sector Index", "India", {}),
    ("^BSESN", "BSE SENSEX", "BSE", "indices", "INR", "INR", "Benchmark Index", "India", {}),
    ("^GSPC", "S&P 500", "NYSE", "indices", "USD", "USD", "Benchmark Index", "United States", {}),
    ("^NDX", "NASDAQ 100", "NASDAQ", "indices", "USD", "USD", "Benchmark Index", "United States", {}),
    ("^DJI", "Dow Jones Industrial Average", "NYSE", "indices", "USD", "USD", "Benchmark Index", "United States", {}),
    ("^FTSE", "FTSE 100", "LSE", "indices", "GBP", "GBP", "Benchmark Index", "United Kingdom", {}),
    ("^GDAXI", "DAX 40", "XETRA", "indices", "EUR", "EUR", "Benchmark Index", "Germany", {}),
    ("^N225", "Nikkei 225", "TSE", "indices", "JPY", "JPY", "Benchmark Index", "Japan", {}),
    # Bonds & Fixed Income
    ("US10Y", "US 10-Year Treasury Note", "NYSE", "bonds", "USD", "USD", "Sovereign", "United States", {"issuer": "U.S. Department of the Treasury", "bond_type": "Government Sovereign", "face_value": 1000.0, "coupon_rate_pct": 4.25, "years_to_maturity": 10.0, "coupon_frequency": 2, "credit_rating": "AA+ / Aaa (Moody's)"}),
    ("US05Y", "US 5-Year Treasury Yield", "NYSE", "bonds", "USD", "USD", "Sovereign", "United States", {"issuer": "U.S. Department of the Treasury", "bond_type": "Government Sovereign", "face_value": 1000.0, "coupon_rate_pct": 4.15, "years_to_maturity": 5.0, "coupon_frequency": 2, "credit_rating": "AA+ / Aaa (Moody's)"}),
    ("US30Y", "US 30-Year Treasury Yield", "NYSE", "bonds", "USD", "USD", "Sovereign", "United States", {"issuer": "U.S. Department of the Treasury", "bond_type": "Government Sovereign", "face_value": 1000.0, "coupon_rate_pct": 4.50, "years_to_maturity": 30.0, "coupon_frequency": 2, "credit_rating": "AA+ / Aaa (Moody's)"}),
    ("US02Y", "US 2-Year Treasury Note", "NYSE", "bonds", "USD", "USD", "Sovereign", "United States", {"issuer": "U.S. Department of the Treasury", "bond_type": "Government Sovereign", "face_value": 1000.0, "coupon_rate_pct": 4.10, "years_to_maturity": 2.0, "coupon_frequency": 2, "credit_rating": "AA+ / Aaa (Moody's)"}),
    ("IN10Y", "India 10-Year G-Sec Benchmark", "NSE", "bonds", "INR", "INR", "Sovereign", "India", {"issuer": "Government of India", "bond_type": "Sovereign G-Sec", "face_value": 100.0, "coupon_rate_pct": 6.79, "years_to_maturity": 10.0, "coupon_frequency": 2, "credit_rating": "BBB- / Baa3"}),
    # Options & Futures
    ("ES1!", "E-Mini S&P 500 Futures", "COMEX", "options_futures", "USD", "USD", "Index Futures", "United States", {"contract_multiplier": 50}),
    ("NIFTY-FUT", "NIFTY 50 Near-Month Futures", "NSE", "options_futures", "INR", "INR", "Index Futures", "India", {"lot_size": 75}),
    # Money Market
    ("US3M-TBILL", "US 3-Month Treasury Bill", "NYSE", "money_market", "USD", "USD", "T-Bill", "United States", {"maturity": "3M"}),
    ("IN91D-TBILL", "India 91-Day Treasury Bill", "NSE", "money_market", "INR", "INR", "T-Bill", "India", {"maturity": "91D"}),
    # Mutual Funds
    ("VFIAX", "Vanguard 500 Index Fund Admiral", "NASDAQ", "mutual_funds", "USD", "USD", "Index Mutual Fund", "United States", {"expense_ratio": 0.04, "issuer": "Vanguard", "benchmark": "S&P 500 Index", "category": "Large Blend"}),
    ("VTSAX", "Vanguard Total Stock Market Index", "NASDAQ", "mutual_funds", "USD", "USD", "Index Mutual Fund", "United States", {"expense_ratio": 0.04, "issuer": "Vanguard", "benchmark": "CRSP US Total Market", "category": "Total Market"}),
]


def seed_reference_data(db: Session) -> None:
    ex_map: dict[str, Exchange] = {}
    for ex in EXCHANGES:
        existing = db.query(Exchange).filter(Exchange.code == ex["code"]).first()
        if not existing:
            existing = Exchange(**ex)
            db.add(existing)
            db.flush()
        ex_map[str(ex["code"])] = existing

    ac_map: dict[str, AssetClass] = {}
    for ac in ASSET_CLASSES:
        existing = db.query(AssetClass).filter(AssetClass.code == ac["code"]).first()
        if not existing:
            existing = AssetClass(**ac)
            db.add(existing)
            db.flush()
        ac_map[ac["code"]] = existing

    for sym, name, ex_code, ac_code, base, quote, sector, country, meta in INSTRUMENTS:
        existing_inst = db.query(Instrument).filter(Instrument.symbol == sym).first()
        if not existing_inst:
            db.add(
                Instrument(
                    symbol=sym,
                    name=name,
                    exchange_id=ex_map[ex_code].id,
                    asset_class_id=ac_map[ac_code].id,
                    base_currency=base,
                    quote_currency=quote,
                    sector=sector,
                    country=country,
                    asset_status="Active",
                    metadata_json=meta,
                )
            )
        else:
            if existing_inst.asset_status == "active":
                existing_inst.asset_status = "Active"
            if existing_inst.data_provider == "bootstrap_reference" and existing_inst.metadata_json:
                cleaned = {k: v for k, v in existing_inst.metadata_json.items() if k not in ("pe_ratio", "market_cap_bn", "expense_ratio", "aum_bn")}
                existing_inst.metadata_json = cleaned

    # Seed sample exchange holidays (2026)
    holidays = [
        ("NSE", date(2026, 1, 26), "Republic Day"),
        ("NSE", date(2026, 8, 15), "Independence Day"),
        ("NSE", date(2026, 10, 2), "Mahatma Gandhi Jayanti"),
        ("NSE", date(2026, 12, 25), "Christmas"),
        ("NYSE", date(2026, 1, 1), "New Year's Day"),
        ("NYSE", date(2026, 7, 4), "Independence Day"),
        ("NYSE", date(2026, 11, 26), "Thanksgiving Day"),
        ("NYSE", date(2026, 12, 25), "Christmas Day"),
        ("NASDAQ", date(2026, 12, 25), "Christmas Day"),
        ("LSE", date(2026, 12, 25), "Christmas Day"),
        ("TSE", date(2026, 1, 1), "New Year's Day"),
    ]
    for ex_code, h_date, h_name in holidays:
        ex = ex_map.get(ex_code)
        if ex and not db.query(MarketHoliday).filter(MarketHoliday.exchange_id == ex.id, MarketHoliday.holiday_date == h_date).first():
            db.add(MarketHoliday(exchange_id=ex.id, holiday_date=h_date, name=h_name, is_full_day=True))

    # Seed macro calendar events if empty
    if db.query(EconomicEvent).count() == 0:
        events = [
            ("FOMC Interest Rate Decision", "United States", "USD", "High", datetime(2026, 12, 16, 19, 0, tzinfo=timezone.utc), None, "4.25%", "4.50%"),
            ("US CPI YoY Inflation Report", "United States", "USD", "High", datetime(2026, 12, 10, 13, 30, tzinfo=timezone.utc), None, "2.6%", "2.7%"),
            ("RBI Monetary Policy Decision", "India", "INR", "High", datetime(2026, 12, 6, 4, 30, tzinfo=timezone.utc), None, "6.25%", "6.50%"),
            ("US Non-Farm Payrolls", "United States", "USD", "High", datetime(2026, 12, 4, 13, 30, tzinfo=timezone.utc), None, "185K", "178K"),
            ("ECB Policy Rate Statement", "Eurozone", "EUR", "High", datetime(2026, 12, 12, 13, 15, tzinfo=timezone.utc), None, "3.00%", "3.25%"),
            ("BoJ Monetary Policy Summary", "Japan", "JPY", "Medium", datetime(2026, 12, 19, 3, 0, tzinfo=timezone.utc), None, "0.25%", "0.25%"),
        ]
        for title, country, ccy, impact, dt, actual, forecast, prev in events:
            db.add(EconomicEvent(title=title, country=country, currency=ccy, impact=impact, event_time_utc=dt, actual=actual, forecast=forecast, previous=prev))

    db.commit()
