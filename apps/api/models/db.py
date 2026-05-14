"""SQLAlchemy ORM models — persisted state for all HARNEO entities."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class DealORM(Base):
    __tablename__ = "deals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    stage: Mapped[str] = mapped_column(String(32), default="prospecting", index=True)

    # Buyer
    company: Mapped[str] = mapped_column(String(255))
    contact_name: Mapped[str] = mapped_column(String(255), default="")
    contact_email: Mapped[str] = mapped_column(String(255), default="")
    contact_phone: Mapped[str] = mapped_column(String(64), default="")
    product_category: Mapped[str] = mapped_column(String(255), default="")
    product_description: Mapped[str] = mapped_column(Text, default="")
    quantity: Mapped[float] = mapped_column(Float, default=0.0)
    quantity_unit: Mapped[str] = mapped_column(String(32), default="")
    urgency: Mapped[str] = mapped_column(String(16), default="medium")
    payment_capability: Mapped[str] = mapped_column(String(16), default="unknown")
    estimated_budget_usd: Mapped[float] = mapped_column(Float, default=0.0)
    source: Mapped[str] = mapped_column(String(64), default="")
    raw_signal: Mapped[str] = mapped_column(Text, default="")

    # Lead score (cached)
    lead_score_total: Mapped[float] = mapped_column(Float, default=0.0)
    lead_score_qualified: Mapped[bool] = mapped_column(Boolean, default=False)

    # Pipeline
    selected_supplier_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("suppliers.id"), nullable=True)
    negotiation_notes: Mapped[str] = mapped_column(Text, default="")
    revenue_usd: Mapped[float] = mapped_column(Float, default=0.0)
    broker_margin_usd: Mapped[float] = mapped_column(Float, default=0.0)
    loss_reason: Mapped[str] = mapped_column(String(512), default="")

    # Meta
    team_name: Mapped[str] = mapped_column(String(128), default="", index=True)
    assigned_agent: Mapped[str] = mapped_column(String(128), default="")
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    events: Mapped[list[DealEventORM]] = relationship("DealEventORM", back_populates="deal", cascade="all, delete-orphan")
    quotation: Mapped[QuotationORM | None] = relationship("QuotationORM", back_populates="deal", uselist=False)
    supplier_matches: Mapped[list[SupplierMatchORM]] = relationship("SupplierMatchORM", back_populates="deal", cascade="all, delete-orphan")


class DealEventORM(Base):
    __tablename__ = "deal_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    deal_id: Mapped[str] = mapped_column(String(36), ForeignKey("deals.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[str] = mapped_column(String(64))
    detail: Mapped[str] = mapped_column(Text, default="")
    actor: Mapped[str] = mapped_column(String(128), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    deal: Mapped[DealORM] = relationship("DealORM", back_populates="events")


class QuotationORM(Base):
    __tablename__ = "quotations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    deal_id: Mapped[str] = mapped_column(String(36), ForeignKey("deals.id", ondelete="CASCADE"), unique=True)
    unit_price_usd: Mapped[float] = mapped_column(Float)
    quantity: Mapped[float] = mapped_column(Float)
    supplier_cost_usd: Mapped[float] = mapped_column(Float)
    total_price_usd: Mapped[float] = mapped_column(Float)
    broker_margin_usd: Mapped[float] = mapped_column(Float)
    margin_pct: Mapped[float] = mapped_column(Float)
    valid_days: Mapped[int] = mapped_column(Integer, default=7)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    deal: Mapped[DealORM] = relationship("DealORM", back_populates="quotation")


class SupplierORM(Base):
    __tablename__ = "suppliers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255))
    contact_email: Mapped[str] = mapped_column(String(255), default="")
    contact_phone: Mapped[str] = mapped_column(String(64), default="")
    product_categories: Mapped[str] = mapped_column(Text, default="")  # JSON list
    min_order_qty: Mapped[float] = mapped_column(Float, default=0.0)
    max_order_qty: Mapped[float] = mapped_column(Float, default=0.0)
    lead_time_days: Mapped[int] = mapped_column(Integer, default=0)
    tier: Mapped[str] = mapped_column(String(16), default="standard")
    reliability_score: Mapped[float] = mapped_column(Float, default=50.0)
    avg_margin_pct: Mapped[float] = mapped_column(Float, default=15.0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    matches: Mapped[list[SupplierMatchORM]] = relationship("SupplierMatchORM", back_populates="supplier")


class SupplierMatchORM(Base):
    __tablename__ = "supplier_matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    deal_id: Mapped[str] = mapped_column(String(36), ForeignKey("deals.id", ondelete="CASCADE"), index=True)
    supplier_id: Mapped[str] = mapped_column(String(36), ForeignKey("suppliers.id"), index=True)
    match_score: Mapped[float] = mapped_column(Float)
    category_score: Mapped[float] = mapped_column(Float, default=0.0)
    qty_score: Mapped[float] = mapped_column(Float, default=0.0)
    reliability_score: Mapped[float] = mapped_column(Float, default=0.0)
    tier_bonus: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    deal: Mapped[DealORM] = relationship("DealORM", back_populates="supplier_matches")
    supplier: Mapped[SupplierORM] = relationship("SupplierORM", back_populates="matches")
