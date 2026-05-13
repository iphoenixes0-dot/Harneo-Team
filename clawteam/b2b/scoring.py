"""Lead qualification scoring engine for HARNEO B2B deal automation."""

from __future__ import annotations

from clawteam.b2b.models import (
    BuyerProfile,
    LeadScore,
    PaymentCapability,
    UrgencyLevel,
)

# Minimum total score to qualify a lead
QUALIFICATION_THRESHOLD = 40.0

# Dimension weights (must sum to 1.0)
_WEIGHTS = {
    "urgency": 0.30,
    "budget": 0.30,
    "quantity": 0.20,
    "response_probability": 0.20,
}

_URGENCY_SCORES: dict[UrgencyLevel, float] = {
    UrgencyLevel.critical: 100.0,
    UrgencyLevel.high: 75.0,
    UrgencyLevel.medium: 45.0,
    UrgencyLevel.low: 15.0,
}

_PAYMENT_SCORES: dict[PaymentCapability, float] = {
    PaymentCapability.enterprise: 100.0,
    PaymentCapability.strong: 80.0,
    PaymentCapability.moderate: 55.0,
    PaymentCapability.limited: 20.0,
    PaymentCapability.unknown: 10.0,
}


class LeadScorer:
    """Scores and qualifies buyer leads.

    All scoring is deterministic and rule-based so it can run without any LLM
    call — the multi-agent template layers AI interpretation on top.
    """

    def __init__(
        self,
        qualification_threshold: float = QUALIFICATION_THRESHOLD,
    ) -> None:
        self.qualification_threshold = qualification_threshold

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def score(self, buyer: BuyerProfile) -> LeadScore:
        """Compute a LeadScore for a buyer and attach it in place."""
        urgency = self._score_urgency(buyer)
        budget = self._score_budget(buyer)
        quantity = self._score_quantity(buyer)
        response_prob = self._score_response_probability(buyer)

        total = (
            urgency * _WEIGHTS["urgency"]
            + budget * _WEIGHTS["budget"]
            + quantity * _WEIGHTS["quantity"]
            + response_prob * _WEIGHTS["response_probability"]
        )

        qualified, reason = self._qualify(buyer, total)

        ls = LeadScore(
            urgency_score=round(urgency, 1),
            budget_score=round(budget, 1),
            quantity_score=round(quantity, 1),
            response_probability=round(response_prob, 1),
            total=round(total, 1),
            qualified=qualified,
            rejection_reason=reason,
        )
        buyer.score = ls
        return ls

    def rank(self, buyers: list[BuyerProfile]) -> list[BuyerProfile]:
        """Score all buyers and return them sorted by total score descending."""
        for b in buyers:
            if b.score is None:
                self.score(b)
        return sorted(buyers, key=lambda b: b.score.total if b.score else 0, reverse=True)

    # ------------------------------------------------------------------
    # Dimension scorers
    # ------------------------------------------------------------------

    def _score_urgency(self, buyer: BuyerProfile) -> float:
        base = _URGENCY_SCORES.get(buyer.urgency, 45.0)
        # Boost if raw signal contains urgency keywords
        signal_lower = (buyer.raw_signal + buyer.product_description).lower()
        boost = 0.0
        for kw in ("asap", "urgent", "immediately", "today", "deadline", "rush"):
            if kw in signal_lower:
                boost = 10.0
                break
        return min(base + boost, 100.0)

    def _score_budget(self, buyer: BuyerProfile) -> float:
        payment_score = _PAYMENT_SCORES.get(buyer.payment_capability, 10.0)

        # If an explicit budget is given, cross-validate against payment tier
        if buyer.estimated_budget_usd > 0:
            budget_usd = buyer.estimated_budget_usd
            if budget_usd >= 1_000_000:
                explicit_score = 100.0
            elif budget_usd >= 100_000:
                explicit_score = 80.0
            elif budget_usd >= 10_000:
                explicit_score = 55.0
            elif budget_usd >= 1_000:
                explicit_score = 30.0
            else:
                explicit_score = 10.0
            return (payment_score + explicit_score) / 2.0

        return payment_score

    def _score_quantity(self, buyer: BuyerProfile) -> float:
        if buyer.quantity <= 0:
            return 10.0
        # Log-scale: qty 1 → 10pts, qty 1000 → ~75pts, qty 1M → 100pts
        import math
        score = min(10.0 + 15.0 * math.log10(max(buyer.quantity, 1)), 100.0)
        return round(score, 1)

    def _score_response_probability(self, buyer: BuyerProfile) -> float:
        score = 50.0

        # Contact info completeness
        if buyer.contact_email:
            score += 15.0
        if buyer.contact_phone:
            score += 10.0

        # Referral / warm sources are higher probability
        source_lower = buyer.source.lower()
        if source_lower in ("referral", "partner", "inbound"):
            score += 15.0
        elif source_lower in ("cold_outreach", "scrape", "unknown", ""):
            score -= 10.0

        # Penalise generic/empty descriptions (low intent signal quality)
        if len(buyer.product_description) < 20:
            score -= 10.0

        return max(0.0, min(score, 100.0))

    # ------------------------------------------------------------------
    # Qualification gate
    # ------------------------------------------------------------------

    def _qualify(self, buyer: BuyerProfile, total: float) -> tuple[bool, str]:
        if total < self.qualification_threshold:
            return False, f"Score {total:.1f} below threshold {self.qualification_threshold}"

        # Hard disqualifiers regardless of score
        if buyer.payment_capability == PaymentCapability.limited and buyer.estimated_budget_usd < 500:
            return False, "Budget too small for brokerage economics"

        if not buyer.product_description and not buyer.product_category:
            return False, "No product description — cannot match suppliers"

        return True, ""
