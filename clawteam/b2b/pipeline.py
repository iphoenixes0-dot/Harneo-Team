"""Deal pipeline state machine for HARNEO B2B deal automation."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from clawteam.b2b.models import (
    Deal,
    DealEvent,
    DealStage,
    Quotation,
    RevenueSnapshot,
    Supplier,
    SupplierMatch,
)

# Valid forward transitions in the pipeline
_TRANSITIONS: dict[DealStage, set[DealStage]] = {
    DealStage.prospecting: {DealStage.qualified, DealStage.closed_lost},
    DealStage.qualified: {DealStage.supplier_matched, DealStage.closed_lost},
    DealStage.supplier_matched: {DealStage.negotiating, DealStage.closed_lost},
    DealStage.negotiating: {DealStage.proposal_sent, DealStage.closed_lost},
    DealStage.proposal_sent: {DealStage.closed_won, DealStage.negotiating, DealStage.closed_lost},
    DealStage.closed_won: set(),
    DealStage.closed_lost: set(),
}


class PipelineError(Exception):
    """Raised on illegal stage transitions or missing preconditions."""


class DealPipeline:
    """Manages the lifecycle of a single B2B deal.

    All mutations emit DealEvents for audit purposes. External callers
    (MCP tools, agent prompts) interact with the deal exclusively through
    this class so invariants are always enforced.
    """

    def __init__(self, deal: Deal) -> None:
        self.deal = deal
        self._hooks: list[Callable[[Deal, str], None]] = []

    # ------------------------------------------------------------------
    # Hook support (e.g. for notifications, CRM sync)
    # ------------------------------------------------------------------

    def on_stage_change(self, fn: Callable[[Deal, str], None]) -> None:
        """Register a callback invoked on every stage transition."""
        self._hooks.append(fn)

    # ------------------------------------------------------------------
    # Stage transitions
    # ------------------------------------------------------------------

    def qualify(self, actor: str = "qualification-agent") -> None:
        """Advance from prospecting → qualified."""
        self._transition(DealStage.qualified, actor)

    def match_suppliers(
        self,
        suppliers: list[Supplier],
        actor: str = "supplier-matcher",
    ) -> list[SupplierMatch]:
        """Score and attach supplier matches, advance to supplier_matched."""
        matches = self._rank_suppliers(suppliers)
        self.deal.matched_suppliers = matches
        self._transition(DealStage.supplier_matched, actor)
        detail = ", ".join(f"{m.supplier_name}({m.match_score:.0f})" for m in matches[:3])
        self.deal.add_event("suppliers_ranked", detail, actor)
        return matches

    def begin_negotiation(
        self,
        supplier_id: str,
        actor: str = "negotiation-agent",
    ) -> None:
        """Select a supplier and enter negotiation stage."""
        # Check transition validity before checking supplier (clearer error first)
        allowed = _TRANSITIONS.get(self.deal.stage, set())
        if DealStage.negotiating not in allowed:
            raise PipelineError(
                f"Cannot transition {self.deal.stage.value} → {DealStage.negotiating.value}. "
                f"Allowed: {[s.value for s in allowed]}"
            )
        ids = {m.supplier_id for m in self.deal.matched_suppliers}
        if supplier_id not in ids:
            raise PipelineError(f"Supplier '{supplier_id}' not in matched list")
        self.deal.selected_supplier_id = supplier_id
        self._transition(DealStage.negotiating, actor)

    def send_proposal(
        self,
        unit_price_usd: float,
        quantity: float,
        supplier_cost_usd: float,
        actor: str = "deal-executor",
        valid_days: int = 7,
    ) -> Quotation:
        """Build a quotation and advance to proposal_sent."""
        total = unit_price_usd * quantity
        margin = total - supplier_cost_usd * quantity
        margin_pct = (margin / total * 100.0) if total > 0 else 0.0

        from datetime import timedelta
        valid_until = (
            datetime.now(timezone.utc) + timedelta(days=valid_days)
        ).isoformat()

        q = Quotation(
            unit_price_usd=round(unit_price_usd, 4),
            total_price_usd=round(total, 2),
            broker_margin_usd=round(margin, 2),
            margin_pct=round(margin_pct, 2),
            valid_until=valid_until,
        )
        self.deal.quotation = q
        self._transition(DealStage.proposal_sent, actor)
        self.deal.add_event(
            "proposal_sent",
            f"${total:,.2f} total / ${margin:,.2f} margin ({margin_pct:.1f}%)",
            actor,
        )
        return q

    def close_won(
        self,
        revenue_usd: float | None = None,
        actor: str = "deal-executor",
    ) -> None:
        """Mark deal closed-won and record revenue."""
        if revenue_usd is None and self.deal.quotation:
            revenue_usd = self.deal.quotation.total_price_usd
        self.deal.revenue_usd = revenue_usd or 0.0
        self.deal.broker_margin_usd = (
            self.deal.quotation.broker_margin_usd
            if self.deal.quotation
            else 0.0
        )
        self.deal.closed_at = datetime.now(timezone.utc).isoformat()
        self._transition(DealStage.closed_won, actor)

    def close_lost(self, reason: str = "", actor: str = "deal-commander") -> None:
        """Mark deal closed-lost."""
        self.deal.closed_at = datetime.now(timezone.utc).isoformat()
        self._transition(DealStage.closed_lost, actor)
        if reason:
            self.deal.add_event("lost_reason", reason, actor)

    def add_negotiation_note(self, note: str, actor: str = "") -> None:
        """Append a negotiation note without changing stage."""
        self.deal.negotiation_notes = (
            (self.deal.negotiation_notes + "\n" + note).strip()
        )
        self.deal.add_event("negotiation_note", note, actor)

    # ------------------------------------------------------------------
    # Supplier ranking
    # ------------------------------------------------------------------

    def _rank_suppliers(self, suppliers: list[Supplier]) -> list[SupplierMatch]:
        buyer = self.deal.buyer
        scored: list[SupplierMatch] = []

        for s in suppliers:
            if not s.active:
                continue

            # Category match
            cat_match = any(
                c.lower() in (buyer.product_category + " " + buyer.product_description).lower()
                for c in s.product_categories
            )
            category_score = 40.0 if cat_match else 5.0

            # Quantity feasibility
            qty = buyer.quantity
            qty_score = 0.0
            if qty <= 0 or (s.min_order_qty <= qty <= s.max_order_qty) or (s.max_order_qty == 0):
                qty_score = 30.0
            elif qty < s.min_order_qty:
                qty_score = 10.0

            # Reliability
            reliability_score = s.reliability_score * 0.20
            # Tier bonus
            tier_bonus = {"preferred": 10.0, "verified": 6.0, "standard": 2.0, "trial": 0.0}.get(
                s.tier.value, 0.0
            )

            match_score = min(category_score + qty_score + reliability_score + tier_bonus, 100.0)

            # Estimate brokerage margin (rough: 15% of deal value for non-preferred)
            margin_multiplier = {"preferred": 0.20, "verified": 0.15, "standard": 0.12, "trial": 0.08}.get(
                s.tier.value, 0.12
            )
            estimated_margin = buyer.estimated_budget_usd * margin_multiplier

            scored.append(
                SupplierMatch(
                    supplier_id=s.id,
                    supplier_name=s.name,
                    match_score=round(match_score, 1),
                    estimated_margin_usd=round(estimated_margin, 2),
                )
            )

        return sorted(scored, key=lambda m: m.match_score, reverse=True)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _transition(self, target: DealStage, actor: str) -> None:
        current = self.deal.stage
        allowed = _TRANSITIONS.get(current, set())
        if target not in allowed:
            raise PipelineError(
                f"Cannot transition {current.value} → {target.value}. "
                f"Allowed: {[s.value for s in allowed]}"
            )
        self.deal.stage = target
        self.deal.add_event(
            "stage_changed",
            f"{current.value} → {target.value}",
            actor,
        )
        for hook in self._hooks:
            try:
                hook(self.deal, target.value)
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Revenue analytics helper (pure function, no I/O)
# ---------------------------------------------------------------------------

def compute_revenue_snapshot(deals: list[Deal], period: str = "") -> RevenueSnapshot:
    """Aggregate closed deals into a RevenueSnapshot."""
    closed_won = [d for d in deals if d.stage == DealStage.closed_won]
    closed_lost = [d for d in deals if d.stage == DealStage.closed_lost]
    total = len(deals)
    won = len(closed_won)
    lost = len(closed_lost)

    total_revenue = sum(d.revenue_usd for d in closed_won)
    total_margin = sum(d.broker_margin_usd for d in closed_won)
    avg_deal = total_revenue / won if won > 0 else 0.0
    avg_margin_pct = (total_margin / total_revenue * 100.0) if total_revenue > 0 else 0.0
    conversion = (won / total * 100.0) if total > 0 else 0.0

    # Top categories by deal count
    from collections import Counter
    cat_counts: Counter[str] = Counter(
        d.buyer.product_category for d in closed_won if d.buyer.product_category
    )
    top_cats = [c for c, _ in cat_counts.most_common(5)]

    return RevenueSnapshot(
        period=period,
        total_deals=total,
        closed_won=won,
        closed_lost=lost,
        conversion_rate_pct=round(conversion, 2),
        total_revenue_usd=round(total_revenue, 2),
        total_margin_usd=round(total_margin, 2),
        avg_deal_value_usd=round(avg_deal, 2),
        avg_margin_pct=round(avg_margin_pct, 2),
        top_categories=top_cats,
    )
