from __future__ import annotations

from pathlib import Path

from shopify_workflow_system.adapters.base import EmbeddingProvider
from shopify_workflow_system.core.reference_metadata import discover_reference_records
from shopify_workflow_system.models import ReferenceRecord
from shopify_workflow_system.storage.db import WorkflowDB
from shopify_workflow_system.storage.lance import ReferenceVectorStore


def index_reference_folder(
    folder: Path,
    db: WorkflowDB,
    vector_store: ReferenceVectorStore,
    embeddings: EmbeddingProvider,
) -> tuple[int, list[ReferenceRecord]]:
    references = discover_reference_records(folder)
    for reference in references:
        db.upsert_reference(reference)
    all_references = db.list_references()
    vectors = embeddings.embed_texts([reference.embedding_text for reference in all_references]) if all_references else []
    indexed = vector_store.rebuild(all_references, vectors)
    return indexed, references
