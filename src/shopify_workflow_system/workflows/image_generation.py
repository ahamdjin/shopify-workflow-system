from __future__ import annotations

from pathlib import Path

from shopify_workflow_system.adapters.base import ImageGenerationProvider
from shopify_workflow_system.models import ProductRecord, PromptPackage


def generate_images(
    provider: ImageGenerationProvider,
    product: ProductRecord,
    prompt_package: PromptPackage,
    output_dir: Path,
    image_count: int,
) -> list[Path]:
    return provider.generate_images(product, prompt_package, output_dir, count=image_count)
