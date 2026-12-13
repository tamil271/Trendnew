from datetime import date, datetime, time, timezone
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Exchange(Base):
    __tablename__ = "exchanges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str] = mapped_column(String(64), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    is_24_7: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    open_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    close_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    pre_market_open: Mapped[time | None] = mapped_column(Time, nullable=True)
    post_market_close: Mapped[time | None] = mapped_column(Time, nullable=True)

    holidays: Mapped[list["MarketHoliday"]] = relationship(back_populates="exchange", cascade="all, delete-orphan")
    sessions: Mapped[list["MarketSession"]] = relationship(back_populates="exchange", cascade="all, delete-orphan")


class AssetClass(Base):
    __tablename__ = "asset_classes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(String(255), default="", nullable=False)


class Instrument(Base):
    __tablename__ = "instruments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    exchange_id: Mapped[int] = mapped_column(ForeignKey("exchanges.id", ondelete="RESTRICT"), index=True, nullable=False)
    asset_class_id: Mapped[int] = mapped_column(ForeignKey("asset_classes.id", ondelete="RESTRICT"), index=True, nullable=False)
    base_currency: Mapped[str] = mapped_column(String(12), default="USD", nullable=False)
    quote_currency: Mapped[str] = mapped_column(String(12), default="USD", nullable=False)
    sector: Mapped[str] = mapped_column(String(64), default="General", nullable=False)
    industry: Mapped[str] = mapped_column(String(96), default="", nullable=False)
    country: Mapped[str] = mapped_column(String(64), default="Global", nullable=False)
    isin: Mapped[str | None] = mapped_column(String(24), index=True, nullable=True)
    figi: Mapped[str | None] = mapped_column(String(24), index=True, nullable=True)
    provider_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    issuer: Mapped[str | None] = mapped_column(String(120), nullable=True)
    bond_maturity: Mapped[str | None] = mapped_column(String(32), nullable=True)
    coupon_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    asset_status: Mapped[str] = mapped_column(String(24), default="Active", nullable=False)
    data_provider: Mapped[str] = mapped_column(String(64), default="bootstrap_reference", nullable=False)
    discovered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    exchange: Mapped["Exchange"] = relationship()
    asset_class: Mapped["AssetClass"] = relationship()


class MarketSession(Base):
    __tablename__ = "market_sessions"
    __table_args__ = (UniqueConstraint("exchange_id", "session_date", name="uq_exchange_session_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exchange_id: Mapped[int] = mapped_column(ForeignKey("exchanges.id", ondelete="CASCADE"), nullable=False)
    session_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    open_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    close_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pre_market_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    post_market_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    exchange: Mapped["Exchange"] = relationship(back_populates="sessions")


class MarketHoliday(Base):
    __tablename__ = "market_holidays"
    __table_args__ = (UniqueConstraint("exchange_id", "holiday_date", name="uq_exchange_holiday_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exchange_id: Mapped[int] = mapped_column(ForeignKey("exchanges.id", ondelete="CASCADE"), nullable=False)
    holiday_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_full_day: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    early_close_time: Mapped[time | None] = mapped_column(Time, nullable=True)

    exchange: Mapped["Exchange"] = relationship(back_populates="holidays")


class MarketData(Base):
    __tablename__ = "market_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id", ondelete="CASCADE"), unique=True, nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    change_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    volume: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    market_cap: Mapped[float | None] = mapped_column(Float, nullable=True)
    data_source: Mapped[str] = mapped_column(String(64), nullable=False)
    is_delayed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    delay_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class HistoricalCandle(Base):
    __tablename__ = "historical_candles"
    __table_args__ = (
        UniqueConstraint("instrument_id", "timeframe", "timestamp_utc", name="uq_candle_inst_tf_ts"),
        Index("ix_candle_lookup", "instrument_id", "timeframe", "timestamp_utc"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id", ondelete="CASCADE"), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    timestamp_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    open: Mapped[float] = mapped_column(Float, nullable=False)
    high: Mapped[float] = mapped_column(Float, nullable=False)
    low: Mapped[float] = mapped_column(Float, nullable=False)
    close: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    data_source: Mapped[str] = mapped_column(String(64), nullable=False)


class TechnicalIndicator(Base):
    __tablename__ = "technical_indicators"
    __table_args__ = (
        Index("ix_indicator_lookup", "instrument_id", "timeframe", "indicator_name", "timestamp_utc"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id", ondelete="CASCADE"), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    timestamp_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    indicator_name: Mapped[str] = mapped_column(String(48), nullable=False)
    values_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class InstrumentIdentifier(Base):
    __tablename__ = "instrument_identifiers"
    __table_args__ = (UniqueConstraint("instrument_id", "provider", "identifier_type", name="uq_inst_prov_idtype"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id", ondelete="CASCADE"), index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    identifier_type: Mapped[str] = mapped_column(String(32), nullable=False)  # ISIN, FIGI, CUSIP, PROVIDER_SYMBOL
    identifier_value: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AssetSyncLog(Base):
    __tablename__ = "asset_sync_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    provider: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    asset_class: Mapped[str] = mapped_column(String(32), nullable=False)
    job_type: Mapped[str] = mapped_column(String(32), default="incremental", nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)  # success, partial, failed
    records_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_updated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicates_skipped: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(String(255), nullable=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
