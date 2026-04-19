from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from typer.testing import CliRunner

from shopify_workflow_system.cli import app


def test_resume_run_uses_existing_run(seeded_workspace: Path, runner: CliRunner, monkeypatch) -> None:
    monkeypatch.chdir(seeded_workspace)
    runner.invoke(app, ["init"])
    runner.invoke(app, ["import-products", "products.csv"])
    runner.invoke(app, ["index-references", "library"])
    result = runner.invoke(app, ["run-product", "gate-001"])
    assert result.exit_code == 0, result.stdout

    connection = sqlite3.connect(seeded_workspace / "state" / "workflow.db")
    run_id = connection.execute("SELECT run_id FROM runs LIMIT 1").fetchone()[0]
    connection.execute(
        "UPDATE runs SET status = ?, current_step = ?, completed_steps_json = ?, finished_at = NULL WHERE run_id = ?",
        ("running", "image_generation", json.dumps(["product_brief", "content_writer", "image_prompt_builder"]), run_id),
    )
    connection.commit()
    connection.close()

    result = runner.invoke(app, ["resume", run_id])
    assert result.exit_code == 0, result.stdout

    review_package = seeded_workspace / "artifacts" / run_id / "gate-001" / "review_package.json"
    assert review_package.exists()


def test_export_requires_approval(seeded_workspace: Path, runner: CliRunner, monkeypatch) -> None:
    monkeypatch.chdir(seeded_workspace)
    runner.invoke(app, ["init"])
    runner.invoke(app, ["import-products", "products.csv"])
    runner.invoke(app, ["index-references", "library"])
    runner.invoke(app, ["run-product", "gate-001"])

    result = runner.invoke(app, ["export-shopify", "gate-001"])
    assert result.exit_code != 0
