from __future__ import annotations

import csv
from pathlib import Path

import pytest

from shopify_workflow_system.core.csv_import import load_products_from_csv
from shopify_workflow_system.core.reference_metadata import discover_reference_records


def test_load_products_from_csv_validates_required_columns(tmp_path: Path) -> None:
    csv_path = tmp_path / "bad.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["product_id", "title"])
        writer.writeheader()
        writer.writerow({"product_id": "a", "title": "Broken"})

    with pytest.raises(ValueError, match="required columns"):
        load_products_from_csv(csv_path)


def test_discover_reference_records_uses_folder_metadata(seeded_workspace: Path) -> None:
    records = discover_reference_records(seeded_workspace / "library")
    assert len(records) == 2
    assert records[0].style == "Luxury modern"
    assert "premium" in records[0].tags
