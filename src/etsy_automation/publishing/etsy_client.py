"""Exports ready-to-upload local bundles and pushes draft listings via Etsy Open API v3."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from etsy_automation.config import Settings
from etsy_automation.models import DesignAsset, ListingDraft, NicheIdea, ProductBrief


class EtsyPublisher:
    API_BASE = "https://openapi.etsy.com/v3/application"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def export_local_bundle(
        self,
        bundle_dir: Path,
        niche: NicheIdea,
        brief: ProductBrief,
        assets: list[DesignAsset],
        listing: ListingDraft,
    ) -> Path:
        bundle_dir.mkdir(parents=True, exist_ok=True)
        metadata = {
            "niche": niche.to_dict(),
            "brief": brief.to_dict(),
            "listing": listing.to_dict(),
            "assets": [asset.to_dict() for asset in assets],
        }
        (bundle_dir / "listing.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        (bundle_dir / "description.txt").write_text(listing.description, encoding="utf-8")
        return bundle_dir

    def create_draft_listing(self, listing: ListingDraft, dry_run: bool = True) -> dict[str, Any]:
        """Create a draft listing on Etsy via Open API v3.

        In dry_run mode (default), returns the payload that would be submitted without
        making network calls.
        """
        payload = {
            "quantity": 999,
            "title": listing.title,
            "description": listing.description,
            "price": listing.price_usd,
            "who_made": "i_did",
            "when_made": "2020_2026",
            "taxonomy_id": 2078,  # Digital prints / templates placeholder — customize per product type
            "type": "download",
            "tags": listing.tags,
            "state": "draft",
        }
        if dry_run:
            return {"mode": "dry_run", "endpoint": f"{self.API_BASE}/shops/<shop_id>/listings", "payload": payload}

        if not (self.settings.etsy_api_key and self.settings.etsy_shop_id and self.settings.etsy_access_token):
            raise RuntimeError(
                "Missing Etsy credentials. Set ETSY_API_KEY, ETSY_SHOP_ID, and ETSY_ACCESS_TOKEN in .env."
            )

        import httpx

        url = f"{self.API_BASE}/shops/{self.settings.etsy_shop_id}/listings"
        headers = {
            "x-api-key": self.settings.etsy_api_key,
            "Authorization": f"Bearer {self.settings.etsy_access_token}",
        }
        response = httpx.post(url, headers=headers, json=payload, timeout=30.0)
        response.raise_for_status()
        data = response.json()
        listing.etsy_listing_id = str(data.get("listing_id", ""))
        return data
