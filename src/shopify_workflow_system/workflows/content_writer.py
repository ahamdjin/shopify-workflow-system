from __future__ import annotations

from shopify_workflow_system.adapters.base import TextProvider
from shopify_workflow_system.models import ContentPackage, ProductBrief, ProductRecord, ReferenceRecord


def build_content_package(
    provider: TextProvider,
    product: ProductRecord,
    brief: ProductBrief,
    references: list[ReferenceRecord],
) -> ContentPackage:
    return provider.create_content(product, brief, references)
