
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Integer,
    SmallInteger,
    String,
    Text,
    Date,
    DateTime,
    Numeric,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Identity,
)

from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


# --------------------------------------------------
# 1. Company Dimension
# --------------------------------------------------

class DimCompany(Base):
    __tablename__ = "dim_company"

    company_id: Mapped[int] = mapped_column(
        Integer, Identity(), primary_key=True
    )

    ticker: Mapped[str] = mapped_column(
        String(10), unique=True, nullable=False
    )

    company_name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    cik: Mapped[str] = mapped_column(
        String(10), unique=True, nullable=False
    )


# --------------------------------------------------
# 2. Filing Dimension
# --------------------------------------------------

class DimFiling(Base):
    __tablename__ = "dim_filing"

    __table_args__ = (
        UniqueConstraint(
            "company_id",
            "fiscal_year",
            name="uq_dim_filing_company_year",
        ),
        CheckConstraint(
            "fiscal_year BETWEEN 2021 AND 2025",
            name="valid_fiscal_year",
        ),
        CheckConstraint(
            "form = '10-K'",
            name="valid_form",
        ),
        CheckConstraint(
            "period_start < report_date",
            name="valid_reporting_period",
        ),
        CheckConstraint(
            "filing_date > report_date",
            name="valid_filing_date",
        ),
    )

    filing_id: Mapped[int] = mapped_column(
        Integer, Identity(), primary_key=True
    )

    company_id: Mapped[int] = mapped_column(
        ForeignKey("analytics.dim_company.company_id"),
        nullable=False,
    )

    fiscal_year: Mapped[int] = mapped_column(
        SmallInteger, nullable=False
    )

    form: Mapped[str] = mapped_column(
        String(10), nullable=False
    )

    period_start: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    report_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    filing_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    accession_number: Mapped[str] = mapped_column(
        String(25), unique=True, nullable=False
    )

    primary_document: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    source_url: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    local_path: Mapped[str] = mapped_column(
        Text, nullable=False
    )


# --------------------------------------------------
# 3. Financial Performance Fact Table
# --------------------------------------------------

class FactFinancialPerformance(Base):
    __tablename__ = "fact_financial_performance"

    __table_args__ = (
        CheckConstraint(
            "revenue > 0",
            name="revenue_positive",
        ),
        CheckConstraint(
            "capital_expenditure >= 0",
            name="capex_non_negative",
        ),
        CheckConstraint(
            "currency = 'USD'",
            name="valid_currency",
        ),
    )

    financial_id: Mapped[int] = mapped_column(
        Integer, Identity(), primary_key=True
    )

    filing_id: Mapped[int] = mapped_column(
        ForeignKey("analytics.dim_filing.filing_id"),
        unique=True,
        nullable=False,
    )

    revenue: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False
    )

    operating_income: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False
    )

    net_income: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False
    )

    operating_cash_flow: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False
    )

    capital_expenditure: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3), nullable=False
    )

    extracted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


# --------------------------------------------------
# 4. Extraction Evidence Table
# --------------------------------------------------

class ExtractionEvidence(Base):
    __tablename__ = "extraction_evidence"

    __table_args__ = (
        UniqueConstraint(
            "filing_id",
            "metric",
            name="uq_extraction_evidence_filing_metric",
        ),
        CheckConstraint(
            """
            metric IN (
                'revenue',
                'operating_income',
                'net_income',
                'operating_cash_flow',
                'capital_expenditure'
            )
            """,
            name="valid_metric",
        ),
        CheckConstraint(
            "sign IS NULL OR sign = '-'",
            name="valid_sign",
        ),
    )

    evidence_id: Mapped[int] = mapped_column(
        Integer, Identity(), primary_key=True
    )

    filing_id: Mapped[int] = mapped_column(
        ForeignKey("analytics.dim_filing.filing_id"),
        nullable=False,
    )

    metric: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    tag: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    context_id: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    unit_ref: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    raw_value: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    scale: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    sign: Mapped[str | None] = mapped_column(
        String(1), nullable=True
    )

    fact_id: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    source_value: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False
    )
