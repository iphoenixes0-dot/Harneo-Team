"""Pydantic request/response schemas for the HARNEO API."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field


# ──────────────────────────────────────────────
# Shared primitives
# ──────────────────────────────────────────────

class PaginationMeta(BaseModel):
    total: int
    page: int
    page_size: int
    pages: int


# ──────────────────────────────────────────────
# Lead scoring
# ──────────────────────────────────────────────

class ScoreLeadRequest(BaseModel):
    company: str
    product_category: str = ""
    product_description: str = ""
    quantity: float = 0.0
    quantity_unit: str = ""
    urgency: str = "medium"
    payment_capability: str = "unknown"
    estimated_budget_usd: float = 0.0
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    source: str = ""
    raw_signal: str = ""


class LeadScoreResponse(BaseModel):
    total: float
    urgency_score: float
    budget_score: float
    quantity_score: float
    response_probability_score: float
    qualified: bool
    rejection_reason: str


# ──────────────────────────────────────────────
# Deals
# ──────────────────────────────────────────────

class CreateDealRequest(BaseModel):
    company: str
    product_category: str = ""
    product_description: str = ""
    quantity: float = 0.0
    quantity_unit: str = ""
    urgency: str = "medium"
    payment_capability: str = "unknown"
    estimated_budget_usd: float = 0.0
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    source: str = ""
    raw_signal: str = ""
    team_name: str = ""
    assigned_agent: str = ""


class DealEventResponse(BaseModel):
    id: int
    event_type: str
    detail: str
    actor: str
    created_at: datetime


class QuotationResponse(BaseModel):
    id: str
    unit_price_usd: float
    quantity: float
    supplier_cost_usd: float
    total_price_usd: float
    broker_margin_usd: float
    margin_pct: float
    valid_days: int
    created_at: datetime


class DealResponse(BaseModel):
    id: str
    stage: str
    company: str
    contact_name: str
    contact_email: str
    contact_phone: str
    product_category: str
    product_description: str
    quantity: float
    quantity_unit: str
    urgency: str
    payment_capability: str
    estimated_budget_usd: float
    source: str
    lead_score_total: float
    lead_score_qualified: bool
    selected_supplier_id: str | None
    negotiation_notes: str
    revenue_usd: float
    broker_margin_usd: float
    loss_reason: str
    team_name: str
    assigned_agent: str
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    events: list[DealEventResponse] = []
    quotation: QuotationResponse | None = None


class DealListResponse(BaseModel):
    items: list[DealResponse]
    meta: PaginationMeta


class QualifyDealRequest(BaseModel):
    actor: str = "qualification-agent"


class BeginNegotiationRequest(BaseModel):
    supplier_id: str
    actor: str = "negotiation-agent"


class AddNoteRequest(BaseModel):
    note: str
    actor: str = ""


class SendProposalRequest(BaseModel):
    unit_price_usd: float
    quantity: float
    supplier_cost_usd: float
    actor: str = "deal-executor"
    valid_days: int = 7


class CloseWonRequest(BaseModel):
    revenue_usd: float | None = None
    actor: str = "deal-executor"


class CloseLostRequest(BaseModel):
    reason: str = ""
    actor: str = "deal-commander"


# ──────────────────────────────────────────────
# Suppliers
# ──────────────────────────────────────────────

class UpsertSupplierRequest(BaseModel):
    name: str
    product_categories: list[str] = []
    contact_email: str = ""
    contact_phone: str = ""
    min_order_qty: float = 0.0
    max_order_qty: float = 0.0
    lead_time_days: int = 0
    tier: str = "standard"
    reliability_score: float = 50.0
    avg_margin_pct: float = 15.0
    supplier_id: str = ""


class SupplierResponse(BaseModel):
    id: str
    name: str
    contact_email: str
    contact_phone: str
    product_categories: list[str]
    min_order_qty: float
    max_order_qty: float
    lead_time_days: int
    tier: str
    reliability_score: float
    avg_margin_pct: float
    active: bool
    created_at: datetime


class SupplierMatchResponse(BaseModel):
    supplier_id: str
    supplier_name: str
    match_score: float
    category_score: float
    qty_score: float
    reliability_score: float
    tier_bonus: float


class MatchSuppliersResponse(BaseModel):
    deal_id: str
    stage: str
    matches: list[SupplierMatchResponse]


# ──────────────────────────────────────────────
# Revenue snapshot
# ──────────────────────────────────────────────

class RevenueSnapshotResponse(BaseModel):
    period: str
    total_deals: int
    closed_won: int
    closed_lost: int
    active: int
    conversion_rate_pct: float
    total_revenue_usd: float
    total_margin_usd: float
    avg_deal_value_usd: float
    avg_margin_pct: float
    top_categories: list[str]


# ──────────────────────────────────────────────
# Agent status (runtime state, not persisted)
# ──────────────────────────────────────────────

class AgentStatusResponse(BaseModel):
    name: str
    role: str
    status: str  # active | idle | error
    last_action: str
    tasks_count: int
    updated_at: datetime
