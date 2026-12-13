from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session
from app.models import Exchange, MarketHoliday


def _combine_local(d: date, t: time, tz: ZoneInfo) -> datetime:
    return datetime(d.year, d.month, d.day, t.hour, t.minute, t.second, tzinfo=tz)


def _is_trading_day(d: date, holiday_dates: set[date]) -> bool:
    return d.weekday() < 5 and d not in holiday_dates


def compute_exchange_status(exchange: Exchange, holidays: list[MarketHoliday], now_utc: datetime | None = None, user_tz_name: str = "UTC") -> dict:
    now_utc = now_utc or datetime.now(timezone.utc)
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)

    ex_tz = ZoneInfo(exchange.timezone)
    try:
        user_tz = ZoneInfo(user_tz_name)
    except Exception:
        user_tz = ZoneInfo("UTC")

    local_now = now_utc.astimezone(ex_tz)
    user_now = now_utc.astimezone(user_tz)

    holiday_map = {h.holiday_date: h for h in holidays}
    full_holidays = {h.holiday_date for h in holidays if h.is_full_day}

    if exchange.is_24_7:
        return {
            "exchange_code": exchange.code,
            "exchange_name": exchange.name,
            "country": exchange.country,
            "timezone": exchange.timezone,
            "currency": exchange.currency,
            "status": "OPEN",
            "is_open": True,
            "session_label": "24/7 Continuous",
            "exchange_local_time": local_now.isoformat(),
            "user_local_time": user_now.isoformat(),
            "next_open_utc": None,
            "next_close_utc": None,
            "holiday_name": None,
            "upcoming_holidays": [
                {"date": h.holiday_date.isoformat(), "name": h.name}
                for h in sorted(holidays, key=lambda x: x.holiday_date)
                if h.holiday_date >= local_now.date()
            ][:5],
        }

    today = local_now.date()
    today_holiday = holiday_map.get(today)
    open_t = exchange.open_time or time(9, 30)
    close_t = (today_holiday.early_close_time if (today_holiday and not today_holiday.is_full_day and today_holiday.early_close_time) else exchange.close_time) or time(16, 0)
    pre_t = exchange.pre_market_open
    post_t = exchange.post_market_close

    status = "CLOSED"
    is_open = False
    session_label = "Closed"
    holiday_name = None

    if today in full_holidays:
        status = "HOLIDAY"
        session_label = f"Holiday ({today_holiday.name})"
        holiday_name = today_holiday.name
    elif today.weekday() >= 5:
        status = "WEEKEND"
        session_label = "Weekend"
    else:
        cur_t = local_now.timetz().replace(tzinfo=None)
        if open_t <= cur_t < close_t:
            status = "OPEN"
            is_open = True
            session_label = "Regular Session"
        elif pre_t and pre_t <= cur_t < open_t:
            status = "PRE_MARKET"
            session_label = "Pre-Market"
        elif post_t and close_t <= cur_t < post_t:
            status = "POST_MARKET"
            session_label = "Post-Market"
        else:
            status = "CLOSED"
            session_label = "After Hours / Closed"

    # Compute next_open_utc and next_close_utc
    next_open_utc = None
    next_close_utc = None

    if is_open:
        next_close_utc = _combine_local(today, close_t, ex_tz).astimezone(timezone.utc).isoformat()
    else:
        # Find next trading day opening
        search_date = today
        if _is_trading_day(today, full_holidays) and local_now.timetz().replace(tzinfo=None) < open_t:
            next_open_utc = _combine_local(today, open_t, ex_tz).astimezone(timezone.utc).isoformat()
        else:
            for offset in range(1, 15):
                cand = today + timedelta(days=offset)
                if _is_trading_day(cand, full_holidays):
                    next_open_utc = _combine_local(cand, open_t, ex_tz).astimezone(timezone.utc).isoformat()
                    break

    return {
        "exchange_code": exchange.code,
        "exchange_name": exchange.name,
        "country": exchange.country,
        "timezone": exchange.timezone,
        "currency": exchange.currency,
        "status": status,
        "is_open": is_open,
        "session_label": session_label,
        "exchange_local_time": local_now.isoformat(),
        "user_local_time": user_now.isoformat(),
        "next_open_utc": next_open_utc,
        "next_close_utc": next_close_utc,
        "holiday_name": holiday_name,
        "upcoming_holidays": [
            {"date": h.holiday_date.isoformat(), "name": h.name}
            for h in sorted(holidays, key=lambda x: x.holiday_date)
            if h.holiday_date >= today
        ][:5],
    }


def get_global_market_overview(db: Session, user_tz_name: str = "UTC", now_utc: datetime | None = None) -> list[dict]:
    exchanges = db.query(Exchange).order_by(Exchange.code).all()
    results = []
    for ex in exchanges:
        holidays = db.query(MarketHoliday).filter(MarketHoliday.exchange_id == ex.id).all()
        results.append(compute_exchange_status(ex, holidays, now_utc=now_utc, user_tz_name=user_tz_name))
    return results
