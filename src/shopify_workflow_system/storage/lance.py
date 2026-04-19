from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import lancedb

from shopify_workflow_system.models import ReferenceRecord


class ReferenceVectorStore:
    def __init__(self, db_dir: Path, table_name: str = "references") -> None:
        self.db_dir = db_dir
        self.table_name = table_name

    def rebuild(self, references: Iterable[ReferenceRecord], vectors: list[list[float]]) -> int:
        refs = list(references)
        self.db_dir.mkdir(parents=True, exist_ok=True)
        db = lancedb.connect(str(self.db_dir))
        rows = [
            {
                "reference_id": ref.reference_id,
                "path": ref.path,
                "title": ref.title,
                "category": ref.category or "",
                "style": ref.style or "",
                "tags": ", ".join(ref.tags),
                "metadata_json": json.dumps(ref.to_dict(), sort_keys=True),
                "vector": vector,
            }
            for ref, vector in zip(refs, vectors, strict=True)
        ]
        if not rows:
            db.create_table(self.table_name, [{"reference_id": "", "path": "", "title": "", "category": "", "style": "", "tags": "", "metadata_json": "{}", "vector": [0.0, 0.0]}], mode="overwrite")
            return 0
        db.create_table(self.table_name, rows, mode="overwrite")
        return len(rows)

    def search(self, vector: list[float], top_k: int = 5) -> list[dict]:
        db = lancedb.connect(str(self.db_dir))
        try:
            table = db.open_table(self.table_name)
        except Exception:
            return []
        results = table.search(vector).limit(top_k).to_list()
        return results
