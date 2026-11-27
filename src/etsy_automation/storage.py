"""SQLite persistence for pipeline runs and human-approval queue."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from etsy_automation.models import PipelineResult


class PipelineStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pipeline_runs (
                    run_id TEXT PRIMARY KEY,
                    keyword TEXT NOT NULL,
                    product_type TEXT NOT NULL,
                    opportunity_score REAL NOT NULL,
                    status TEXT NOT NULL,
                    bundle_dir TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def save_run(self, result: PipelineResult) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO pipeline_runs (
                    run_id, keyword, product_type, opportunity_score,
                    status, bundle_dir, payload_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.run_id,
                    result.niche.keyword,
                    result.niche.product_type,
                    result.niche.opportunity_score,
                    result.status,
                    str(result.bundle_dir),
                    json.dumps(result.to_dict(), indent=2),
                    result.created_at,
                ),
            )

    def list_runs(self, status: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT run_id, keyword, product_type, opportunity_score, status, bundle_dir, created_at FROM pipeline_runs"
        params: tuple[Any, ...] = ()
        if status:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY created_at DESC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def update_status(self, run_id: str, new_status: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE pipeline_runs SET status = ? WHERE run_id = ?",
                (new_status, run_id),
            )
            return cur.rowcount > 0
