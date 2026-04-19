from __future__ import annotations

import json
from pathlib import Path

from shopify_workflow_system.core.files import read_json, write_json
from shopify_workflow_system.models import ContentPackage, ImageQAResult, PromptPackage, ReviewPackage, VisionScore


def build_review_package(
    *,
    product_id: str,
    run_id: str,
    run_dir: Path,
) -> ReviewPackage:
    content = ContentPackage(**read_json(run_dir / "content.json"))
    prompt_package = PromptPackage(**read_json(run_dir / "prompt_package.json"))
    qa_results = [ImageQAResult(**_rehydrate_qa(item)) for item in read_json(run_dir / "qa_results.json")["results"]]
    selected_images = [result.image_path for result in qa_results if result.passed][:2]
    summary = f"{len(selected_images)} images selected from {len(qa_results)} candidates."
    return ReviewPackage(
        product_id=product_id,
        run_id=run_id,
        content=content,
        prompt_package=prompt_package,
        qa_results=qa_results,
        selected_images=selected_images,
        summary=summary,
    )


def export_review_package(review_package: ReviewPackage, output_path: Path) -> None:
    write_json(output_path, review_package.to_dict())


def export_shopify_manifest(review_payload: dict, output_path: Path) -> None:
    manifest = {
        "product_id": review_payload["product_id"],
        "run_id": review_payload["run_id"],
        "title": review_payload["content"]["shopify_title"],
        "description": review_payload["content"]["description"],
        "bullets": review_payload["content"]["bullets"],
        "alt_texts": review_payload["content"]["alt_texts"],
        "selected_images": review_payload["selected_images"],
        "qa_summary": review_payload["summary"],
        "prompt_history": review_payload["prompt_package"],
    }
    write_json(output_path, manifest)


def _rehydrate_qa(payload: dict) -> dict:
    payload = dict(payload)
    payload["vision_score"] = VisionScore(**payload["vision_score"])
    return payload
