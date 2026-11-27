"""Smoke tests for the Etsy Digital Automation pipeline."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from etsy_automation.config import Settings
from etsy_automation.pipeline import AutomationPipeline


class TestAutomationPipeline(unittest.TestCase):
    def test_end_to_end_dry_run_creates_bundle_and_queue_entry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            settings = Settings(
                app_env="test",
                output_dir=tmp_path / "output",
                db_path=tmp_path / "data" / "pipeline.db",
                gemini_api_key="",
                openai_api_key="",
                canva_client_id="",
                canva_client_secret="",
                canva_access_token="",
                etsy_api_key="",
                etsy_shop_id="",
                etsy_access_token="",
            )
            pipeline = AutomationPipeline(settings)
            result = pipeline.run(niche_keyword="ADHD minimalist daily planner", dry_run=True)

            self.assertEqual(result.status, "pending_review")
            self.assertLessEqual(len(result.listing.title), 140)
            self.assertEqual(len(result.listing.tags), 13)
            self.assertTrue(all(len(tag) <= 20 for tag in result.listing.tags))

            listing_json = result.bundle_dir / "listing.json"
            self.assertTrue(listing_json.exists())
            data = json.loads(listing_json.read_text(encoding="utf-8"))
            self.assertEqual(data["listing"]["state"], "draft")
            self.assertGreaterEqual(len(data["assets"]), 2)

            runs = pipeline.store.list_runs(status="pending_review")
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0]["run_id"], result.run_id)


if __name__ == "__main__":
    unittest.main()
