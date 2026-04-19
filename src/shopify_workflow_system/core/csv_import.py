from __future__ import annotations

import csv
from pathlib import Path

from shopify_workflow_system.models import ProductRecord

REQUIRED_COLUMNS = {"product_id", "title", "category", "source_image_paths"}
OPTIONAL_LIST_COLUMNS = {"tags", "key_features", "materials"}


def _split_list(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split("|") if item.strip()]


def load_products_from_csv(csv_path: Path) -> list[ProductRecord]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - columns
        if missing:
            raise ValueError(f"CSV is missing required columns: {', '.join(sorted(missing))}")

        products: list[ProductRecord] = []
        for row in reader:
            raw_paths = _split_list(row.get("source_image_paths"))
            if not raw_paths:
                raise ValueError(f"Product {row.get('product_id') or '<unknown>'} has no source images")

            resolved_paths = [str((csv_path.parent / item).resolve()) if not Path(item).is_absolute() else str(Path(item).resolve()) for item in raw_paths]
            product = ProductRecord(
                product_id=(row["product_id"] or "").strip(),
                title=(row["title"] or "").strip(),
                category=(row["category"] or "").strip(),
                source_image_paths=resolved_paths,
                vendor=(row.get("vendor") or "").strip() or None,
                tags=_split_list(row.get("tags")),
                key_features=_split_list(row.get("key_features")),
                materials=_split_list(row.get("materials")),
                target_style=(row.get("target_style") or "").strip() or None,
                notes=(row.get("notes") or "").strip() or None,
                target_aspect_ratio=(row.get("target_aspect_ratio") or "").strip() or None,
            )
            if not product.product_id or not product.title or not product.category:
                raise ValueError("Each product row must include product_id, title, and category")
            products.append(product)
        return products
