from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from shopify_workflow_system.adapters.base import ProviderBundle
from shopify_workflow_system.config import AppPaths
from shopify_workflow_system.core.files import read_json, run_product_dir, write_json
from shopify_workflow_system.models import ProductRecord, ReferenceRecord
from shopify_workflow_system.storage.db import WorkflowDB
from shopify_workflow_system.storage.lance import ReferenceVectorStore
from shopify_workflow_system.workflows.content_writer import build_content_package
from shopify_workflow_system.workflows.image_generation import generate_images
from shopify_workflow_system.workflows.image_prompt_builder import build_prompt_package
from shopify_workflow_system.workflows.image_qa import run_image_qa
from shopify_workflow_system.workflows.product_brief import build_product_brief
from shopify_workflow_system.workflows.review_export import build_review_package, export_review_package

PIPELINE_STEPS = [
    "product_brief",
    "content_writer",
    "image_prompt_builder",
    "image_generation",
    "image_qa",
    "review_export",
]


class PipelineRunner:
    def __init__(
        self,
        *,
        paths: AppPaths,
        db: WorkflowDB,
        providers: ProviderBundle,
        vector_store: ReferenceVectorStore,
    ) -> None:
        self.paths = paths
        self.db = db
        self.providers = providers
        self.vector_store = vector_store

    def run_product(self, product_id: str, *, image_count: int = 3, run_id: str | None = None) -> str:
        product_row = self.db.get_product(product_id)
        if not product_row:
            raise ValueError(f"Unknown product_id: {product_id}")

        run_id = run_id or self.db.create_run(product_id)
        run = self.db.get_run(run_id)
        assert run is not None
        completed_steps = json.loads(run["completed_steps_json"])
        product = ProductRecord(**json.loads(product_row["payload_json"]))
        run_dir = run_product_dir(self.paths.artifacts_dir, run_id, product_id)

        try:
            references = self._retrieve_references(product)
            if "product_brief" not in completed_steps:
                self._set_step(run_id, "product_brief", completed_steps)
                brief = build_product_brief(product, references)
                self._record_json_artifact(run_id, product_id, run_dir / "product_brief.json", "product_brief", brief.to_dict())
                completed_steps.append("product_brief")
                self.db.update_run(run_id, current_step="product_brief", completed_steps=completed_steps)
            brief_payload = read_json(run_dir / "product_brief.json")

            if "content_writer" not in completed_steps:
                self._set_step(run_id, "content_writer", completed_steps)
                content = build_content_package(self.providers.text, product, build_product_brief(product, references), references)
                self.db.record_provider_call(
                    run_id=run_id,
                    product_id=product_id,
                    provider_kind="text",
                    provider_name=self.providers.text.name,
                    request_payload={"product_id": product_id, "step": "content_writer"},
                    response_payload=content.to_dict(),
                    status="success",
                )
                self._record_json_artifact(run_id, product_id, run_dir / "content.json", "content", content.to_dict())
                completed_steps.append("content_writer")
                self.db.update_run(run_id, current_step="content_writer", completed_steps=completed_steps)
            content_payload = read_json(run_dir / "content.json")

            if "image_prompt_builder" not in completed_steps:
                self._set_step(run_id, "image_prompt_builder", completed_steps)
                prompt_package = build_prompt_package(
                    self.providers.text,
                    product,
                    build_product_brief(product, references),
                    references,
                    build_content_package(self.providers.text, product, build_product_brief(product, references), references),
                )
                self.db.record_provider_call(
                    run_id=run_id,
                    product_id=product_id,
                    provider_kind="text",
                    provider_name=self.providers.text.name,
                    request_payload={"product_id": product_id, "step": "image_prompt_builder"},
                    response_payload=prompt_package.to_dict(),
                    status="success",
                )
                self._record_json_artifact(run_id, product_id, run_dir / "prompt_package.json", "prompt_package", prompt_package.to_dict())
                completed_steps.append("image_prompt_builder")
                self.db.update_run(run_id, current_step="image_prompt_builder", completed_steps=completed_steps)
            prompt_payload = read_json(run_dir / "prompt_package.json")

            if "image_generation" not in completed_steps:
                self._set_step(run_id, "image_generation", completed_steps)
                image_dir = run_dir / "generated_images"
                generated_paths = generate_images(
                    self.providers.image_generation,
                    product,
                    build_prompt_package(
                        self.providers.text,
                        product,
                        build_product_brief(product, references),
                        references,
                        build_content_package(self.providers.text, product, build_product_brief(product, references), references),
                    ),
                    image_dir,
                    image_count,
                )
                self.db.record_provider_call(
                    run_id=run_id,
                    product_id=product_id,
                    provider_kind="image_generation",
                    provider_name=self.providers.image_generation.name,
                    request_payload={"product_id": product_id, "count": image_count},
                    response_payload={"images": [str(path) for path in generated_paths]},
                    status="success",
                )
                self._record_json_artifact(
                    run_id,
                    product_id,
                    run_dir / "generated_images.json",
                    "generated_images",
                    {"images": [str(path) for path in generated_paths]},
                )
                completed_steps.append("image_generation")
                self.db.update_run(run_id, current_step="image_generation", completed_steps=completed_steps)

            if "image_qa" not in completed_steps:
                self._set_step(run_id, "image_qa", completed_steps)
                generated_paths = [Path(item) for item in read_json(run_dir / "generated_images.json")["images"]]
                qa_results = run_image_qa(
                    generated_paths,
                    product=product,
                    prompt_package=build_prompt_package(
                        self.providers.text,
                        product,
                        build_product_brief(product, references),
                        references,
                        build_content_package(self.providers.text, product, build_product_brief(product, references), references),
                    ),
                    references=references,
                    vision_provider=self.providers.vision,
                )
                self.db.record_provider_call(
                    run_id=run_id,
                    product_id=product_id,
                    provider_kind="vision",
                    provider_name=self.providers.vision.name,
                    request_payload={"product_id": product_id, "step": "image_qa"},
                    response_payload={"results": [item.to_dict() for item in qa_results]},
                    status="success",
                )
                self._record_json_artifact(
                    run_id,
                    product_id,
                    run_dir / "qa_results.json",
                    "qa_results",
                    {"results": [item.to_dict() for item in qa_results]},
                )
                completed_steps.append("image_qa")
                self.db.update_run(run_id, current_step="image_qa", completed_steps=completed_steps)

            if "review_export" not in completed_steps:
                self._set_step(run_id, "review_export", completed_steps)
                review_package = build_review_package(product_id=product_id, run_id=run_id, run_dir=run_dir)
                export_review_package(review_package, run_dir / "review_package.json")
                self.db.record_artifact(
                    run_id,
                    product_id,
                    "review_package",
                    str(run_dir / "review_package.json"),
                    {"selected_images": review_package.selected_images},
                )
                completed_steps.append("review_export")
                self.db.update_run(run_id, current_step="review_export", completed_steps=completed_steps)

            self.db.update_run(run_id, status="awaiting_review", current_step="review_export", completed_steps=completed_steps, finished=True)
            with self.db.connect() as connection:
                connection.execute(
                    "UPDATE products SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE product_id = ?",
                    ("awaiting_review", product_id),
                )
            return run_id
        except Exception as exc:
            self.db.update_run(run_id, status="failed", error_message=str(exc), current_step=run["current_step"], completed_steps=completed_steps, finished=True)
            with self.db.connect() as connection:
                connection.execute(
                    "UPDATE products SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE product_id = ?",
                    ("failed", product_id),
                )
            raise

    def resume_run(self, run_id: str, *, image_count: int = 3) -> str:
        run = self.db.get_run(run_id)
        if not run:
            raise ValueError(f"Unknown run id: {run_id}")
        return self.run_product(run["product_id"], image_count=image_count, run_id=run_id)

    def run_batch(self, *, image_count: int = 3, limit: int | None = None) -> list[str]:
        rows = self.db.list_products(statuses=["imported", "failed"])
        run_ids: list[str] = []
        for row in rows[: limit or len(rows)]:
            run_ids.append(self.run_product(row["product_id"], image_count=image_count))
        return run_ids

    def _retrieve_references(self, product: ProductRecord) -> list[ReferenceRecord]:
        all_references = self.db.list_references()
        if not all_references:
            return []
        query_text = " | ".join([product.title, product.category, *(product.tags[:3]), *(product.key_features[:2])])
        query_vector = self.providers.embeddings.embed_texts([query_text])[0]
        matches = self.vector_store.search(query_vector, top_k=4)
        matched_ids = [item["reference_id"] for item in matches if item.get("reference_id")]
        by_id = {reference.reference_id: reference for reference in all_references}
        return [by_id[reference_id] for reference_id in matched_ids if reference_id in by_id]

    def _set_step(self, run_id: str, step: str, completed_steps: list[str]) -> None:
        self.db.update_run(run_id, status="running", current_step=step, completed_steps=completed_steps)

    def _record_json_artifact(self, run_id: str, product_id: str, path: Path, kind: str, payload: dict[str, Any]) -> None:
        write_json(path, payload)
        self.db.record_artifact(run_id, product_id, kind, str(path), {"kind": kind})
