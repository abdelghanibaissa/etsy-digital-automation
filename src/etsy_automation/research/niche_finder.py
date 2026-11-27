"""Niche discovery and opportunity scoring engine."""

from __future__ import annotations

from etsy_automation.models import NicheIdea


DEFAULT_SEED_NICHES: list[NicheIdea] = [
    NicheIdea(
        keyword="ADHD minimalist daily planner printable",
        product_type="printable_planner",
        target_audience="busy adults and students seeking low-clutter focus layouts",
        demand_score=8.8,
        competition_score=5.9,
        avg_price_usd=6.50,
        seasonality="evergreen",
        notes="High repeat demand; clean visual hierarchy differentiates from cluttered competitors.",
    ),
    NicheIdea(
        keyword="small business bookkeeping spreadsheet",
        product_type="spreadsheet",
        target_audience="freelancers, Etsy sellers, and solopreneurs",
        demand_score=8.6,
        competition_score=5.4,
        avg_price_usd=14.99,
        seasonality="evergreen_q1_spike",
        notes="Higher price point with strong tax-season and New Year spikes.",
    ),
    NicheIdea(
        keyword="japandi neutral botanical wall art set",
        product_type="wall_art",
        target_audience="minimalist home decorators and apartment renters",
        demand_score=8.2,
        competition_score=6.3,
        avg_price_usd=9.00,
        seasonality="evergreen",
        notes="Multi-size print ratios (2:3, 3:4, 4:5, A4) boost perceived value.",
    ),
    NicheIdea(
        keyword="wedding welcome sign minimalist template",
        product_type="canva_template",
        target_audience="DIY brides and event planners",
        demand_score=9.1,
        competition_score=6.8,
        avg_price_usd=11.50,
        seasonality="spring_summer_peak",
        notes="Editable Canva templates convert strongly with instant-access instructions.",
    ),
    NicheIdea(
        keyword="home cleaning checklist bundle printable",
        product_type="printable_planner",
        target_audience="families and busy homeowners",
        demand_score=7.9,
        competition_score=4.6,
        avg_price_usd=5.99,
        seasonality="evergreen_spring_spike",
        notes="Lower competition sub-niche; pairs well with declutter challenges.",
    ),
]


class NicheFinder:
    """Ranks candidate digital product niches by opportunity score.

    Extend `discover()` to pull live signals from Etsy Open API v3,
    Google Trends, or CSV exports from research tools like eRank/EverBee.
    """

    def __init__(self, seeds: list[NicheIdea] | None = None) -> None:
        self._seeds = seeds if seeds is not None else list(DEFAULT_SEED_NICHES)

    def discover(self, product_type: str | None = None, limit: int = 5) -> list[NicheIdea]:
        candidates = self._seeds
        if product_type:
            candidates = [c for c in candidates if c.product_type == product_type]
        ranked = sorted(candidates, key=lambda item: item.opportunity_score, reverse=True)
        return ranked[:limit]

    def from_custom_keyword(self, keyword: str, product_type: str = "printable_planner") -> NicheIdea:
        return NicheIdea(
            keyword=keyword.strip(),
            product_type=product_type,
            target_audience="Etsy digital download buyers looking for ready-to-use templates",
            demand_score=7.5,
            competition_score=5.0,
            avg_price_usd=7.99,
            seasonality="evergreen",
            notes="Custom user-supplied niche keyword.",
        )
