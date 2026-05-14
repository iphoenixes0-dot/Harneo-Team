from __future__ import annotations

import math

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.schemas import (
    AddNoteRequest,
    BeginNegotiationRequest,
    CloseLostRequest,
    CloseWonRequest,
    CreateDealRequest,
    DealListResponse,
    DealResponse,
    MatchSuppliersResponse,
    PaginationMeta,
    QualifyDealRequest,
    QuotationResponse,
    RevenueSnapshotResponse,
    SendProposalRequest,
)
from services import deal_service

router = APIRouter(prefix="/deals", tags=["deals"])


def _deal_response(orm) -> DealResponse:
    events = [
        {"id": e.id, "event_type": e.event_type, "detail": e.detail, "actor": e.actor, "created_at": e.created_at}
        for e in (orm.events or [])
    ]
    quotation = None
    if orm.quotation:
        q = orm.quotation
        quotation = QuotationResponse(
            id=q.id,
            unit_price_usd=q.unit_price_usd,
            quantity=q.quantity,
            supplier_cost_usd=q.supplier_cost_usd,
            total_price_usd=q.total_price_usd,
            broker_margin_usd=q.broker_margin_usd,
            margin_pct=q.margin_pct,
            valid_days=q.valid_days,
            created_at=q.created_at,
        )
    return DealResponse(
        id=orm.id,
        stage=orm.stage,
        company=orm.company,
        contact_name=orm.contact_name,
        contact_email=orm.contact_email,
        contact_phone=orm.contact_phone,
        product_category=orm.product_category,
        product_description=orm.product_description,
        quantity=orm.quantity,
        quantity_unit=orm.quantity_unit,
        urgency=orm.urgency,
        payment_capability=orm.payment_capability,
        estimated_budget_usd=orm.estimated_budget_usd,
        source=orm.source,
        lead_score_total=orm.lead_score_total,
        lead_score_qualified=orm.lead_score_qualified,
        selected_supplier_id=orm.selected_supplier_id,
        negotiation_notes=orm.negotiation_notes,
        revenue_usd=orm.revenue_usd,
        broker_margin_usd=orm.broker_margin_usd,
        loss_reason=orm.loss_reason,
        team_name=orm.team_name,
        assigned_agent=orm.assigned_agent,
        closed_at=orm.closed_at,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        events=events,
        quotation=quotation,
    )


@router.post("", response_model=DealResponse, status_code=201)
async def create_deal(req: CreateDealRequest, db: AsyncSession = Depends(get_db)):
    orm = await deal_service.create_deal(db, req)
    return _deal_response(orm)


@router.get("", response_model=DealListResponse)
async def list_deals(
    stage: str | None = Query(None),
    team_name: str | None = Query(None),
    assigned_agent: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    rows, total = await deal_service.list_deals(db, stage, team_name, assigned_agent, page, page_size)
    return DealListResponse(
        items=[_deal_response(r) for r in rows],
        meta=PaginationMeta(total=total, page=page, page_size=page_size, pages=math.ceil(total / page_size)),
    )


@router.get("/snapshot", response_model=RevenueSnapshotResponse)
async def revenue_snapshot(
    team_name: str | None = Query(None),
    period: str = Query("all-time"),
    db: AsyncSession = Depends(get_db),
):
    return await deal_service.revenue_snapshot(db, team_name, period)


@router.get("/{deal_id}", response_model=DealResponse)
async def get_deal(deal_id: str, db: AsyncSession = Depends(get_db)):
    orm = await deal_service.get_deal(db, deal_id)
    if not orm:
        raise HTTPException(404, f"Deal '{deal_id}' not found")
    return _deal_response(orm)


@router.post("/{deal_id}/qualify", response_model=DealResponse)
async def qualify(deal_id: str, req: QualifyDealRequest, db: AsyncSession = Depends(get_db)):
    try:
        orm = await deal_service.qualify_deal(db, deal_id, req.actor)
    except (ValueError, Exception) as exc:
        raise HTTPException(400, str(exc))
    return _deal_response(orm)


@router.post("/{deal_id}/match-suppliers", response_model=MatchSuppliersResponse)
async def match_suppliers(deal_id: str, db: AsyncSession = Depends(get_db)):
    try:
        orm, matches = await deal_service.match_suppliers(db, deal_id, "supplier-matcher")
    except (ValueError, Exception) as exc:
        raise HTTPException(400, str(exc))
    return MatchSuppliersResponse(deal_id=deal_id, stage=orm.stage, matches=matches)


@router.post("/{deal_id}/begin-negotiation", response_model=DealResponse)
async def begin_negotiation(deal_id: str, req: BeginNegotiationRequest, db: AsyncSession = Depends(get_db)):
    try:
        orm = await deal_service.begin_negotiation(db, deal_id, req.supplier_id, req.actor)
    except (ValueError, Exception) as exc:
        raise HTTPException(400, str(exc))
    return _deal_response(orm)


@router.post("/{deal_id}/notes", response_model=DealResponse)
async def add_note(deal_id: str, req: AddNoteRequest, db: AsyncSession = Depends(get_db)):
    try:
        orm = await deal_service.add_note(db, deal_id, req.note, req.actor)
    except ValueError as exc:
        raise HTTPException(404, str(exc))
    return _deal_response(orm)


@router.post("/{deal_id}/proposal", response_model=DealResponse)
async def send_proposal(deal_id: str, req: SendProposalRequest, db: AsyncSession = Depends(get_db)):
    try:
        orm, _ = await deal_service.send_proposal(
            db, deal_id, req.unit_price_usd, req.quantity, req.supplier_cost_usd, req.actor, req.valid_days
        )
    except (ValueError, Exception) as exc:
        raise HTTPException(400, str(exc))
    return _deal_response(orm)


@router.post("/{deal_id}/close-won", response_model=DealResponse)
async def close_won(deal_id: str, req: CloseWonRequest, db: AsyncSession = Depends(get_db)):
    try:
        orm = await deal_service.close_won(db, deal_id, req.revenue_usd, req.actor)
    except (ValueError, Exception) as exc:
        raise HTTPException(400, str(exc))
    return _deal_response(orm)


@router.post("/{deal_id}/close-lost", response_model=DealResponse)
async def close_lost(deal_id: str, req: CloseLostRequest, db: AsyncSession = Depends(get_db)):
    try:
        orm = await deal_service.close_lost(db, deal_id, req.reason, req.actor)
    except (ValueError, Exception) as exc:
        raise HTTPException(400, str(exc))
    return _deal_response(orm)
