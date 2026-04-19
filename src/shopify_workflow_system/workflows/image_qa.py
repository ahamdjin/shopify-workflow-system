from __future__ import annotations

from pathlib import Path

from PIL import Image
import imagehash

from shopify_workflow_system.adapters.base import VisionProvider
from shopify_workflow_system.models import ImageQAResult, ProductRecord, PromptPackage, ReferenceRecord


def _parse_aspect_ratio(value: str | None) -> float | None:
    if not value:
        return None
    if ":" not in value:
        return None
    left, right = value.split(":", 1)
    try:
        return float(left) / float(right)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def run_image_qa(
    image_paths: list[Path],
    *,
    product: ProductRecord,
    prompt_package: PromptPackage,
    references: list[ReferenceRecord],
    vision_provider: VisionProvider,
) -> list[ImageQAResult]:
    results: list[ImageQAResult] = []
    target_ratio = _parse_aspect_ratio(product.target_aspect_ratio)
    existing_hashes: list[imagehash.ImageHash] = []

    for image_path in image_paths:
        with Image.open(image_path) as image:
            width, height = image.size
            file_ok = width > 0 and height > 0
            perceptual_hash = imagehash.phash(image)
        ratio = width / height
        ratio_delta = abs(ratio - target_ratio) if target_ratio else 0.0
        min_distance = min((perceptual_hash - item for item in existing_hashes), default=64)
        similarity_score = round(1 - min_distance / 64, 3)
        existing_hashes.append(perceptual_hash)
        rule_checks = {
            "file_integrity": file_ok,
            "dimensions": {"width": width, "height": height},
            "aspect_ratio_delta": round(ratio_delta, 3),
            "duplicate_risk": similarity_score > 0.96,
            "text_logo_detection": None,
        }
        vision_score = vision_provider.score_image(image_path, product, prompt_package, references)
        passed = (
            file_ok
            and (not target_ratio or ratio_delta < 0.12)
            and not rule_checks["duplicate_risk"]
            and vision_score.overall >= 0.6
        )
        final_score = round((vision_score.overall * 0.85) + ((1 - ratio_delta) * 0.15), 3)
        results.append(
            ImageQAResult(
                image_path=str(image_path),
                passed=passed,
                rule_checks=rule_checks,
                similarity_score=similarity_score,
                vision_score=vision_score,
                final_score=final_score,
            )
        )
    return sorted(results, key=lambda item: item.final_score, reverse=True)
