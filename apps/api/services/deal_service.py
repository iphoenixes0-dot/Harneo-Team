"""Deal service — business logic layer between routers and ORM."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

# Allow importing clawteam from the mounted volume
sys.path.insert(0, "/app")
sys.path.insert(0, "/app/clawteam")

from clawteam.b2b.models import (
    BuyerProfile,
    Deal,
    DealStage,
    PaymentCapability,
    Supplier,
    SupplierTier,
    UrgencyLevel,
)
from clawteam.b2b.pipeline import DealPipeline, PipelineError, compute_revenue_snapshot
from clawteam.b2b.scoring import LeadScorer
from models.db import DealEventORM, DealORM, QuotationORM, SupplierMatchORM, SupplierORM
from models.schemas import (
    CreateDealRequest,
    RevenueSnapshotResponse,
    SupplierMatchResponse,
)

_scorer = LeadScorer()


# ──────────────────────────────────────────────
# ORM ↔ domain model conversions
# ──────────────────────────────────────────────

def _orm_to_buyer(deal: DealORM) -> BuyerProfile:
    return BuyerProfile(
        company=deal.company,
        contact_name=deal.contact_name,
        contact_email=deal.contact_email,
        contact_phone=deal.contact_phone,
        product_category=deal.product_category,
        product_description=deal.product_description,
        quantity=deal.quantity,
        quantity_unit=deal.quantity_unit,
        urgency=UrgencyLevel(deal.urgency),
        payment_capability=PaymentCapability(deal.payment_capability),
        estimated_budget_usd=deal.estimated_budget_usd,
        source=deal.source,
        raw_signal=deal.raw_signal,
    )


def _orm_to_domain_deal(orm: DealORM) -> Deal:
    buyer = _orm_to_buyer(orm)
    return Deal(
        id=orm.id,
        buyer=buyer,
        stage=DealStage(orm.stage),
        negotiation_notes=orm.negotiation_notes,
        revenue_usd=orm.revenue_usd,
        broker_margin_usd=orm.broker_margin_usd,
        loss_reason=orm.loss_reason,
        team_name=orm.team_name,
        assigned_agent=orm.assigned_agent,
        closed_at=orm.closed_at.isoformat() if orm.closed_at else "",
    )


def _orm_to_supplier(s: SupplierORM) -> Supplier:
    cats = json.loads(s.product_categories) if s.product_categories else []
    return Supplier(
        id=s.id,
        name=s.name,
        contact_email=s.contact_email,
        contact_phone=s.contact_phone,
        product_categories=cats,
        min_order_qty=s.min_order_qty,
        max_order_qty=s.max_order_qty,
        lead_time_days=s.lead_time_days,
        tier=SupplierTier(s.tier),
        reliability_score=s.reliability_score,
        avg_margin_pct=s.avg_margin_pct,
        active=s.active,
    )


# ──────────────────────────────────────────────
# CRUD
# ──────────────────────────────────────────────

async def create_deal(db: AsyncSession, req: CreateDealRequest) -> DealORM:
    buyer = BuyerProfile(
        company=req.company,
        contact_name=req.contact_name,
        contact_email=req.contact_email,
        contact_phone=req.contact_phone,
        product_category=req.product_category,
        product_description=req.product_description,
        quantity=req.quantity,
        quantity_unit=req.quantity_unit,
        urgency=UrgencyLevel(req.urgency),
        payment_capability=PaymentCapability(req.payment_capability),
        estimated_budget_usd=req.estimated_budget_usd,
        source=req.source,
        raw_signal=req.raw_signal,
    )
    score = _scorer.score(buyer)

    orm = DealORM(
        company=req.company,
        contact_name=req.contact_name,
        contact_email=req.contact_email,
        contact_phone=req.contact_phone,
        product_category=req.product_category,
        product_description=req.product_description,
        quantity=req.quantity,
        quantity_unit=req.quantity_unit,
        urgency=req.urgency,
        payment_capability=req.payment_capability,
        estimated_budget_usd=req.estimated_budget_usd,
        source=req.source,
        raw_signal=req.raw_signal,
        lead_score_total=score.total,
        lead_score_qualified=score.qualified,
        team_name=req.team_name,
        assigned_agent=req.assigned_agent,
    )
    orm.events = [
        DealEventORM(event_type="deal_created", detail=f"Company: {req.company}", actor=req.assigned_agent)
    ]
    db.add(orm)
    await db.commit()
    await db.refresh(orm, ["events", "quotation", "supplier_matches"])
    return orm


async def get_deal(db: AsyncSession, deal_id: str) -> DealORM | None:
    result = await db.execute(
        select(DealORM)
        .options(selectinload(DealORM.events), selectinload(DealORM.quotation))
        .where(DealORM.id == deal_id)
    )
    return result.scalar_one_or_none()


async def list_deals(
    db: AsyncSession,
    stage: str | None = None,
    team_name: str | None = None,
    assigned_agent: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[DealORM], int]:
    q = select(DealORM).options(selectinload(DealORM.events), selectinload(DealORM.quotation))
    if stage:
        q = q.where(DealORM.stage == stage)
    if team_name:
        q = q.where(DealORM.team_name == team_name)
    if assigned_agent:
        q = q.where(DealORM.assigned_agent == assigned_agent)

    count_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(count_q)).scalar_one()

    q = q.offset((page - 1) * page_size).limit(page_size).order_by(DealORM.created_at.desc())
    rows = (await db.execute(q)).scalars().all()
    return list(rows), total


# ──────────────────────────────────────────────
# Pipeline transitions (write-back to DB)
# ──────────────────────────────────────────────

async def _apply_pipeline_op(
    db: AsyncSession,
    deal_id: str,
    op,  # callable(DealPipeline) -> Any
) -> tuple[DealORM, Any]:
    orm = await get_deal(db, deal_id)
    if not orm:
        raise ValueError(f"Deal '{deal_id}' not found")

    domain = _orm_to_domain_deal(orm)
    pipeline = DealPipeline(domain)
    result = op(pipeline)

    # Write back
    orm.stage = domain.stage.value
    orm.negotiation_notes = domain.negotiation_notes
    orm.revenue_usd = domain.revenue_usd
    orm.broker_margin_usd = domain.broker_margin_usd
    orm.loss_reason = domain.loss_reason
    if domain.closed_at:
        orm.closed_at = datetime.fromisoformat(domain.closed_at)
    if domain.selected_supplier_id:
        orm.selected_supplier_id = domain.selected_supplier_id

    for ev in domain.events:
        already = any(e.event_type == ev.event_type and e.detail == ev.detail for e in orm.events)
        if not already:
            orm.events.append(DealEventORM(event_type=ev.event_type, detail=ev.detail, actor=ev.actor))

    await db.commit()
    await db.refresh(orm, ["events", "quotation"])
    return orm, result


async def qualify_deal(db: AsyncSession, deal_id: str, actor: str) -> DealORM:
    orm, _ = await _apply_pipeline_op(db, deal_id, lambda p: p.qualify(actor))
    return orm


async def match_suppliers(db: AsyncSession, deal_id: str, actor: str) -> tuple[DealORM, list[SupplierMatchResponse]]:
    # Load suppliers from DB
    suppliers_orm = (await db.execute(select(SupplierORM).where(SupplierORM.active == True))).scalars().all()
    suppliers = [_orm_to_supplier(s) for s in suppliers_orm]

    def _op(pipeline: DealPipeline):
        return pipeline.match_suppliers(suppliers, actor)

    orm, matches = await _apply_pipeline_op(db, deal_id, _op)

    # Persist matches
    await db.execute(
        SupplierMatchORM.__table__.delete().where(SupplierMatchORM.deal_id == deal_id)
    )
    responses: list[SupplierMatchResponse] = []
    for m in matches:
        sup_orm = next((s for s in suppliers_orm if s.id == m.supplier_id), None)
        db.add(SupplierMatchORM(
            deal_id=deal_id,
            supplier_id=m.supplier_id,
            match_score=m.match_score,
            category_score=m.category_score,
            qty_score=m.qty_score,
            reliability_score=m.reliability_score,
            tier_bonus=m.tier_bonus,
        ))
        responses.append(SupplierMatchResponse(
            supplier_id=m.supplier_id,
            supplier_name=sup_orm.name if sup_orm else "",
            match_score=m.match_score,
            category_score=m.category_score,
            qty_score=m.qty_score,
            reliability_score=m.reliability_score,
            tier_bonus=m.tier_bonus,
        ))
    await db.commit()
    return orm, responses


async def begin_negotiation(db: AsyncSession, deal_id: str, supplier_id: str, actor: str) -> DealORM:
    orm, _ = await _apply_pipeline_op(db, deal_id, lambda p: p.begin_negotiation(supplier_id, actor))
    return orm


async def add_note(db: AsyncSession, deal_id: str, note: str, actor: str) -> DealORM:
    orm, _ = await _apply_pipeline_op(db, deal_id, lambda p: p.add_negotiation_note(note, actor))
    return orm


async def send_proposal(
    db: AsyncSession,
    deal_id: str,
    unit_price_usd: float,
    quantity: float,
    supplier_cost_usd: float,
    actor: str,
    valid_days: int,
) -> tuple[DealORM, QuotationORM]:
    def _op(pipeline: DealPipeline):
        return pipeline.send_proposal(unit_price_usd, quantity, supplier_cost_usd, actor, valid_days)

    orm, quotation = await _apply_pipeline_op(db, deal_id, _op)

    # Persist quotation
    existing = await db.execute(select(QuotationORM).where(QuotationORM.deal_id == deal_id))
    q_orm = existing.scalar_one_or_none()
    if q_orm:
        q_orm.unit_price_usd = quotation.unit_price_usd
        q_orm.quantity = quotation.quantity
        q_orm.supplier_cost_usd = quotation.supplier_cost_usd
        q_orm.total_price_usd = quotation.total_price_usd
        q_orm.broker_margin_usd = quotation.broker_margin_usd
        q_orm.margin_pct = quotation.margin_pct
        q_orm.valid_days = valid_days
    else:
        q_orm = QuotationORM(
            deal_id=deal_id,
            unit_price_usd=quotation.unit_price_usd,
            quantity=quotation.quantity,
            supplier_cost_usd=quotation.supplier_cost_usd,
            total_price_usd=quotation.total_price_usd,
            broker_margin_usd=quotation.broker_margin_usd,
            margin_pct=quotation.margin_pct,
            valid_days=valid_days,
        )
        db.add(q_orm)
    await db.commit()
    await db.refresh(orm, ["events", "quotation"])
    return orm, q_orm


async def close_won(db: AsyncSession, deal_id: str, revenue_usd: float | None, actor: str) -> DealORM:
    orm, _ = await _apply_pipeline_op(db, deal_id, lambda p: p.close_won(revenue_usd, actor))
    return orm


async def close_lost(db: AsyncSession, deal_id: str, reason: str, actor: str) -> DealORM:
    orm, _ = await _apply_pipeline_op(db, deal_id, lambda p: p.close_lost(reason, actor))
    return orm


# ──────────────────────────────────────────────
# Revenue snapshot
# ──────────────────────────────────────────────

async def revenue_snapshot(
    db: AsyncSession,
    team_name: str | None = None,
    period: str = "all-time",
) -> RevenueSnapshotResponse:
    q = select(DealORM)
    if team_name:
        q = q.where(DealORM.team_name == team_name)
    rows = (await db.execute(q)).scalars().all()

    # Convert to domain Deals for compute_revenue_snapshot
    deals = [_orm_to_domain_deal(r) for r in rows]
    # Inject revenue/margin from ORM directly
    for d, r in zip(deals, rows):
        d.revenue_usd = r.revenue_usd
        d.broker_margin_usd = r.broker_margin_usd

    snap = compute_revenue_snapshot(deals, period)
    return RevenueSnapshotResponse(**snap.model_dump())
