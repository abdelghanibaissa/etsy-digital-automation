"""Command-line interface for running and managing the Etsy automation pipeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from etsy_automation.config import Settings
from etsy_automation.pipeline import AutomationPipeline
from etsy_automation.research.niche_finder import NicheFinder
from etsy_automation.storage import PipelineStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="etsy-auto",
        description="Automated Etsy digital product research, design, and draft listing pipeline.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    research_cmd = sub.add_parser("research", help="Discover and rank top digital product niches.")
    research_cmd.add_argument("--product-type", default=None, help="Filter by product type.")
    research_cmd.add_argument("--limit", type=int, default=5, help="Maximum niches to display.")

    run_cmd = sub.add_parser("run", help="Run the full pipeline from niche to listing bundle.")
    run_cmd.add_argument("--niche", default=None, help="Custom niche keyword (omit to auto-select top niche).")
    run_cmd.add_argument("--product-type", default=None, help="Product type (printable_planner, wall_art, spreadsheet, canva_template).")
    run_cmd.add_argument(
        "--live",
        action="store_true",
        help="Submit a draft listing to Etsy Open API v3 instead of running in dry-run mode.",
    )

    queue_cmd = sub.add_parser("queue", help="List generated bundles waiting in the review queue.")
    queue_cmd.add_argument("--status", default=None, help="Filter by status (pending_review, approved, published).")

    approve_cmd = sub.add_parser("approve", help="Approve a generated run for publishing.")
    approve_cmd.add_argument("run_id", help="Run ID to approve.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    settings = Settings.load(Path.cwd())

    if args.command == "research":
        finder = NicheFinder()
        ideas = finder.discover(product_type=args.product_type, limit=args.limit)
        print(json.dumps([idea.to_dict() for idea in ideas], indent=2))
        return 0

    if args.command == "run":
        pipeline = AutomationPipeline(settings)
        result = pipeline.run(
            niche_keyword=args.niche,
            product_type=args.product_type,
            dry_run=not args.live,
        )
        print(f"Run ID:     {result.run_id}")
        print(f"Niche:      {result.niche.keyword} (score={result.niche.opportunity_score})")
        print(f"Title:      {result.listing.title}")
        print(f"Tags ({len(result.listing.tags)}): {', '.join(result.listing.tags)}")
        print(f"Bundle Dir: {result.bundle_dir}")
        print(f"Status:     {result.status}")
        return 0

    if args.command == "queue":
        store = PipelineStore(settings.db_path)
        runs = store.list_runs(status=args.status)
        print(json.dumps(runs, indent=2))
        return 0

    if args.command == "approve":
        store = PipelineStore(settings.db_path)
        updated = store.update_status(args.run_id, "approved")
        if not updated:
            print(f"Run ID not found: {args.run_id}")
            return 1
        print(f"Approved run {args.run_id}.")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
