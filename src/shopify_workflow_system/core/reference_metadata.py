from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image
import imagehash

from shopify_workflow_system.models import ReferenceRecord

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def _load_metadata(image_path: Path) -> dict[str, object]:
    sidecar = image_path.with_suffix(".json")
    folder_metadata = image_path.parent / "metadata.json"
    if sidecar.exists():
        return json.loads(sidecar.read_text(encoding="utf-8"))
    if folder_metadata.exists():
        return json.loads(folder_metadata.read_text(encoding="utf-8"))
    return {}


def discover_reference_records(folder: Path) -> list[ReferenceRecord]:
    records: list[ReferenceRecord] = []
    for image_path in sorted(path for path in folder.rglob("*") if path.suffix.lower() in IMAGE_EXTENSIONS):
        metadata = _load_metadata(image_path)
        with Image.open(image_path) as image:
            width, height = image.size
            fingerprint = str(imagehash.phash(image))

        title = str(metadata.get("title") or image_path.stem.replace("-", " ").replace("_", " ").title())
        category = str(metadata.get("category")) if metadata.get("category") else None
        style = str(metadata.get("style")) if metadata.get("style") else None
        tags = metadata.get("tags") or []
        use_case = str(metadata.get("use_case")) if metadata.get("use_case") else None
        notes = str(metadata.get("notes")) if metadata.get("notes") else None
        embedding_text = " | ".join(
            item
            for item in [
                title,
                category or "",
                style or "",
                " ".join(tags if isinstance(tags, list) else [str(tags)]),
                use_case or "",
                notes or "",
            ]
            if item
        )
        reference_id = hashlib.sha1(str(image_path.resolve()).encode("utf-8")).hexdigest()[:16]
        records.append(
            ReferenceRecord(
                reference_id=reference_id,
                path=str(image_path.resolve()),
                title=title,
                category=category,
                style=style,
                tags=[str(tag) for tag in tags] if isinstance(tags, list) else [str(tags)],
                use_case=use_case,
                notes=notes,
                fingerprint=fingerprint,
                width=width,
                height=height,
                embedding_text=embedding_text,
            )
        )
    return records
