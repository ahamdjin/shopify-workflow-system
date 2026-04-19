from __future__ import annotations

from shopify_workflow_system.adapters.base import TextProvider
from shopify_workflow_system.models import ContentPackage, ProductBrief, ProductRecord, PromptPackage, ReferenceRecord


def build_prompt_package(
    provider: TextProvider,
    product: ProductRecord,
    brief: ProductBrief,
    references: list[ReferenceRecord],
    content: ContentPackage,
) -> PromptPackage:
    return provider.create_prompt_package(product, brief, references, content)
