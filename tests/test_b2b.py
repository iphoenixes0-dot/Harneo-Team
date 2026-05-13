"""Tests for HARNEO B2B deal automation module."""

from __future__ import annotations

import pytest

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


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def high_value_buyer() -> BuyerProfile:
    return BuyerProfile(
        company="AcmeCorp",
        contact_name="Jane Smith",
        contact_email="jane@acme.com",
        contact_phone="+1-555-0100",
        product_category="industrial fasteners",
        product_description="Need 50,000 stainless steel bolts M8x30 immediately for production line",
        quantity=50_000,
        quantity_unit="pcs",
        urgency=UrgencyLevel.critical,
        payment_capability=PaymentCapability.strong,
        estimated_budget_usd=75_000,
        source="referral",
    )


@pytest.fixture
def low_value_buyer() -> BuyerProfile:
    return BuyerProfile(
        company="TinyCo",
        product_description="",
        quantity=0,
        urgency=UrgencyLevel.low,
        payment_capability=PaymentCapability.limited,
        estimated_budget_usd=100,
        source="scrape",
    )


@pytest.fixture
def supplier_a() -> Supplier:
    return Supplier(
        name="FastBolt Industries",
        product_categories=["industrial fasteners", "bolts", "screws"],
        min_order_qty=1_000,
        max_order_qty=500_000,
        lead_time_days=5,
        tier=SupplierTier.preferred,
        reliability_score=95.0,
        avg_margin_pct=18.0,
    )


@pytest.fixture
def supplier_b() -> Supplier:
    return Supplier(
        name="GenericParts Ltd",
        product_categories=["electronics", "connectors"],
        min_order_qty=100,
        max_order_qty=10_000,
        lead_time_days=14,
        tier=SupplierTier.standard,
        reliability_score=60.0,
        avg_margin_pct=10.0,
    )


@pytest.fixture
def deal(high_value_buyer: BuyerProfile) -> Deal:
    return Deal(buyer=high_value_buyer)


# ---------------------------------------------------------------------------
# LeadScorer tests
# ---------------------------------------------------------------------------

class TestLeadScorer:
    def test_high_value_buyer_qualifies(self, high_value_buyer: BuyerProfile) -> None:
        scorer = LeadScorer()
        score = scorer.score(high_value_buyer)

        assert score.qualified is True
        assert score.total >= 60.0
        assert score.urgency_score >= 75.0  # critical urgency
        assert score.budget_score >= 60.0    # strong payment + large budget

    def test_low_value_buyer_rejected(self, low_value_buyer: BuyerProfile) -> None:
        scorer = LeadScorer()
        score = scorer.score(low_value_buyer)

        assert score.qualified is False
        assert score.total < 40.0
        assert score.rejection_reason != ""

    def test_urgency_keyword_boost(self) -> None:
        buyer = BuyerProfile(
            company="X",
            product_description="Need components ASAP for deadline",
            urgency=UrgencyLevel.medium,
            payment_capability=PaymentCapability.moderate,
        )
        scorer = LeadScorer()
        score = scorer.score(buyer)
        # medium urgency base = 45, boost should push above 45
        assert score.urgency_score > 45.0

    def test_rank_sorts_by_score(self, high_value_buyer: BuyerProfile, low_value_buyer: BuyerProfile) -> None:
        scorer = LeadScorer()
        ranked = scorer.rank([low_value_buyer, high_value_buyer])
        assert ranked[0].company == high_value_buyer.company

    def test_score_attached_to_buyer(self, high_value_buyer: BuyerProfile) -> None:
        scorer = LeadScorer()
        scorer.score(high_value_buyer)
        assert high_value_buyer.score is not None
        assert high_value_buyer.score.total > 0

    def test_quantity_score_log_scale(self) -> None:
        scorer = LeadScorer()
        small = BuyerProfile(company="A", product_description="widgets", quantity=10)
        large = BuyerProfile(company="B", product_description="widgets", quantity=1_000_000)
        scorer.score(small)
        scorer.score(large)
        assert large.score.quantity_score > small.score.quantity_score

    def test_no_product_info_rejected(self) -> None:
        buyer = BuyerProfile(
            company="X",
            urgency=UrgencyLevel.critical,
            payment_capability=PaymentCapability.enterprise,
            estimated_budget_usd=500_000,
        )
        scorer = LeadScorer()
        score = scorer.score(buyer)
        assert score.qualified is False
        assert "product" in score.rejection_reason.lower()

    def test_custom_threshold(self, high_value_buyer: BuyerProfile) -> None:
        strict = LeadScorer(qualification_threshold=95.0)
        score = strict.score(high_value_buyer)
        # Even a good lead won't pass 95
        assert score.qualified is False


# ---------------------------------------------------------------------------
# DealPipeline tests
# ---------------------------------------------------------------------------

class TestDealPipeline:
    def test_full_happy_path(self, deal: Deal, supplier_a: Supplier, supplier_b: Supplier) -> None:
        pipeline = DealPipeline(deal)

        assert deal.stage == DealStage.prospecting
        pipeline.qualify("qualification-agent")
        assert deal.stage == DealStage.qualified

        matches = pipeline.match_suppliers([supplier_a, supplier_b])
        assert deal.stage == DealStage.supplier_matched
        assert len(matches) >= 1
        # supplier_a should rank higher (better category fit + preferred tier)
        assert matches[0].supplier_id == supplier_a.id

        pipeline.begin_negotiation(supplier_a.id, "negotiation-agent")
        assert deal.stage == DealStage.negotiating

        pipeline.add_negotiation_note("Anchored at $1.80/unit. Buyer countered $1.60.", "negotiation-agent")
        assert "Anchored" in deal.negotiation_notes

        q = pipeline.send_proposal(
            unit_price_usd=1.75,
            quantity=50_000,
            supplier_cost_usd=1.40,
            actor="deal-executor",
        )
        assert deal.stage == DealStage.proposal_sent
        assert q.total_price_usd == pytest.approx(87_500.0)
        assert q.broker_margin_usd == pytest.approx(17_500.0)
        assert q.margin_pct == pytest.approx(20.0)

        pipeline.close_won(actor="deal-executor")
        assert deal.stage == DealStage.closed_won
        assert deal.revenue_usd == pytest.approx(87_500.0)
        assert deal.broker_margin_usd == pytest.approx(17_500.0)
        assert deal.closed_at != ""

    def test_close_lost_from_prospecting(self, deal: Deal) -> None:
        pipeline = DealPipeline(deal)
        pipeline.close_lost("Budget withdrawn", "deal-commander")
        assert deal.stage == DealStage.closed_lost
        assert deal.closed_at != ""

    def test_invalid_transition_raises(self, deal: Deal) -> None:
        pipeline = DealPipeline(deal)
        with pytest.raises(PipelineError, match="Cannot transition"):
            pipeline.begin_negotiation("some-id")

    def test_cannot_re_open_closed_deal(self, deal: Deal) -> None:
        pipeline = DealPipeline(deal)
        pipeline.close_lost("Cancelled")
        with pytest.raises(PipelineError):
            pipeline.qualify()

    def test_unknown_supplier_for_negotiation(self, deal: Deal, supplier_a: Supplier) -> None:
        pipeline = DealPipeline(deal)
        pipeline.qualify()
        pipeline.match_suppliers([supplier_a])
        with pytest.raises(PipelineError, match="not in matched list"):
            pipeline.begin_negotiation("nonexistent-supplier-id")

    def test_events_audit_trail(self, deal: Deal) -> None:
        pipeline = DealPipeline(deal)
        pipeline.qualify("qa")
        events = [e.event_type for e in deal.events]
        assert "deal_created" in events or "stage_changed" in events

    def test_stage_change_hook_fires(self, deal: Deal) -> None:
        fired: list[str] = []
        pipeline = DealPipeline(deal)
        pipeline.on_stage_change(lambda d, stage: fired.append(stage))
        pipeline.qualify()
        assert "qualified" in fired

    def test_match_suppliers_no_active_suppliers(self, deal: Deal) -> None:
        inactive = Supplier(
            name="Dead Co",
            product_categories=["industrial fasteners"],
            active=False,
        )
        pipeline = DealPipeline(deal)
        pipeline.qualify()
        matches = pipeline.match_suppliers([inactive])
        assert matches == []

    def test_close_won_uses_quotation_revenue(self, deal: Deal, supplier_a: Supplier) -> None:
        pipeline = DealPipeline(deal)
        pipeline.qualify()
        pipeline.match_suppliers([supplier_a])
        pipeline.begin_negotiation(supplier_a.id)
        pipeline.send_proposal(unit_price_usd=2.0, quantity=1000, supplier_cost_usd=1.5)
        pipeline.close_won()  # no explicit revenue — should use quotation
        assert deal.revenue_usd == pytest.approx(2000.0)


# ---------------------------------------------------------------------------
# Revenue snapshot tests
# ---------------------------------------------------------------------------

class TestRevenueSnapshot:
    def _make_closed_won(self, revenue: float, margin: float, category: str = "") -> Deal:
        buyer = BuyerProfile(
            company="X",
            product_category=category,
            product_description="test product",
        )
        d = Deal(buyer=buyer, stage=DealStage.closed_won, revenue_usd=revenue, broker_margin_usd=margin)
        return d

    def test_empty_snapshot(self) -> None:
        snap = compute_revenue_snapshot([])
        assert snap.total_deals == 0
        assert snap.conversion_rate_pct == 0.0

    def test_conversion_rate(self) -> None:
        deals = [
            self._make_closed_won(10_000, 1_500),
            Deal(buyer=BuyerProfile(company="Y", product_description="x"), stage=DealStage.closed_lost),
            Deal(buyer=BuyerProfile(company="Z", product_description="x"), stage=DealStage.prospecting),
        ]
        snap = compute_revenue_snapshot(deals)
        assert snap.total_deals == 3
        assert snap.closed_won == 1
        assert snap.conversion_rate_pct == pytest.approx(33.33, abs=0.1)

    def test_revenue_totals(self) -> None:
        deals = [
            self._make_closed_won(50_000, 8_000),
            self._make_closed_won(30_000, 5_000),
        ]
        snap = compute_revenue_snapshot(deals, period="Q1-2026")
        assert snap.total_revenue_usd == pytest.approx(80_000)
        assert snap.total_margin_usd == pytest.approx(13_000)
        assert snap.avg_deal_value_usd == pytest.approx(40_000)
        assert snap.period == "Q1-2026"

    def test_top_categories(self) -> None:
        deals = [
            self._make_closed_won(1000, 100, "steel"),
            self._make_closed_won(1000, 100, "steel"),
            self._make_closed_won(1000, 100, "chemicals"),
        ]
        snap = compute_revenue_snapshot(deals)
        assert snap.top_categories[0] == "steel"


# ---------------------------------------------------------------------------
# Template loading test
# ---------------------------------------------------------------------------

class TestB2BTemplate:
    def test_template_loads(self) -> None:
        from clawteam.templates import load_template
        tmpl = load_template("b2b-deal-automation")
        assert tmpl.name == "b2b-deal-automation"
        assert tmpl.leader.name == "deal-commander"
        agent_names = {a.name for a in tmpl.agents}
        assert "demand-scout" in agent_names
        assert "qualification-agent" in agent_names
        assert "supplier-matcher" in agent_names
        assert "negotiation-agent" in agent_names
        assert "deal-executor" in agent_names
        assert "revenue-analyst" in agent_names
        assert len(tmpl.tasks) == 7

    def test_template_task_variable_substitution(self) -> None:
        from clawteam.templates import load_template, render_task
        tmpl = load_template("b2b-deal-automation")
        rendered = render_task(
            tmpl.leader.task,
            goal="sell industrial chemicals to EU buyers",
            team_name="harneo-1",
        )
        assert "sell industrial chemicals" in rendered
        assert "harneo-1" in rendered
        assert "{goal}" not in rendered
        assert "{team_name}" not in rendered
