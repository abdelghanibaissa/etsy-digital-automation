"""Converts a scored NicheIdea into an actionable ProductBrief."""

from __future__ import annotations

import re

from etsy_automation.models import NicheIdea, ProductBrief


PRODUCT_DEFAULTS: dict[str, dict[str, list[str]]] = {
    "printable_planner": {
        "dimensions": ["US Letter (8.5x11 in)", "A4 (210x297 mm)", "A5 (148x210 mm)"],
        "palette": ["#F7F4EF", "#2F3E46", "#84A98C", "#CAD2C5"],
        "sections": ["Top 3 Priorities", "Time-Blocked Schedule", "Quick Tasks", "Notes & Wins"],
    },
    "wall_art": {
        "dimensions": ["2:3 Ratio (24x36 in)", "3:4 Ratio (18x24 in)", "4:5 Ratio (16x20 in)", "A4"],
        "palette": ["#F4EFE6", "#D8C3A5", "#8E8D8A", "#2B2D42"],
        "sections": ["Primary Focal Composition", "Balanced Negative Space", "300 DPI Print Frame"],
    },
    "spreadsheet": {
        "dimensions": ["Google Sheets", "Microsoft Excel (.xlsx)"],
        "palette": ["#FFFFFF", "#1B4332", "#52B788", "#D8F3DC"],
        "sections": ["Dashboard Overview", "Monthly Transactions", "Category Summary", "Setup Guide"],
    },
    "canva_template": {
        "dimensions": ["18x24 in", "24x36 in", "Instagram Story (1080x1920 px)"],
        "palette": ["#FAF8F5", "#3D3A37", "#C6AC8F", "#EAE0D5"],
        "sections": ["Editable Canva Link PDF", "Font & Color Guide", "Print Instructions"],
    },
}


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "digital-product"


class BriefBuilder:
    def build(self, niche: NicheIdea) -> ProductBrief:
        preset = PRODUCT_DEFAULTS.get(niche.product_type, PRODUCT_DEFAULTS["printable_planner"])
        title_concept = niche.keyword.strip().title()
        return ProductBrief(
            slug=slugify(niche.keyword),
            title_concept=title_concept,
            product_type=niche.product_type,
            target_audience=niche.target_audience,
            dimensions=list(preset["dimensions"]),
            color_palette=list(preset["palette"]),
            style_keywords=["minimalist", "clean typography", "modern", "instant download"],
            sections=list(preset["sections"]),
            suggested_price_usd=round(niche.avg_price_usd, 2),
        )
