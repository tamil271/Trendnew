from datetime import datetime, timezone
from typing import Any
import httpx
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models import AssetClass, AssetSyncLog, Exchange, Instrument, MarketData


YAHOO_EXCHANGE_MAP = {
    "NMS": "NASDAQ",
    "NGM": "NASDAQ",
    "NCM": "NASDAQ",
    "NYQ": "NYSE",
    "PCX": "NYSE",
    "ASE": "NYSE",
    "NSI": "NSE",
    "BSE": "BSE",
    "BOM": "BSE",
    "LSE": "LSE",
    "JPX": "TSE",
    "HKG": "HKEX",
    "SHH": "SSE",
    "GER": "XETRA",
    "CCC": "CRYPTO",
    "CCY": "FOREX",
    "CMX": "COMEX",
    "NYM": "COMEX",
}

YAHOO_TYPE_MAP = {
    "EQUITY": "equities",
    "ETF": "etfs",
    "MUTUALFUND": "mutual_funds",
    "INDEX": "indices",
    "CURRENCY": "forex",
    "CRYPTOCURRENCY": "crypto",
    "FUTURE": "options_futures",
}


def _get_or_default_exchange(db: Session, code: str) -> Exchange:
    ex = db.query(Exchange).filter(Exchange.code == code).first()
    if ex:
        return ex
    return db.query(Exchange).filter(Exchange.code == "NYSE").first() or db.query(Exchange).first()  # type: ignore[return-value]


VALID_ASSET_STATUSES = {
    "Discovered",
    "Pending verification",
    "Verified",
    "Active",
    "active",
    "Suspended",
    "Delisted",
    "Expired",
}


def _upsert_instrument(
    db: Session,
    symbol: str,
    name: str,
    exchange_code: str,
    asset_class_code: str,
    provider: str,
    currency: str = "USD",
    country: str = "Global",
    sector: str = "General",
    industry: str = "",
    isin: str | None = None,
    figi: str | None = None,
    provider_id: str | None = None,
    issuer: str | None = None,
    bond_maturity: str | None = None,
    coupon_rate: float | None = None,
    initial_status: str = "Active",
    metadata_updates: dict[str, Any] | None = None,
) -> tuple[Instrument, bool]:
    """Upsert normalized instrument with ISIN/FIGI/Exchange+Symbol duplicate checks."""
    if not symbol or not symbol.strip() or not name or not name.strip():
        raise ValueError("Asset symbol and name are required")

    now = datetime.now(timezone.utc)
    ac = db.query(AssetClass).filter(AssetClass.code == asset_class_code).first()
    if not ac:
        ac = db.query(AssetClass).first()
    ex = _get_or_default_exchange(db, exchange_code)

    # Duplicate check by ISIN -> FIGI -> (exchange_id, symbol) -> symbol
    existing = None
    if isin:
        existing = db.query(Instrument).filter(Instrument.isin == isin).first()
    if not existing and figi:
        existing = db.query(Instrument).filter(Instrument.figi == figi).first()
    if not existing:
        existing = db.query(Instrument).filter(Instrument.exchange_id == ex.id, Instrument.symbol == symbol).first()
    if not existing:
        existing = db.query(Instrument).filter(Instrument.symbol == symbol).first()

    if existing:
        if name:
            existing.name = name
        if sector and sector != "General":
            existing.sector = sector
        if industry:
            existing.industry = industry
        if country and country != "Global":
            existing.country = country
        if isin:
            existing.isin = isin
        if figi:
            existing.figi = figi
        if provider_id:
            existing.provider_id = provider_id
        if issuer:
            existing.issuer = issuer
        if bond_maturity:
            existing.bond_maturity = bond_maturity
        if coupon_rate is not None:
            existing.coupon_rate = coupon_rate
        existing.data_provider = provider
        existing.last_synced_at = now
        if metadata_updates:
            merged = dict(existing.metadata_json or {})
            merged.update({k: v for k, v in metadata_updates.items() if v is not None})
            existing.metadata_json = merged
        return existing, False

    inst = Instrument(
        symbol=symbol.strip(),
        name=name.strip(),
        exchange_id=ex.id,
        asset_class_id=ac.id,  # type: ignore[union-attr]
        base_currency=currency,
        quote_currency=currency,
        sector=sector or "General",
        industry=industry or "",
        country=country or ex.country,
        isin=isin,
        figi=figi,
        provider_id=provider_id,
        issuer=issuer,
        bond_maturity=bond_maturity,
        coupon_rate=coupon_rate,
        asset_status=initial_status if initial_status in VALID_ASSET_STATUSES else "Pending verification",
        data_provider=provider,
        discovered_at=now,
        verified_at=now if initial_status in ("Verified", "Active") else None,
        last_synced_at=now,
        metadata_json=metadata_updates or {},
    )
    db.add(inst)
    db.flush()
    return inst, True


def transition_asset_status(db: Session, symbol: str, new_status: str) -> Instrument | None:
    if new_status not in VALID_ASSET_STATUSES:
        raise ValueError(f"Invalid asset status: {new_status}")
    inst = db.query(Instrument).filter(Instrument.symbol == symbol).first()
    if not inst:
        return None
    inst.asset_status = new_status
    if new_status in ("Verified", "Active"):
        inst.verified_at = datetime.now(timezone.utc)
        inst.is_active = True
    elif new_status in ("Delisted", "Expired", "Suspended"):
        # Preserve historical records; mark is_active=False for delisted/expired
        inst.is_active = new_status == "Suspended"
    db.commit()
    db.refresh(inst)
    return inst


async def sync_coingecko_assets(db: Session, page: int = 1, per_page: int = 20) -> dict[str, Any]:
    settings = get_settings()
    headers = {"x-cg-demo-api-key": settings.COINGECKO_API_KEY} if settings.COINGECKO_API_KEY else {}
    url = f"https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page={per_page}&page={page}&sparkline=false"
    created, updated = 0, 0
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.get(url, headers=headers)
            if r.status_code != 200:
                msg = f"CoinGecko HTTP {r.status_code}"
                db.add(AssetSyncLog(provider="CoinGecko", asset_class="crypto", status="failed", error_message=msg))
                db.commit()
                return {"provider": "CoinGecko", "status": "failed", "error": msg}
            coins = r.json()
            now = datetime.now(timezone.utc)
            for c in coins:
                sym = f"{str(c['symbol']).upper()}-USD"
                inst, is_new = _upsert_instrument(
                    db=db,
                    symbol=sym,
                    name=c.get("name") or sym,
                    exchange_code="CRYPTO",
                    asset_class_code="crypto",
                    provider="CoinGecko",
                    currency="USD",
                    country="Global",
                    sector="Digital Assets",
                    provider_id=c.get("id"),
                    metadata_updates={"coingecko_id": c.get("id"), "market_cap_rank": c.get("market_cap_rank")},
                )
                if is_new:
                    created += 1
                else:
                    updated += 1
                if c.get("current_price") is not None:
                    md = db.query(MarketData).filter(MarketData.instrument_id == inst.id).first()
                    if md:
                        md.price = float(c["current_price"])
                        md.change_pct = float(c.get("price_change_percentage_24h") or 0.0)
                        md.volume = float(c.get("total_volume") or 0.0)
                        md.market_cap = float(c.get("market_cap") or 0.0)
                        md.data_source = "CoinGecko"
                        md.is_delayed = False
                        md.delay_minutes = 0
                        md.fetched_at = now
                    else:
                        db.add(MarketData(
                            instrument_id=inst.id,
                            price=float(c["current_price"]),
                            change_pct=float(c.get("price_change_percentage_24h") or 0.0),
                            volume=float(c.get("total_volume") or 0.0),
                            market_cap=float(c.get("market_cap") or 0.0),
                            data_source="CoinGecko",
                            is_delayed=False,
                            delay_minutes=0,
                            fetched_at=now,
                        ))
        db.add(AssetSyncLog(provider="CoinGecko", asset_class="crypto", status="success", records_created=created, records_updated=updated))
        db.commit()
        return {"provider": "CoinGecko", "status": "success", "created": created, "updated": updated}
    except Exception as exc:
        db.add(AssetSyncLog(provider="CoinGecko", asset_class="crypto", status="failed", error_message=str(exc)[:250]))
        db.commit()
        return {"provider": "CoinGecko", "status": "failed", "error": str(exc)}


async def sync_us_treasury_bonds(db: Session, page_size: int = 12) -> dict[str, Any]:
    url = f"https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query?sort=-issue_date&page[size]={page_size}"
    created, updated = 0, 0
    try:
        async with httpx.AsyncClient(timeout=12.0, headers={"User-Agent": "Mozilla/5.0"}) as client:
            r = await client.get(url)
            if r.status_code != 200:
                msg = f"US Treasury HTTP {r.status_code}"
                db.add(AssetSyncLog(provider="US Treasury Fiscal Data", asset_class="bonds", status="failed", error_message=msg))
                db.commit()
                return {"provider": "US Treasury Fiscal Data", "status": "failed", "error": msg}
            rows = r.json().get("data") or []
            for row in rows:
                cusip = row.get("cusip")
                sec_type = row.get("security_type") or "Treasury"
                term = row.get("security_term") or ""
                if not cusip:
                    continue
                sym = f"UST-{cusip}"
                name = f"US Treasury {term} {sec_type}".strip()
                ac_code = "money_market" if sec_type == "Bill" else "bonds"
                int_rate = row.get("int_rate")
                coupon = float(int_rate) if (int_rate and str(int_rate).replace(".", "", 1).isdigit()) else None
                inst, is_new = _upsert_instrument(
                    db=db,
                    symbol=sym,
                    name=name,
                    exchange_code="NYSE",
                    asset_class_code=ac_code,
                    provider="US Treasury Fiscal Data",
                    currency="USD",
                    country="United States",
                    sector="Sovereign Fixed Income",
                    provider_id=cusip,
                    issuer="U.S. Department of the Treasury",
                    bond_maturity=row.get("maturity_date"),
                    coupon_rate=coupon,
                    metadata_updates={
                        "cusip": cusip,
                        "security_type": sec_type,
                        "security_term": term,
                        "issue_date": row.get("issue_date"),
                        "maturity_date": row.get("maturity_date"),
                        "coupon_rate_pct": coupon,
                        "face_value": 100.0,
                        "high_yield": row.get("high_yield"),
                        "credit_rating": "AA+ / Aaa (Moody's)",
                    },
                )
                px_raw = row.get("price_per100") or row.get("avg_med_price") or row.get("high_price")
                if px_raw and str(px_raw).replace(".", "", 1).isdigit():
                    px_val = float(px_raw)
                    now = datetime.now(timezone.utc)
                    md = db.query(MarketData).filter(MarketData.instrument_id == inst.id).first()
                    if md:
                        md.price = px_val
                        md.data_source = "US Treasury Fiscal Data"
                        md.is_delayed = True
                        md.delay_minutes = 1440
                        md.fetched_at = now
                    else:
                        db.add(MarketData(
                            instrument_id=inst.id,
                            price=px_val,
                            change_pct=0.0,
                            volume=0.0,
                            data_source="US Treasury Fiscal Data",
                            is_delayed=True,
                            delay_minutes=1440,
                            fetched_at=now,
                        ))
                if is_new:
                    created += 1
                else:
                    updated += 1
        db.add(AssetSyncLog(provider="US Treasury Fiscal Data", asset_class="bonds", status="success", records_created=created, records_updated=updated))
        db.commit()
        return {"provider": "US Treasury Fiscal Data", "status": "success", "created": created, "updated": updated}
    except Exception as exc:
        db.add(AssetSyncLog(provider="US Treasury Fiscal Data", asset_class="bonds", status="failed", error_message=str(exc)[:250]))
        db.commit()
        return {"provider": "US Treasury Fiscal Data", "status": "failed", "error": str(exc)}


async def discover_and_sync_yahoo(db: Session, query: str, quotes_count: int = 12) -> dict[str, Any]:
    url = f"https://query1.finance.yahoo.com/v1/finance/search?q={query}&quotesCount={quotes_count}&newsCount=0"
    created, updated = 0, 0
    synced_items = []
    try:
        async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": "Mozilla/5.0"}) as client:
            r = await client.get(url)
            if r.status_code != 200:
                msg = f"Yahoo Search HTTP {r.status_code}"
                db.add(AssetSyncLog(provider="Yahoo Finance", asset_class="multi", status="failed", error_message=msg))
                db.commit()
                return {"provider": "Yahoo Finance", "status": "failed", "error": msg, "items": []}
            quotes = r.json().get("quotes") or []
            for q in quotes:
                sym = q.get("symbol")
                if not sym:
                    continue
                qtype = str(q.get("quoteType") or "EQUITY").upper()
                ac_code = YAHOO_TYPE_MAP.get(qtype, "equities")
                ex_code = YAHOO_EXCHANGE_MAP.get(str(q.get("exchange") or ""), "NYSE")
                name = q.get("longname") or q.get("shortname") or sym
                inst, is_new = _upsert_instrument(
                    db=db,
                    symbol=sym,
                    name=name,
                    exchange_code=ex_code,
                    asset_class_code=ac_code,
                    provider="Yahoo Finance",
                    currency="INR" if ex_code in ("NSE", "BSE") else "USD",
                    country="India" if ex_code in ("NSE", "BSE") else "Global",
                    sector=q.get("sector") or "General",
                    industry=q.get("industry") or "",
                    provider_id=sym,
                )
                if is_new:
                    created += 1
                else:
                    updated += 1
                synced_items.append({"symbol": inst.symbol, "name": inst.name, "asset_class": ac_code, "exchange": ex_code})
        db.add(AssetSyncLog(provider="Yahoo Finance", asset_class="multi", status="success", records_created=created, records_updated=updated))
        db.commit()
        return {"provider": "Yahoo Finance", "status": "success", "created": created, "updated": updated, "items": synced_items}
    except Exception as exc:
        db.add(AssetSyncLog(provider="Yahoo Finance", asset_class="multi", status="failed", error_message=str(exc)[:250]))
        db.commit()
        return {"provider": "Yahoo Finance", "status": "failed", "error": str(exc), "items": []}


async def sync_frankfurter_forex(db: Session) -> dict[str, Any]:
    """Dynamically sync major, minor, and exotic FX pairs from the ECB-backed Frankfurter API."""
    created, updated = 0, 0
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            r_rates = await client.get("https://api.frankfurter.app/latest?from=USD")
            r_names = await client.get("https://api.frankfurter.app/currencies")
            if r_rates.status_code != 200:
                msg = f"Frankfurter HTTP {r_rates.status_code}"
                db.add(AssetSyncLog(provider="Frankfurter (ECB)", asset_class="forex", status="failed", error_message=msg))
                db.commit()
                return {"provider": "Frankfurter (ECB)", "status": "failed", "error": msg}

            rates_data = r_rates.json()
            rates: dict[str, float] = rates_data.get("rates") or {}
            names: dict[str, str] = r_names.json() if r_names.status_code == 200 else {}
            now = datetime.now(timezone.utc)
            inverted_bases = {"EUR", "GBP", "AUD", "NZD"}

            for ccy, rate in rates.items():
                if ccy in inverted_bases and rate > 0:
                    sym = f"{ccy}USD"
                    base, quote = ccy, "USD"
                    px = round(1.0 / float(rate), 6)
                else:
                    sym = f"USD{ccy}"
                    base, quote = "USD", ccy
                    px = round(float(rate), 6)

                ccy_name = names.get(ccy, ccy)
                label = f"{base} / {quote} ({ccy_name})"
                inst, is_new = _upsert_instrument(
                    db=db,
                    symbol=sym,
                    name=label,
                    exchange_code="FOREX",
                    asset_class_code="forex",
                    provider="Frankfurter (ECB)",
                    currency=quote,
                    country="Global",
                    sector="Major / Cross Pair",
                    provider_id=f"{sym}=X",
                    metadata_updates={"pip_size": 0.01 if quote == "JPY" else 0.0001, "ecb_date": rates_data.get("date")},
                )
                inst.base_currency = base
                inst.quote_currency = quote
                if is_new:
                    created += 1
                else:
                    updated += 1

                md = db.query(MarketData).filter(MarketData.instrument_id == inst.id).first()
                if md:
                    md.price = px
                    md.data_source = "Frankfurter (ECB)"
                    md.is_delayed = True
                    md.delay_minutes = 60
                    md.fetched_at = now
                else:
                    db.add(MarketData(
                        instrument_id=inst.id,
                        price=px,
                        change_pct=0.0,
                        volume=0.0,
                        data_source="Frankfurter (ECB)",
                        is_delayed=True,
                        delay_minutes=60,
                        fetched_at=now,
                    ))

        db.add(AssetSyncLog(provider="Frankfurter (ECB)", asset_class="forex", status="success", records_created=created, records_updated=updated))
        db.commit()
        return {"provider": "Frankfurter (ECB)", "status": "success", "created": created, "updated": updated}
    except Exception as exc:
        db.add(AssetSyncLog(provider="Frankfurter (ECB)", asset_class="forex", status="failed", error_message=str(exc)[:250]))
        db.commit()
        return {"provider": "Frankfurter (ECB)", "status": "failed", "error": str(exc)}
