"""Core domain models shared across the automation pipeline."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class NicheIdea:
    keyword: str
    product_type: str  # e.g., printable_planner, wall_art, spreadsheet, canva_template
    target_audience: str
    demand_score: float       # 0.0 - 10.0
    competition_score: float  # 0.0 - 10.0 (higher = more crowded)
    avg_price_usd: float
    seasonality: str = "evergreen"
    notes: str = ""

    @property
    def opportunity_score(self) -> float:
        """Weighted score rewarding high demand, healthy price, and lower competition."""
        price_factor = min(self.avg_price_usd / 15.0, 1.0) * 10.0
        raw = (self.demand_score * 0.5) + ((10.0 - self.competition_score) * 0.35) + (price_factor * 0.15)
        return round(raw, 2)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["opportunity_score"] = self.opportunity_score
        return data


@dataclass
class ProductBrief:
    slug: str
    title_concept: str
    product_type: str
    target_audience: str
    dimensions: list[str]
    color_palette: list[str]
    style_keywords: list[str]
    sections: list[str]
    suggested_price_usd: float
    ai_assisted: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DesignAsset:
    name: str
    kind: str  # product_file | mockup | source_template
    path: Path
    mime_type: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "path": str(self.path),
            "mime_type": self.mime_type,
        }


@dataclass
class ListingDraft:
    title: str
    description: str
    tags: list[str]
    price_usd: float
    state: str = "draft"
    ai_disclosure: str = "Designed with the assistance of AI tools and curated for print/digital quality."
    etsy_listing_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PipelineResult:
    run_id: str
    niche: NicheIdea
    brief: ProductBrief
    assets: list[DesignAsset]
    listing: ListingDraft
    bundle_dir: Path
    status: str = "pending_review"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "status": self.status,
            "created_at": self.created_at,
            "bundle_dir": str(self.bundle_dir),
            "niche": self.niche.to_dict(),
            "brief": self.brief.to_dict(),
            "assets": [asset.to_dict() for asset in self.assets],
            "listing": self.listing.to_dict(),
        }
