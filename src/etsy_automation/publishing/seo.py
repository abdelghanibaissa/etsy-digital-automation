"""Generates Etsy-compliant SEO titles, 13 tags, and product descriptions."""

from __future__ import annotations

from etsy_automation.models import ListingDraft, ProductBrief


class SEOGenerator:
    MAX_TITLE_LEN = 140
    MAX_TAGS = 13
    MAX_TAG_LEN = 20

    def generate(self, brief: ProductBrief, default_state: str = "draft") -> ListingDraft:
        title = self._build_title(brief)
        tags = self._build_tags(brief)
        description = self._build_description(brief)
        return ListingDraft(
            title=title,
            description=description,
            tags=tags,
            price_usd=brief.suggested_price_usd,
            state=default_state,
        )

    def _build_title(self, brief: ProductBrief) -> str:
        raw = f"{brief.title_concept} | Digital Download | Minimalist Printable Template"
        return raw[: self.MAX_TITLE_LEN].rstrip(" |-")

    def _build_tags(self, brief: ProductBrief) -> list[str]:
        base_words = [w.lower() for w in brief.title_concept.split() if len(w) > 2]
        candidates = [
            "digital download",
            "instant download",
            "printable template",
            "minimalist design",
            "etsy printable",
            brief.product_type.replace("_", " "),
            *brief.style_keywords,
            *[f"{w} printable" for w in base_words],
            *[f"{w} template" for w in base_words],
            "gift idea",
            "home organization",
            "digital product",
        ]
        tags: list[str] = []
        seen: set[str] = set()
        for candidate in candidates:
            tag = candidate.strip().lower()[: self.MAX_TAG_LEN].strip()
            if tag and tag not in seen:
                seen.add(tag)
                tags.append(tag)
            if len(tags) == self.MAX_TAGS:
                break
        return tags

    def _build_description(self, brief: ProductBrief) -> str:
        dims = "\n".join(f"- {dim}" for dim in brief.dimensions)
        sections = "\n".join(f"- {sec}" for sec in brief.sections)
        return (
            f"{brief.title_concept} — Instant Digital Download\n\n"
            f"Designed for {brief.target_audience}.\n\n"
            f"WHAT'S INCLUDED:\n{dims}\n\n"
            f"LAYOUT HIGHLIGHTS:\n{sections}\n\n"
            "HOW IT WORKS:\n"
            "1. Purchase this listing.\n"
            "2. Download your files instantly from your Etsy Purchases page.\n"
            "3. Print at home, at a local print shop, or use digitally.\n\n"
            "PLEASE NOTE:\n"
            "- This is a digital download; no physical item will be shipped.\n"
            "- Created with the assistance of AI design tools and manually reviewed for quality.\n"
        )
