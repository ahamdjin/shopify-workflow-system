from __future__ import annotations

import json
import os
from pathlib import Path

from typer.testing import CliRunner

from shopify_workflow_system.cli import app


def test_cli_golden_path(seeded_workspace: Path, runner: CliRunner, monkeypatch) -> None:
    monkeypatch.chdir(seeded_workspace)

    result = runner.invoke(app, ["init"])
    assert result.exit_code == 0, result.stdout
    assert (seeded_workspace / "state" / "workflow.db").exists()

    result = runner.invoke(app, ["import-products", "products.csv"])
    assert result.exit_code == 0, result.stdout
    assert "Imported 1 products" in result.stdout

    result = runner.invoke(app, ["index-references", "library"])
    assert result.exit_code == 0, result.stdout
    assert "Discovered 2 references" in result.stdout

    result = runner.invoke(app, ["run-product", "gate-001"])
    assert result.exit_code == 0, result.stdout

    result = runner.invoke(app, ["review", "gate-001"])
    assert result.exit_code == 0, result.stdout
    payload = json.loads(result.stdout)
    assert payload["product_id"] == "gate-001"
    assert payload["selected_images"]

    result = runner.invoke(app, ["review", "gate-001", "--approve", "--notes", "Ready"])
    assert result.exit_code == 0, result.stdout

    result = runner.invoke(app, ["export-shopify", "gate-001"])
    assert result.exit_code == 0, result.stdout
    manifest = json.loads((seeded_workspace / "exports" / "gate-001.json").read_text(encoding="utf-8"))
    assert manifest["product_id"] == "gate-001"
    assert manifest["selected_images"]


def test_run_batch_processes_imported_products(seeded_workspace: Path, runner: CliRunner, monkeypatch) -> None:
    monkeypatch.chdir(seeded_workspace)
    runner.invoke(app, ["init"])
    runner.invoke(app, ["import-products", "products.csv"])
    runner.invoke(app, ["index-references", "library"])
    result = runner.invoke(app, ["run-batch"])
    assert result.exit_code == 0, result.stdout
    assert "Completed 1 runs" in result.stdout
