"""Generates Etsy listing mockup preview graphics."""

from __future__ import annotations

from html import escape
from pathlib import Path

from etsy_automation.models import DesignAsset, ProductBrief


class MockupRenderer:
    """Renders a clean Etsy listing cover preview (SVG by default, extendable to Pillow PNGs)."""

    def render(self, brief: ProductBrief, output_dir: Path) -> list[DesignAsset]:
        output_dir.mkdir(parents=True, exist_ok=True)
        bg, ink, accent, soft = (brief.color_palette + ["#F7F4EF", "#222222", "#6C8B74", "#E5E5E5"])[:4]

        dims_text = escape(" • ".join(brief.dimensions[:3]))
        title_text = escape(brief.title_concept)
        badge_text = escape(brief.product_type.replace("_", " ").upper())

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="900" viewBox="0 0 1200 900">
  <rect width="1200" height="900" fill="{bg}"/>
  <rect x="64" y="64" width="1072" height="772" rx="24" fill="#FFFFFF" stroke="{soft}" stroke-width="3"/>
  <rect x="112" y="116" width="260" height="44" rx="22" fill="{accent}"/>
  <text x="242" y="144" font-family="Segoe UI, Arial, sans-serif" font-size="18" font-weight="700"
        fill="#FFFFFF" text-anchor="middle">{badge_text}</text>
  <text x="112" y="250" font-family="Segoe UI, Arial, sans-serif" font-size="48" font-weight="700"
        fill="{ink}">{title_text}</text>
  <text x="112" y="308" font-family="Segoe UI, Arial, sans-serif" font-size="24"
        fill="{ink}" opacity="0.72">Instant Digital Download — Print at Home or Use Digitally</text>
  <rect x="112" y="370" width="976" height="320" rx="16" fill="{bg}" stroke="{soft}" stroke-width="2"/>
  <text x="600" y="540" font-family="Segoe UI, Arial, sans-serif" font-size="28" font-weight="600"
        fill="{ink}" opacity="0.65" text-anchor="middle">Preview Sheet Included in Bundle</text>
  <text x="112" y="764" font-family="Segoe UI, Arial, sans-serif" font-size="22" font-weight="600"
        fill="{accent}">Included Formats: {dims_text}</text>
</svg>
"""
        mockup_path = output_dir / f"{brief.slug}-cover-mockup.svg"
        mockup_path.write_text(svg, encoding="utf-8")
        return [
            DesignAsset(
                name=mockup_path.name,
                kind="mockup",
                path=mockup_path,
                mime_type="image/svg+xml",
            )
        ]
