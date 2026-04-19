from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from shopify_workflow_system.models import ContentPackage, ProductBrief, ProductRecord, PromptPackage, ReferenceRecord, VisionScore


class EmbeddingProvider(Protocol):
    name: str

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        ...


class TextProvider(Protocol):
    name: str

    def create_content(self, product: ProductRecord, brief: ProductBrief, references: list[ReferenceRecord]) -> ContentPackage:
        ...

    def create_prompt_package(self, product: ProductRecord, brief: ProductBrief, references: list[ReferenceRecord], content: ContentPackage) -> PromptPackage:
        ...


class VisionProvider(Protocol):
    name: str

    def score_image(self, image_path: Path, product: ProductRecord, prompt_package: PromptPackage, references: list[ReferenceRecord]) -> VisionScore:
        ...


class ImageGenerationProvider(Protocol):
    name: str

    def generate_images(self, product: ProductRecord, prompt_package: PromptPackage, output_dir: Path, count: int = 3) -> list[Path]:
        ...


@dataclass(slots=True)
class ProviderBundle:
    embeddings: EmbeddingProvider
    text: TextProvider
    vision: VisionProvider
    image_generation: ImageGenerationProvider
