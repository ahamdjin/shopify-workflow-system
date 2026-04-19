from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            return value
    return value


@dataclass(slots=True)
class ProductRecord:
    product_id: str
    title: str
    category: str
    source_image_paths: list[str]
    vendor: str | None = None
    tags: list[str] = field(default_factory=list)
    key_features: list[str] = field(default_factory=list)
    materials: list[str] = field(default_factory=list)
    target_style: str | None = None
    notes: str | None = None
    target_aspect_ratio: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass(slots=True)
class ReferenceRecord:
    reference_id: str
    path: str
    title: str
    category: str | None
    style: str | None
    tags: list[str] = field(default_factory=list)
    use_case: str | None = None
    notes: str | None = None
    fingerprint: str | None = None
    width: int | None = None
    height: int | None = None
    embedding_text: str = ""

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass(slots=True)
class ProductBrief:
    summary: str
    product_keywords: list[str]
    reference_summary: str
    reference_ids: list[str]

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass(slots=True)
class ContentPackage:
    shopify_title: str
    description: str
    bullets: list[str]
    alt_texts: list[str]
    seo_title: str
    seo_description: str

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass(slots=True)
class PromptPackage:
    prompt: str
    negative_prompt: str
    style_notes: list[str]
    reference_ids: list[str]

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass(slots=True)
class VisionScore:
    overall: float
    relevance: float
    cleanliness: float
    quality: float
    commercial_readiness: float
    style_fit: float
    summary: str
    flags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass(slots=True)
class ImageQAResult:
    image_path: str
    passed: bool
    rule_checks: dict[str, Any]
    similarity_score: float
    vision_score: VisionScore
    final_score: float

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["vision_score"] = self.vision_score.to_dict()
        return _jsonable(payload)


@dataclass(slots=True)
class ReviewPackage:
    product_id: str
    run_id: str
    content: ContentPackage
    prompt_package: PromptPackage
    qa_results: list[ImageQAResult]
    selected_images: list[str]
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "product_id": self.product_id,
            "run_id": self.run_id,
            "content": self.content.to_dict(),
            "prompt_package": self.prompt_package.to_dict(),
            "qa_results": [item.to_dict() for item in self.qa_results],
            "selected_images": self.selected_images,
            "summary": self.summary,
        }


def artifact_payload(path: Path | str, kind: str, metadata: dict[str, Any]) -> dict[str, Any]:
    return {"path": str(path), "kind": kind, "metadata": metadata}
