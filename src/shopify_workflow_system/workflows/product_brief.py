from __future__ import annotations

from shopify_workflow_system.models import ProductBrief, ProductRecord, ReferenceRecord


def build_product_brief(product: ProductRecord, references: list[ReferenceRecord]) -> ProductBrief:
    keywords = [product.category, *(product.tags[:3]), *(product.key_features[:3])]
    reference_summary = "; ".join(
        f"{reference.title} with {reference.style or 'clean styling'}"
        for reference in references[:3]
    ) or "No indexed references yet"
    summary = (
        f"{product.title} is a {product.category.lower()} product package. "
        f"Focus on {', '.join(item for item in keywords if item) or 'commercial clarity'} "
        f"with a clean premium Shopify presentation."
    )
    return ProductBrief(
        summary=summary,
        product_keywords=[item for item in keywords if item],
        reference_summary=reference_summary,
        reference_ids=[reference.reference_id for reference in references],
    )
