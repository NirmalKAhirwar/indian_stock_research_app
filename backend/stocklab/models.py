from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(255), index=True)
    slug: Mapped[str | None] = mapped_column(String(128), index=True)
    url: Mapped[str | None] = mapped_column(String(512))
    sector: Mapped[str | None] = mapped_column(String(128), index=True)
    industry: Mapped[str | None] = mapped_column(String(160))
    bse_code: Mapped[str | None] = mapped_column(String(32))
    nse_code: Mapped[str | None] = mapped_column(String(32), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    market_cap_cr: Mapped[float | None] = mapped_column(Float)
    current_price: Mapped[float | None] = mapped_column(Float)
    high_52w: Mapped[float | None] = mapped_column(Float)
    low_52w: Mapped[float | None] = mapped_column(Float)
    pe: Mapped[float | None] = mapped_column(Float)
    book_value: Mapped[float | None] = mapped_column(Float)
    dividend_yield: Mapped[float | None] = mapped_column(Float)
    roce: Mapped[float | None] = mapped_column(Float)
    roe: Mapped[float | None] = mapped_column(Float)
    face_value: Mapped[float | None] = mapped_column(Float)

    last_updated: Mapped[datetime | None] = mapped_column(DateTime, default=datetime.utcnow)
    last_error: Mapped[str | None] = mapped_column(Text)
    raw: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    aliases: Mapped[list["CompanyAlias"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )


class CompanyAlias(Base):
    __tablename__ = "company_aliases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    url: Mapped[str] = mapped_column(String(512), unique=True, index=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), index=True
    )

    company: Mapped[Company] = relationship(back_populates="aliases")


class AnnualFinancial(Base):
    __tablename__ = "annual_financials"
    __table_args__ = (
        UniqueConstraint("company_id", "period_end", name="uq_annual_company_period"),
        Index("ix_annual_company_period", "company_id", "period_end"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), index=True
    )
    period_end: Mapped[date] = mapped_column(Date)
    period_label: Mapped[str] = mapped_column(String(16))

    sales: Mapped[float | None] = mapped_column(Float)
    expenses: Mapped[float | None] = mapped_column(Float)
    operating_profit: Mapped[float | None] = mapped_column(Float)
    opm_pct: Mapped[float | None] = mapped_column(Float)
    other_income: Mapped[float | None] = mapped_column(Float)
    interest: Mapped[float | None] = mapped_column(Float)
    depreciation: Mapped[float | None] = mapped_column(Float)
    profit_before_tax: Mapped[float | None] = mapped_column(Float)
    tax_pct: Mapped[float | None] = mapped_column(Float)
    net_profit: Mapped[float | None] = mapped_column(Float)
    eps: Mapped[float | None] = mapped_column(Float)
    dividend_payout: Mapped[float | None] = mapped_column(Float)
    sales_growth_pct: Mapped[float | None] = mapped_column(Float)

    raw: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class QuarterlyFinancial(Base):
    __tablename__ = "quarterly_financials"
    __table_args__ = (
        UniqueConstraint("company_id", "period_end", name="uq_quarter_company_period"),
        Index("ix_quarter_company_period", "company_id", "period_end"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), index=True
    )
    period_end: Mapped[date] = mapped_column(Date)
    period_label: Mapped[str] = mapped_column(String(16))

    sales: Mapped[float | None] = mapped_column(Float)
    expenses: Mapped[float | None] = mapped_column(Float)
    operating_profit: Mapped[float | None] = mapped_column(Float)
    opm_pct: Mapped[float | None] = mapped_column(Float)
    other_income: Mapped[float | None] = mapped_column(Float)
    interest: Mapped[float | None] = mapped_column(Float)
    depreciation: Mapped[float | None] = mapped_column(Float)
    profit_before_tax: Mapped[float | None] = mapped_column(Float)
    tax_pct: Mapped[float | None] = mapped_column(Float)
    net_profit: Mapped[float | None] = mapped_column(Float)
    eps: Mapped[float | None] = mapped_column(Float)

    raw: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class BalanceSheet(Base):
    __tablename__ = "balance_sheets"
    __table_args__ = (
        UniqueConstraint("company_id", "period_end", name="uq_bs_company_period"),
        Index("ix_bs_company_period", "company_id", "period_end"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), index=True
    )
    period_end: Mapped[date] = mapped_column(Date)
    period_label: Mapped[str] = mapped_column(String(16))

    equity_capital: Mapped[float | None] = mapped_column(Float)
    reserves: Mapped[float | None] = mapped_column(Float)
    borrowings: Mapped[float | None] = mapped_column(Float)
    deposits: Mapped[float | None] = mapped_column(Float)
    other_liabilities: Mapped[float | None] = mapped_column(Float)
    total_liabilities: Mapped[float | None] = mapped_column(Float)
    fixed_assets: Mapped[float | None] = mapped_column(Float)
    cwip: Mapped[float | None] = mapped_column(Float)
    investments: Mapped[float | None] = mapped_column(Float)
    other_assets: Mapped[float | None] = mapped_column(Float)
    total_assets: Mapped[float | None] = mapped_column(Float)

    raw: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class CashFlow(Base):
    __tablename__ = "cash_flows"
    __table_args__ = (
        UniqueConstraint("company_id", "period_end", name="uq_cf_company_period"),
        Index("ix_cf_company_period", "company_id", "period_end"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), index=True
    )
    period_end: Mapped[date] = mapped_column(Date)
    period_label: Mapped[str] = mapped_column(String(16))

    operating_cf: Mapped[float | None] = mapped_column(Float)
    investing_cf: Mapped[float | None] = mapped_column(Float)
    financing_cf: Mapped[float | None] = mapped_column(Float)
    net_cf: Mapped[float | None] = mapped_column(Float)

    raw: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class Ratio(Base):
    __tablename__ = "ratios"
    __table_args__ = (
        UniqueConstraint("company_id", "period_end", name="uq_ratio_company_period"),
        Index("ix_ratio_company_period", "company_id", "period_end"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), index=True
    )
    period_end: Mapped[date] = mapped_column(Date)
    period_label: Mapped[str] = mapped_column(String(16))

    debtor_days: Mapped[float | None] = mapped_column(Float)
    inventory_days: Mapped[float | None] = mapped_column(Float)
    days_payable: Mapped[float | None] = mapped_column(Float)
    cash_conversion_cycle: Mapped[float | None] = mapped_column(Float)
    working_capital_days: Mapped[float | None] = mapped_column(Float)
    roce_pct: Mapped[float | None] = mapped_column(Float)

    raw: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class Shareholding(Base):
    __tablename__ = "shareholdings"
    __table_args__ = (
        UniqueConstraint("company_id", "period_end", name="uq_shp_company_period"),
        Index("ix_shp_company_period", "company_id", "period_end"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), index=True
    )
    period_end: Mapped[date] = mapped_column(Date)
    period_label: Mapped[str] = mapped_column(String(16))

    promoters: Mapped[float | None] = mapped_column(Float)
    fiis: Mapped[float | None] = mapped_column(Float)
    diis: Mapped[float | None] = mapped_column(Float)
    government: Mapped[float | None] = mapped_column(Float)
    public: Mapped[float | None] = mapped_column(Float)
    num_shareholders: Mapped[float | None] = mapped_column(Float)

    raw: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class Price(Base):
    __tablename__ = "prices"
    __table_args__ = (
        UniqueConstraint("company_id", "date", name="uq_price_company_date"),
        Index("ix_price_company_date", "company_id", "date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), index=True
    )
    date: Mapped[date] = mapped_column(Date)
    close: Mapped[float | None] = mapped_column(Float)
    dma50: Mapped[float | None] = mapped_column(Float)
    volume: Mapped[int | None] = mapped_column(BigInteger)


class FactorScore(Base):
    __tablename__ = "factor_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), unique=True, index=True
    )
    as_of: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    growth: Mapped[float | None] = mapped_column(Float)
    quality: Mapped[float | None] = mapped_column(Float)
    momentum: Mapped[float | None] = mapped_column(Float)
    valuation: Mapped[float | None] = mapped_column(Float)
    risk: Mapped[float | None] = mapped_column(Float)
    composite: Mapped[float | None] = mapped_column(Float, index=True)

    metrics: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class CrawlTask(Base):
    __tablename__ = "crawl_tasks"

    slug: Mapped[str] = mapped_column(String(128), primary_key=True)
    url: Mapped[str] = mapped_column(String(512))
    kind: Mapped[str] = mapped_column(String(16), default="company")
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
