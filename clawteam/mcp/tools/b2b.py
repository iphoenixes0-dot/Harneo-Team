"""MCP tools for HARNEO B2B deal automation.

Agents call these tools to score leads, advance deals through the pipeline,
match suppliers, and pull revenue telemetry — all without direct file I/O.
"""

from __future__ import annotations

from clawteam.b2b.models import (
    BuyerProfile,
    Deal,
    DealStage,
    PaymentCapability,
    Supplier,
    SupplierTier,
    UrgencyLevel,
)
from clawteam.b2b.pipeline import DealPipeline, compute_revenue_snapshot
from clawteam.b2b.scoring import LeadScorer
from clawteam.mcp.helpers import fail

# ---------------------------------------------------------------------------
# In-process store (shared within a single MCP server process).
# Production usage would swap this for FileStore / RedisStore via dependency.
# ---------------------------------------------------------------------------
_deals: dict[str, Deal] = {}
_suppliers: dict[str, Supplier] = {}
_scorer = LeadScorer()


# ---------------------------------------------------------------------------
# Lead scoring
# ---------------------------------------------------------------------------

def b2b_score_lead(
    company: str,
    product_category: str = "",
    product_description: str = "",
    quantity: float = 0.0,
    quantity_unit: str = "",
    urgency: str = "medium",
    payment_capability: str = "unknown",
    estimated_budget_usd: float = 0.0,
    contact_name: str = "",
    contact_email: str = "",
    contact_phone: str = "",
    source: str = "",
    raw_signal: str = "",
) -> dict:
    """Score and qualify a buyer lead. Returns LeadScore with qualified flag.

    Use this as the first filter — only proceed with qualified=True leads.
    """
    try:
        urg = UrgencyLevel(urgency)
    except ValueError:
        fail(f"Invalid urgency '{urgency}'. Valid: {[u.value for u in UrgencyLevel]}")

    try:
        pay = PaymentCapability(payment_capability)
    except ValueError:
        fail(
            f"Invalid payment_capability '{payment_capability}'. "
            f"Valid: {[p.value for p in PaymentCapability]}"
        )

    buyer = BuyerProfile(
        company=company,
        contact_name=contact_name,
        contact_email=contact_email,
        contact_phone=contact_phone,
        product_category=product_category,
        product_description=product_description,
        quantity=quantity,
        quantity_unit=quantity_unit,
        urgency=urg,
        payment_capability=pay,
        estimated_budget_usd=estimated_budget_usd,
        source=source,
        raw_signal=raw_signal,
    )

    score = _scorer.score(buyer)
    return score.model_dump()


# ---------------------------------------------------------------------------
# Deal CRUD
# ---------------------------------------------------------------------------

def b2b_deal_create(
    company: str,
    product_category: str = "",
    product_description: str = "",
    quantity: float = 0.0,
    quantity_unit: str = "",
    urgency: str = "medium",
    payment_capability: str = "unknown",
    estimated_budget_usd: float = 0.0,
    contact_name: str = "",
    contact_email: str = "",
    contact_phone: str = "",
    source: str = "",
    raw_signal: str = "",
    team_name: str = "",
    assigned_agent: str = "",
) -> dict:
    """Create a new deal from a buyer lead. Automatically scores the lead."""
    try:
        urg = UrgencyLevel(urgency)
        pay = PaymentCapability(payment_capability)
    except ValueError as exc:
        fail(str(exc))

    buyer = BuyerProfile(
        company=company,
        contact_name=contact_name,
        contact_email=contact_email,
        contact_phone=contact_phone,
        product_category=product_category,
        product_description=product_description,
        quantity=quantity,
        quantity_unit=quantity_unit,
        urgency=urg,
        payment_capability=pay,
        estimated_budget_usd=estimated_budget_usd,
        source=source,
        raw_signal=raw_signal,
    )
    _scorer.score(buyer)

    deal = Deal(buyer=buyer, team_name=team_name, assigned_agent=assigned_agent)
    deal.add_event("deal_created", f"Company: {company}", assigned_agent)
    _deals[deal.id] = deal
    return deal.model_dump()


def b2b_deal_get(deal_id: str) -> dict:
    """Get a deal by ID."""
    deal = _deals.get(deal_id)
    if not deal:
        fail(f"Deal '{deal_id}' not found")
    return deal.model_dump()


def b2b_deal_list(
    stage: str | None = None,
    assigned_agent: str | None = None,
    team_name: str | None = None,
) -> list[dict]:
    """List deals with optional filters by stage, agent, or team."""
    results = list(_deals.values())
    if stage:
        try:
            s = DealStage(stage)
        except ValueError:
            fail(f"Invalid stage '{stage}'. Valid: {[ds.value for ds in DealStage]}")
        results = [d for d in results if d.stage == s]
    if assigned_agent:
        results = [d for d in results if d.assigned_agent == assigned_agent]
    if team_name:
        results = [d for d in results if d.team_name == team_name]
    return [d.model_dump() for d in results]


# ---------------------------------------------------------------------------
# Pipeline transitions (called by specific agents)
# ---------------------------------------------------------------------------

def b2b_deal_qualify(deal_id: str, actor: str = "qualification-agent") -> dict:
    """Advance deal from prospecting → qualified."""
    pipeline = _get_pipeline(deal_id)
    pipeline.qualify(actor)
    return pipeline.deal.model_dump()


def b2b_deal_match_suppliers(
    deal_id: str,
    actor: str = "supplier-matcher",
) -> dict:
    """Match registered suppliers to the deal, advance to supplier_matched."""
    pipeline = _get_pipeline(deal_id)
    suppliers = list(_suppliers.values())
    if not suppliers:
        fail("No suppliers registered. Add suppliers with b2b_supplier_upsert first.")
    matches = pipeline.match_suppliers(suppliers, actor)
    return {
        "deal_id": deal_id,
        "stage": pipeline.deal.stage.value,
        "matches": [m.model_dump() for m in matches],
    }


def b2b_deal_begin_negotiation(
    deal_id: str,
    supplier_id: str,
    actor: str = "negotiation-agent",
) -> dict:
    """Select a supplier and advance to negotiating stage."""
    pipeline = _get_pipeline(deal_id)
    pipeline.begin_negotiation(supplier_id, actor)
    return pipeline.deal.model_dump()


def b2b_deal_add_negotiation_note(
    deal_id: str,
    note: str,
    actor: str = "",
) -> dict:
    """Record a negotiation note without changing pipeline stage."""
    pipeline = _get_pipeline(deal_id)
    pipeline.add_negotiation_note(note, actor)
    return {"deal_id": deal_id, "notes": pipeline.deal.negotiation_notes}


def b2b_deal_send_proposal(
    deal_id: str,
    unit_price_usd: float,
    quantity: float,
    supplier_cost_usd: float,
    actor: str = "deal-executor",
    valid_days: int = 7,
) -> dict:
    """Generate a quotation and advance to proposal_sent.

    Args:
        unit_price_usd: Selling price per unit to the buyer.
        quantity: Number of units.
        supplier_cost_usd: Cost per unit from supplier (used to compute margin).
        valid_days: Quotation validity window in days.
    """
    pipeline = _get_pipeline(deal_id)
    q = pipeline.send_proposal(unit_price_usd, quantity, supplier_cost_usd, actor, valid_days)
    return {"deal_id": deal_id, "stage": pipeline.deal.stage.value, "quotation": q.model_dump()}


def b2b_deal_close_won(
    deal_id: str,
    revenue_usd: float | None = None,
    actor: str = "deal-executor",
) -> dict:
    """Mark deal as closed-won and record final revenue."""
    pipeline = _get_pipeline(deal_id)
    pipeline.close_won(revenue_usd, actor)
    return pipeline.deal.model_dump()


def b2b_deal_close_lost(
    deal_id: str,
    reason: str = "",
    actor: str = "deal-commander",
) -> dict:
    """Mark deal as closed-lost with an optional loss reason."""
    pipeline = _get_pipeline(deal_id)
    pipeline.close_lost(reason, actor)
    return pipeline.deal.model_dump()


# ---------------------------------------------------------------------------
# Supplier management
# ---------------------------------------------------------------------------

def b2b_supplier_upsert(
    name: str,
    product_categories: list[str] | None = None,
    contact_email: str = "",
    contact_phone: str = "",
    min_order_qty: float = 0.0,
    max_order_qty: float = 0.0,
    lead_time_days: int = 0,
    tier: str = "standard",
    reliability_score: float = 50.0,
    avg_margin_pct: float = 15.0,
    supplier_id: str = "",
) -> dict:
    """Register or update a supplier in the network.

    If supplier_id is provided and matches an existing supplier, it is updated.
    Otherwise a new supplier is created.
    """
    try:
        t = SupplierTier(tier)
    except ValueError:
        fail(f"Invalid tier '{tier}'. Valid: {[st.value for st in SupplierTier]}")

    if supplier_id and supplier_id in _suppliers:
        s = _suppliers[supplier_id]
        s.name = name
        s.contact_email = contact_email or s.contact_email
        s.contact_phone = contact_phone or s.contact_phone
        s.product_categories = product_categories or s.product_categories
        s.min_order_qty = min_order_qty or s.min_order_qty
        s.max_order_qty = max_order_qty or s.max_order_qty
        s.lead_time_days = lead_time_days or s.lead_time_days
        s.tier = t
        s.reliability_score = reliability_score
        s.avg_margin_pct = avg_margin_pct
    else:
        s = Supplier(
            name=name,
            contact_email=contact_email,
            contact_phone=contact_phone,
            product_categories=product_categories or [],
            min_order_qty=min_order_qty,
            max_order_qty=max_order_qty,
            lead_time_days=lead_time_days,
            tier=t,
            reliability_score=reliability_score,
            avg_margin_pct=avg_margin_pct,
        )
        if supplier_id:
            s.id = supplier_id
        _suppliers[s.id] = s

    return s.model_dump()


def b2b_supplier_list(active_only: bool = True) -> list[dict]:
    """List registered suppliers."""
    sups = list(_suppliers.values())
    if active_only:
        sups = [s for s in sups if s.active]
    return [s.model_dump() for s in sups]


# ---------------------------------------------------------------------------
# Revenue telemetry
# ---------------------------------------------------------------------------

def b2b_revenue_snapshot(
    team_name: str | None = None,
    period: str = "all-time",
) -> dict:
    """Generate a revenue snapshot across all (or team-filtered) deals."""
    deals = list(_deals.values())
    if team_name:
        deals = [d for d in deals if d.team_name == team_name]
    snapshot = compute_revenue_snapshot(deals, period)
    return snapshot.model_dump()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_pipeline(deal_id: str) -> DealPipeline:
    deal = _deals.get(deal_id)
    if not deal:
        fail(f"Deal '{deal_id}' not found")
    return DealPipeline(deal)
