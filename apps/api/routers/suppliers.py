from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.db import SupplierORM
from models.schemas import SupplierResponse, UpsertSupplierRequest

router = APIRouter(prefix="/suppliers", tags=["suppliers"])


def _to_response(s: SupplierORM) -> SupplierResponse:
    cats = json.loads(s.product_categories) if s.product_categories else []
    return SupplierResponse(
        id=s.id,
        name=s.name,
        contact_email=s.contact_email,
        contact_phone=s.contact_phone,
        product_categories=cats,
        min_order_qty=s.min_order_qty,
        max_order_qty=s.max_order_qty,
        lead_time_days=s.lead_time_days,
        tier=s.tier,
        reliability_score=s.reliability_score,
        avg_margin_pct=s.avg_margin_pct,
        active=s.active,
        created_at=s.created_at,
    )


@router.post("", response_model=SupplierResponse, status_code=201)
async def upsert_supplier(req: UpsertSupplierRequest, db: AsyncSession = Depends(get_db)):
    if req.supplier_id:
        existing = await db.get(SupplierORM, req.supplier_id)
        if existing:
            existing.name = req.name
            existing.contact_email = req.contact_email or existing.contact_email
            existing.contact_phone = req.contact_phone or existing.contact_phone
            existing.product_categories = json.dumps(req.product_categories or json.loads(existing.product_categories or "[]"))
            existing.min_order_qty = req.min_order_qty or existing.min_order_qty
            existing.max_order_qty = req.max_order_qty or existing.max_order_qty
            existing.lead_time_days = req.lead_time_days or existing.lead_time_days
            existing.tier = req.tier
            existing.reliability_score = req.reliability_score
            existing.avg_margin_pct = req.avg_margin_pct
            await db.commit()
            await db.refresh(existing)
            return _to_response(existing)

    s = SupplierORM(
        name=req.name,
        contact_email=req.contact_email,
        contact_phone=req.contact_phone,
        product_categories=json.dumps(req.product_categories),
        min_order_qty=req.min_order_qty,
        max_order_qty=req.max_order_qty,
        lead_time_days=req.lead_time_days,
        tier=req.tier,
        reliability_score=req.reliability_score,
        avg_margin_pct=req.avg_margin_pct,
    )
    if req.supplier_id:
        s.id = req.supplier_id
    db.add(s)
    await db.commit()
    await db.refresh(s)
    return _to_response(s)


@router.get("", response_model=list[SupplierResponse])
async def list_suppliers(
    active_only: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    q = select(SupplierORM)
    if active_only:
        q = q.where(SupplierORM.active == True)
    rows = (await db.execute(q)).scalars().all()
    return [_to_response(s) for s in rows]


@router.get("/{supplier_id}", response_model=SupplierResponse)
async def get_supplier(supplier_id: str, db: AsyncSession = Depends(get_db)):
    s = await db.get(SupplierORM, supplier_id)
    if not s:
        raise HTTPException(404, f"Supplier '{supplier_id}' not found")
    return _to_response(s)


@router.delete("/{supplier_id}", status_code=204)
async def deactivate_supplier(supplier_id: str, db: AsyncSession = Depends(get_db)):
    s = await db.get(SupplierORM, supplier_id)
    if not s:
        raise HTTPException(404, f"Supplier '{supplier_id}' not found")
    s.active = False
    await db.commit()
