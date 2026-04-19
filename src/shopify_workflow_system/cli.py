from __future__ import annotations

import json
from pathlib import Path

import typer

from shopify_workflow_system.adapters.mock import default_provider_bundle
from shopify_workflow_system.config import AppPaths
from shopify_workflow_system.core.csv_import import load_products_from_csv
from shopify_workflow_system.storage.db import WorkflowDB
from shopify_workflow_system.storage.lance import ReferenceVectorStore
from shopify_workflow_system.workflows.pipeline import PipelineRunner
from shopify_workflow_system.workflows.reference_index import index_reference_folder
from shopify_workflow_system.workflows.review_export import export_shopify_manifest

app = typer.Typer(help="Shopify workflow system")


def _paths() -> AppPaths:
    return AppPaths.from_root(Path.cwd())


def _db(paths: AppPaths) -> WorkflowDB:
    return WorkflowDB(paths.db_path)


def _runner(paths: AppPaths) -> PipelineRunner:
    providers = default_provider_bundle()
    vector_store = ReferenceVectorStore(paths.lancedb_dir)
    return PipelineRunner(paths=paths, db=_db(paths), providers=providers, vector_store=vector_store)


def _ensure_ready(paths: AppPaths) -> WorkflowDB:
    paths.ensure()
    database = _db(paths)
    database.init_schema()
    return database


@app.command("init")
def init_command() -> None:
    """Create local state, artifact, export, and library directories."""
    paths = _paths()
    database = _ensure_ready(paths)
    typer.echo(f"Initialized workflow at {paths.root}")
    typer.echo(f"SQLite: {database.path}")
    typer.echo(f"LanceDB: {paths.lancedb_dir}")


@app.command("import-products")
def import_products(csv_path: Path) -> None:
    """Import products from a CSV batch file."""
    paths = _paths()
    database = _ensure_ready(paths)
    products = load_products_from_csv(csv_path)
    for product in products:
        database.upsert_product(product)
    typer.echo(f"Imported {len(products)} products from {csv_path}")


@app.command("index-references")
def index_references(folder: Path) -> None:
    """Index reference images and metadata from a library folder."""
    paths = _paths()
    database = _ensure_ready(paths)
    indexed, discovered = index_reference_folder(
        folder.resolve(),
        database,
        ReferenceVectorStore(paths.lancedb_dir),
        default_provider_bundle().embeddings,
    )
    typer.echo(f"Discovered {len(discovered)} references")
    typer.echo(f"Indexed {indexed} references into LanceDB")


@app.command("run-batch")
def run_batch(limit: int = typer.Option(0, help="Optional max number of products to run"), image_count: int = typer.Option(3, min=1, max=6)) -> None:
    """Run all imported or failed products in sequence."""
    paths = _paths()
    _ensure_ready(paths)
    runner = _runner(paths)
    run_ids = runner.run_batch(image_count=image_count, limit=limit or None)
    typer.echo(f"Completed {len(run_ids)} runs")
    for run_id in run_ids:
        typer.echo(run_id)


@app.command("run-product")
def run_product(product_id: str, image_count: int = typer.Option(3, min=1, max=6)) -> None:
    """Run the full workflow for a single product."""
    paths = _paths()
    _ensure_ready(paths)
    run_id = _runner(paths).run_product(product_id, image_count=image_count)
    typer.echo(f"Completed run {run_id} for {product_id}")


@app.command("review")
def review_product(
    product_id: str,
    approve: bool = typer.Option(False, "--approve", help="Approve the latest review package"),
    reject: bool = typer.Option(False, "--reject", help="Reject the latest review package"),
    notes: str | None = typer.Option(None, help="Optional approval or rejection note"),
) -> None:
    """Inspect or approve the latest review package."""
    if approve and reject:
        raise typer.BadParameter("Choose either --approve or --reject, not both")
    paths = _paths()
    database = _ensure_ready(paths)
    run = database.latest_run_for_product(product_id)
    if not run:
        raise typer.BadParameter(f"No run found for product {product_id}")
    run_dir = paths.artifacts_dir / run["run_id"] / product_id
    review_path = run_dir / "review_package.json"
    if not review_path.exists():
        raise typer.BadParameter(f"No review package exists for {product_id}")
    payload = json.loads(review_path.read_text(encoding="utf-8"))
    if approve or reject:
        database.add_review(product_id, run["run_id"], "approved" if approve else "rejected", notes, payload)
        typer.echo(f"{'Approved' if approve else 'Rejected'} {product_id}")
        return
    typer.echo(json.dumps(payload, indent=2))


@app.command("export-shopify")
def export_shopify(product_id: str) -> None:
    """Export the latest approved product package as a Shopify manifest."""
    paths = _paths()
    database = _ensure_ready(paths)
    latest_review = database.latest_review(product_id)
    if not latest_review or latest_review["status"] != "approved":
        raise typer.BadParameter(f"Product {product_id} has not been approved yet")
    payload = json.loads(latest_review["payload_json"])
    output_path = paths.exports_dir / f"{product_id}.json"
    export_shopify_manifest(payload, output_path)
    database.record_artifact(payload["run_id"], product_id, "shopify_manifest", str(output_path), {"status": "exported"})
    typer.echo(f"Exported Shopify manifest to {output_path}")


@app.command("resume")
def resume_run(run_id: str, image_count: int = typer.Option(3, min=1, max=6)) -> None:
    """Resume a previously started run."""
    paths = _paths()
    _ensure_ready(paths)
    resumed = _runner(paths).resume_run(run_id, image_count=image_count)
    typer.echo(f"Resumed run {resumed}")


if __name__ == "__main__":
    app()
