"""Generates print-ready digital product assets from a ProductBrief."""

from __future__ import annotations

from html import escape
from pathlib import Path

from etsy_automation.models import DesignAsset, ProductBrief


class DesignGenerator:
    """Builds clean starter digital deliverables (HTML print layout + optional PDF).

    Extend this class to plug in Canva Connect API autofill/export or custom
    ReportLab / WeasyPrint / Pillow generators for each product type.
    """

    def generate(self, brief: ProductBrief, output_dir: Path) -> list[DesignAsset]:
        output_dir.mkdir(parents=True, exist_ok=True)
        assets: list[DesignAsset] = []

        html_path = output_dir / f"{brief.slug}-printable.html"
        html_path.write_text(self._render_printable_html(brief), encoding="utf-8")
        assets.append(
            DesignAsset(
                name=html_path.name,
                kind="product_file",
                path=html_path,
                mime_type="text/html",
            )
        )

        pdf_asset = self._try_generate_pdf(brief, output_dir)
        if pdf_asset is not None:
            assets.append(pdf_asset)

        return assets

    def _render_printable_html(self, brief: ProductBrief) -> str:
        bg, ink, accent, soft = (brief.color_palette + ["#F7F4EF", "#222222", "#6C8B74", "#E5E5E5"])[:4]
        sections_html = "\n".join(
            f"""
            <section class="card">
                <h2>{escape(section)}</h2>
                <div class="lines">
                    <div class="line"></div>
                    <div class="line"></div>
                    <div class="line"></div>
                </div>
            </section>
            """
            for section in brief.sections
        )
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{escape(brief.title_concept)}</title>
  <style>
    @page {{ size: letter; margin: 0.6in; }}
    body {{
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      background: {bg};
      color: {ink};
      margin: 0;
      padding: 36px;
    }}
    header {{
      border-bottom: 2px solid {accent};
      padding-bottom: 14px;
      margin-bottom: 24px;
      display: flex;
      justify-content: space-between;
      align-items: baseline;
    }}
    h1 {{ font-size: 24px; margin: 0; letter-spacing: 0.03em; }}
    .meta {{ font-size: 12px; opacity: 0.75; }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 18px;
    }}
    .card {{
      background: #FFFFFF;
      border: 1px solid {soft};
      border-radius: 10px;
      padding: 16px;
      min-height: 180px;
    }}
    .card h2 {{
      font-size: 14px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: {accent};
      margin: 0 0 14px 0;
    }}
    .line {{
      border-bottom: 1px solid {soft};
      height: 30px;
    }}
  </style>
</head>
<body>
  <header>
    <h1>{escape(brief.title_concept)}</h1>
    <div class="meta">Date: _____________________</div>
  </header>
  <main class="grid">
    {sections_html}
  </main>
</body>
</html>
"""

    def _try_generate_pdf(self, brief: ProductBrief, output_dir: Path) -> DesignAsset | None:
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfgen import canvas
        except ImportError:
            return None

        pdf_path = output_dir / f"{brief.slug}-us-letter.pdf"
        c = canvas.Canvas(str(pdf_path), pagesize=letter)
        width, height = letter

        c.setFont("Helvetica-Bold", 18)
        c.drawString(54, height - 64, brief.title_concept)
        c.setFont("Helvetica", 10)
        c.drawString(54, height - 82, f"Designed for: {brief.target_audience}")

        y = height - 130
        for section in brief.sections:
            c.setFont("Helvetica-Bold", 12)
            c.drawString(54, y, section.upper())
            y -= 18
            for _ in range(4):
                c.line(54, y, width - 54, y)
                y -= 22
            y -= 16

        c.showPage()
        c.save()
        return DesignAsset(
            name=pdf_path.name,
            kind="product_file",
            path=pdf_path,
            mime_type="application/pdf",
        )
