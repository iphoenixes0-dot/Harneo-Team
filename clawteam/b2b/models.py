"""B2B deal automation data models."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class DealStage(str, Enum):
    prospecting = "prospecting"
    qualified = "qualified"
    supplier_matched = "supplier_matched"
    negotiating = "negotiating"
    proposal_sent = "proposal_sent"
    closed_won = "closed_won"
    closed_lost = "closed_lost"


class UrgencyLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class PaymentCapability(str, Enum):
    unknown = "unknown"
    limited = "limited"       # <$10k
    moderate = "moderate"     # $10k–$100k
    strong = "strong"         # $100k–$1M
    enterprise = "enterprise" # >$1M


class SupplierTier(str, Enum):
    preferred = "preferred"
    verified = "verified"
    standard = "standard"
    trial = "trial"


# ---------------------------------------------------------------------------
# Lead / Buyer
# ---------------------------------------------------------------------------

class LeadScore(BaseModel):
    """Composite score for a buyer lead (0–100 per dimension, 0–100 total)."""

    urgency_score: float = Field(0.0, ge=0.0, le=100.0)
    budget_score: float = Field(0.0, ge=0.0, le=100.0)
    quantity_score: float = Field(0.0, ge=0.0, le=100.0)
    response_probability: float = Field(0.0, ge=0.0, le=100.0)
    total: float = Field(0.0, ge=0.0, le=100.0)
    qualified: bool = False
    rejection_reason: str = ""


class BuyerProfile(BaseModel):
    """Represents an inbound buyer / RFQ contact."""

    id: str = Field(default_factory=_new_id)
    company: str
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""

    product_category: str = ""
    product_description: str = ""
    quantity: float = 0.0
    quantity_unit: str = ""

    urgency: UrgencyLevel = UrgencyLevel.medium
    payment_capability: PaymentCapability = PaymentCapability.unknown
    estimated_budget_usd: float = 0.0

    source: str = ""          # "rfq_portal", "linkedin", "referral", etc.
    raw_signal: str = ""      # original message / scrape

    score: LeadScore | None = None
    created_at: str = Field(default_factory=_now_iso)
    metadata: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Supplier
# ---------------------------------------------------------------------------

class Supplier(BaseModel):
    """A supplier in the brokerage network."""

    id: str = Field(default_factory=_new_id)
    name: str
    contact_email: str = ""
    contact_phone: str = ""

    product_categories: list[str] = Field(default_factory=list)
    min_order_qty: float = 0.0
    max_order_qty: float = 0.0
    lead_time_days: int = 0

    tier: SupplierTier = SupplierTier.standard
    reliability_score: float = Field(0.0, ge=0.0, le=100.0)
    avg_margin_pct: float = Field(0.0, ge=0.0, le=100.0)

    active: bool = True
    created_at: str = Field(default_factory=_now_iso)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SupplierMatch(BaseModel):
    """A ranked supplier candidate for a deal."""

    supplier_id: str
    supplier_name: str
    match_score: float = Field(0.0, ge=0.0, le=100.0)
    estimated_margin_usd: float = 0.0
    notes: str = ""


# ---------------------------------------------------------------------------
# Deal
# ---------------------------------------------------------------------------

class DealEvent(BaseModel):
    """An immutable audit event on a deal."""

    timestamp: str = Field(default_factory=_now_iso)
    actor: str = ""
    event_type: str
    detail: str = ""


class Quotation(BaseModel):
    """A price quotation sent to a buyer."""

    id: str = Field(default_factory=_new_id)
    unit_price_usd: float = 0.0
    total_price_usd: float = 0.0
    broker_margin_usd: float = 0.0
    margin_pct: float = 0.0
    valid_until: str = ""
    created_at: str = Field(default_factory=_now_iso)


class Deal(BaseModel):
    """Central deal record tracking the full lifecycle."""

    id: str = Field(default_factory=_new_id)
    stage: DealStage = DealStage.prospecting

    buyer: BuyerProfile
    matched_suppliers: list[SupplierMatch] = Field(default_factory=list)
    selected_supplier_id: str = ""

    quotation: Quotation | None = None
    negotiation_notes: str = ""
    contract_url: str = ""

    assigned_agent: str = ""
    team_name: str = ""

    revenue_usd: float = 0.0
    broker_margin_usd: float = 0.0

    events: list[DealEvent] = Field(default_factory=list)
    created_at: str = Field(default_factory=_now_iso)
    updated_at: str = Field(default_factory=_now_iso)
    closed_at: str = ""

    def add_event(self, event_type: str, detail: str = "", actor: str = "") -> None:
        self.events.append(DealEvent(event_type=event_type, detail=detail, actor=actor))
        self.updated_at = _now_iso()


# ---------------------------------------------------------------------------
# Revenue snapshot
# ---------------------------------------------------------------------------

class RevenueSnapshot(BaseModel):
    """Aggregated revenue telemetry for a time window."""

    period: str = ""
    total_deals: int = 0
    closed_won: int = 0
    closed_lost: int = 0
    conversion_rate_pct: float = 0.0
    total_revenue_usd: float = 0.0
    total_margin_usd: float = 0.0
    avg_deal_value_usd: float = 0.0
    avg_margin_pct: float = 0.0
    top_categories: list[str] = Field(default_factory=list)
    generated_at: str = Field(default_factory=_now_iso)
