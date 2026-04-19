# Shopify Workflow System

Local-first Shopify product workflow for:

- CSV product ingestion
- reference-image indexing with LanceDB
- content and prompt generation
- mock image generation
- deterministic plus vision-style QA
- final approval before export

## Project Layout

- `src/shopify_workflow_system`: app code
- `library`: approved visual references plus metadata
- `artifacts`: run outputs, manifests, generated images
- `state/workflow.db`: SQLite state store
- `state/lancedb`: local vector index

## CLI

Run commands from the project root:

```bash
uv sync
uv run workflow init
uv run workflow import-products path/to/products.csv
uv run workflow index-references path/to/library
uv run workflow run-batch
uv run workflow review PRODUCT_ID
uv run workflow review PRODUCT_ID --approve --notes "Ready for export"
uv run workflow export-shopify PRODUCT_ID
```

## CSV Contract

Required columns:

- `product_id`
- `title`
- `category`
- `source_image_paths`

Optional columns:

- `vendor`
- `tags`
- `key_features`
- `materials`
- `target_style`
- `notes`
- `target_aspect_ratio`

`source_image_paths` should use `|` between local file paths. Relative paths are resolved from the CSV file location.

## Reference Metadata

Each reference image can have either:

- an image sidecar JSON: `image-name.json`
- or a folder-level `metadata.json`

Supported metadata fields:

- `title`
- `category`
- `style`
- `tags`
- `use_case`
- `notes`

## Notes

- v1 uses deterministic mock providers so the full workflow runs before real API keys are added.
- The provider layer is adapter-based, so real image, vision, and text services can replace the mocks later.
