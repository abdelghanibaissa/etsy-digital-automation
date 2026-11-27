"""End-to-end orchestration for the Etsy Digital Automation pipeline."""

from __future__ import annotations

import uuid
from pathlib import Path

from etsy_automation.config import Settings
from etsy_automation.design.brief_builder import BriefBuilder
from etsy_automation.design.generator import DesignGenerator
from etsy_automation.design.mockups import MockupRenderer
from etsy_automation.models import NicheIdea, PipelineResult
from etsy_automation.publishing.etsy_client import EtsyPublisher
from etsy_automation.publishing.seo import SEOGenerator
from etsy_automation.research.niche_finder import NicheFinder
from etsy_automation.storage import PipelineStore


class AutomationPipeline:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.niche_finder = NicheFinder()
        self.brief_builder = BriefBuilder()
        self.design_generator = DesignGenerator()
        self.mockup_renderer = MockupRenderer()
        self.seo_generator = SEOGenerator()
        self.publisher = EtsyPublisher(settings)
        self.store = PipelineStore(settings.db_path)

    def run(
        self,
        niche_keyword: str | None = None,
        product_type: str | None = None,
        dry_run: bool = True,
    ) -> PipelineResult:
        niche = self._resolve_niche(niche_keyword=niche_keyword, product_type=product_type)
        brief = self.brief_builder.build(niche)

        run_id = uuid.uuid4().hex[:10]
        bundle_dir = Path(self.settings.output_dir) / f"{brief.slug}-{run_id}"

        product_assets = self.design_generator.generate(brief, bundle_dir / "files")
        mockup_assets = self.mockup_renderer.render(brief, bundle_dir / "mockups")
        all_assets = [*product_assets, *mockup_assets]

        listing = self.seo_generator.generate(brief, default_state=self.settings.etsy_default_listing_state)
        self.publisher.export_local_bundle(
            bundle_dir=bundle_dir,
            niche=niche,
            brief=brief,
            assets=all_assets,
            listing=listing,
        )
        self.publisher.create_draft_listing(listing, dry_run=dry_run)

        result = PipelineResult(
            run_id=run_id,
            niche=niche,
            brief=brief,
            assets=all_assets,
            listing=listing,
            bundle_dir=bundle_dir,
            status="pending_review",
        )
        self.store.save_run(result)
        return result

    def _resolve_niche(self, niche_keyword: str | None, product_type: str | None) -> NicheIdea:
        if niche_keyword:
            return self.niche_finder.from_custom_keyword(
                keyword=niche_keyword,
                product_type=product_type or "printable_planner",
            )
        ranked = self.niche_finder.discover(product_type=product_type, limit=1)
        if not ranked:
            raise ValueError(f"No candidate niches found for product_type={product_type!r}")
        return ranked[0]
