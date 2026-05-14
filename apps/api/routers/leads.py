from __future__ import annotations

import sys

from fastapi import APIRouter

sys.path.insert(0, "/app")
from clawteam.b2b.models import BuyerProfile, PaymentCapability, UrgencyLevel
from clawteam.b2b.scoring import LeadScorer
from models.schemas import LeadScoreResponse, ScoreLeadRequest

router = APIRouter(prefix="/leads", tags=["leads"])
_scorer = LeadScorer()


@router.post("/score", response_model=LeadScoreResponse)
async def score_lead(req: ScoreLeadRequest) -> LeadScoreResponse:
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
    return LeadScoreResponse(
        total=score.total,
        urgency_score=score.urgency_score,
        budget_score=score.budget_score,
        quantity_score=score.quantity_score,
        response_probability_score=score.response_probability_score,
        qualified=score.qualified,
        rejection_reason=score.rejection_reason,
    )
