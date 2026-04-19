from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Iterator

from shopify_workflow_system.models import ProductRecord, ReferenceRecord


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


class WorkflowDB:
    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def init_schema(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS products (
                    product_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    last_run_id TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    product_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    current_step TEXT,
                    completed_steps_json TEXT NOT NULL,
                    heartbeat_at TEXT,
                    lease_expires_at TEXT,
                    error_message TEXT,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS reference_records (
                    reference_id TEXT PRIMARY KEY,
                    path TEXT NOT NULL UNIQUE,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS artifacts (
                    artifact_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    product_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    path TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS reviews (
                    review_id TEXT PRIMARY KEY,
                    product_id TEXT NOT NULL,
                    run_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    notes TEXT,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS provider_calls (
                    call_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    product_id TEXT NOT NULL,
                    provider_kind TEXT NOT NULL,
                    provider_name TEXT NOT NULL,
                    request_json TEXT NOT NULL,
                    response_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def upsert_product(self, product: ProductRecord, status: str = "imported") -> None:
        now = utc_now()
        payload = json.dumps(product.to_dict(), sort_keys=True)
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO products (product_id, payload_json, status, last_run_id, created_at, updated_at)
                VALUES (?, ?, ?, NULL, ?, ?)
                ON CONFLICT(product_id) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    status = excluded.status,
                    updated_at = excluded.updated_at
                """,
                (product.product_id, payload, status, now, now),
            )

    def get_product(self, product_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM products WHERE product_id = ?",
                (product_id,),
            ).fetchone()
        return dict(row) if row else None

    def list_products(self, statuses: list[str] | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM products"
        params: tuple[Any, ...] = ()
        if statuses:
            placeholders = ", ".join("?" for _ in statuses)
            query += f" WHERE status IN ({placeholders})"
            params = tuple(statuses)
        query += " ORDER BY product_id ASC"
        with self.connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def create_run(self, product_id: str) -> str:
        run_id = uuid.uuid4().hex[:12]
        now = utc_now()
        lease = (datetime.now(UTC) + timedelta(minutes=5)).isoformat()
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO runs (
                    run_id, product_id, status, current_step, completed_steps_json,
                    heartbeat_at, lease_expires_at, error_message, started_at, finished_at,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, NULL, ?, ?)
                """,
                (
                    run_id,
                    product_id,
                    "running",
                    None,
                    json.dumps([]),
                    now,
                    lease,
                    now,
                    now,
                    now,
                ),
            )
            connection.execute(
                "UPDATE products SET status = ?, last_run_id = ?, updated_at = ? WHERE product_id = ?",
                ("running", run_id, now, product_id),
            )
        return run_id

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        return dict(row) if row else None

    def latest_run_for_product(self, product_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM runs WHERE product_id = ? ORDER BY created_at DESC LIMIT 1",
                (product_id,),
            ).fetchone()
        return dict(row) if row else None

    def update_run(
        self,
        run_id: str,
        *,
        status: str | None = None,
        current_step: str | None = None,
        completed_steps: list[str] | None = None,
        error_message: str | None = None,
        finished: bool = False,
    ) -> None:
        run = self.get_run(run_id)
        if not run:
            raise ValueError(f"Unknown run id: {run_id}")
        now = utc_now()
        values = {
            "status": status or run["status"],
            "current_step": current_step if current_step is not None else run["current_step"],
            "completed_steps_json": json.dumps(completed_steps if completed_steps is not None else json.loads(run["completed_steps_json"])),
            "heartbeat_at": now,
            "lease_expires_at": (datetime.now(UTC) + timedelta(minutes=5)).isoformat(),
            "error_message": error_message,
            "finished_at": now if finished else run["finished_at"],
            "updated_at": now,
            "run_id": run_id,
        }
        with self.connect() as connection:
            connection.execute(
                """
                UPDATE runs
                SET status = :status,
                    current_step = :current_step,
                    completed_steps_json = :completed_steps_json,
                    heartbeat_at = :heartbeat_at,
                    lease_expires_at = :lease_expires_at,
                    error_message = :error_message,
                    finished_at = :finished_at,
                    updated_at = :updated_at
                WHERE run_id = :run_id
                """,
                values,
            )

    def record_artifact(self, run_id: str, product_id: str, kind: str, path: str, metadata: dict[str, Any]) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO artifacts (artifact_id, run_id, product_id, kind, path, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uuid.uuid4().hex[:12],
                    run_id,
                    product_id,
                    kind,
                    path,
                    json.dumps(metadata, sort_keys=True),
                    utc_now(),
                ),
            )

    def list_artifacts(self, run_id: str, kind: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM artifacts WHERE run_id = ?"
        params: tuple[Any, ...] = (run_id,)
        if kind:
            query += " AND kind = ?"
            params += (kind,)
        query += " ORDER BY created_at ASC"
        with self.connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def upsert_reference(self, reference: ReferenceRecord) -> None:
        now = utc_now()
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO reference_records (reference_id, path, payload_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(reference_id) DO UPDATE SET
                    path = excluded.path,
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (
                    reference.reference_id,
                    reference.path,
                    json.dumps(reference.to_dict(), sort_keys=True),
                    now,
                    now,
                ),
            )

    def list_references(self) -> list[ReferenceRecord]:
        with self.connect() as connection:
            rows = connection.execute("SELECT payload_json FROM reference_records ORDER BY created_at ASC").fetchall()
        return [ReferenceRecord(**json.loads(row["payload_json"])) for row in rows]

    def record_provider_call(
        self,
        *,
        run_id: str,
        product_id: str,
        provider_kind: str,
        provider_name: str,
        request_payload: dict[str, Any],
        response_payload: dict[str, Any],
        status: str,
    ) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO provider_calls (
                    call_id, run_id, product_id, provider_kind, provider_name,
                    request_json, response_json, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uuid.uuid4().hex[:12],
                    run_id,
                    product_id,
                    provider_kind,
                    provider_name,
                    json.dumps(request_payload, sort_keys=True),
                    json.dumps(response_payload, sort_keys=True),
                    status,
                    utc_now(),
                ),
            )

    def add_review(self, product_id: str, run_id: str, status: str, notes: str | None, payload: dict[str, Any]) -> None:
        now = utc_now()
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO reviews (review_id, product_id, run_id, status, notes, payload_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (uuid.uuid4().hex[:12], product_id, run_id, status, notes, json.dumps(payload, sort_keys=True), now, now),
            )
            connection.execute(
                "UPDATE products SET status = ?, updated_at = ? WHERE product_id = ?",
                ("approved" if status == "approved" else "awaiting_review", now, product_id),
            )

    def latest_review(self, product_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM reviews WHERE product_id = ? ORDER BY created_at DESC LIMIT 1",
                (product_id,),
            ).fetchone()
        return dict(row) if row else None
