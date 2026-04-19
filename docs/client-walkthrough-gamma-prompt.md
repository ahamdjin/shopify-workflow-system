# Shopify Workflow System Client Walkthrough

This file is for the client-facing Gamma presentation and Loom walkthrough.

## Goal

Explain clearly:

- what exists right now
- what is implemented in Python
- how the current workflow is connected
- what SQLite and LanceDB were intended to do
- what is reusable
- what must change because the real supplier/client workflow is different

Do not present the system as more complete than it is.

## Gamma Prompt

Use this as the main Gamma prompt:

```text
Create a clean, professional, technical-but-client-friendly presentation titled "Current Shopify Workflow System - What Is Built, How It Works, and What Changes Next".

Audience:
- Client stakeholders reviewing current progress
- Non-engineering but operationally minded
- They need clarity, not hype

Tone:
- direct
- honest
- practical
- clear about what is built versus what is planned
- visually clean, modern, restrained
- use simple diagrams, workflow arrows, system blocks, and code references

Design direction:
- white or very light background
- dark text
- subtle blue or slate accents
- premium but minimal
- avoid startup hype language
- avoid cartoon illustrations
- prefer system diagrams, callouts, and clean cards

Presentation structure:

Slide 1:
Title slide
Title: Current Shopify Workflow System
Subtitle: What is built today, how it works, and what changes next

Slide 2:
Executive summary
Show 3 sections:
- What exists now
- What works
- What needs to change

Slide 3:
Original system goal
Explain that the first version was built for:
- structured product ingestion
- reference-image indexing
- AI-assisted content and prompt generation
- mock image generation
- QA and review before export

Slide 4:
Current architecture overview
Show a left-to-right or top-to-bottom workflow diagram:
- CSV product input
- reference indexing
- product brief generation
- content generation
- image prompt generation
- image generation
- image QA
- human review
- Shopify-ready export

Slide 5:
What is implemented in Python right now
List the real project areas:
- CLI entrypoint
- workflow runner
- SQLite state tracking
- LanceDB reference retrieval
- review/export packaging
- deterministic mock provider layer

Slide 6:
CLI and workflow entrypoints
Show these commands as examples:
- workflow init
- workflow import-products
- workflow index-references
- workflow run-product
- workflow review
- workflow export-shopify
Include a short explanation that the CLI is the operational entrypoint.

Slide 7:
Core Python files
Show a code-map style slide with these files and what each one does:
- src/shopify_workflow_system/cli.py
- src/shopify_workflow_system/workflows/pipeline.py
- src/shopify_workflow_system/storage/db.py
- src/shopify_workflow_system/storage/lance.py
- src/shopify_workflow_system/workflows/reference_index.py
- src/shopify_workflow_system/workflows/review_export.py

Slide 8:
How SQLite fits in
Explain SQLite as the workflow ledger.
Show the tables conceptually:
- products
- runs
- reference_records
- artifacts
- reviews
- provider_calls
Explain what each table tracks in simple language.

Slide 9:
How LanceDB fits in
Explain LanceDB as the semantic retrieval layer for visual references.
Show the flow:
- reference images and metadata
- embeddings
- vector index
- nearest-match retrieval during product runs
State clearly that LanceDB is not the main source of truth database.

Slide 10:
What the system can do today
Be precise:
- scaffold and run a local workflow
- track runs and review status
- generate structured content artifacts
- create Shopify-ready manifest output
- support future provider swapping through adapters

Slide 11:
What is not built yet
Be explicit:
- no real Shopify publish integration yet
- no manufacturer scraping pipeline yet
- no YouTube discovery pipeline yet
- no real AI image pipeline in production use
- no populated live run data in the current project state

Slide 12:
Why the project now needs a pivot
Explain the discovered reality:
- supplier data is not clean
- product collection is the real bottleneck
- manufacturer images must be used first
- speed to publish matters more than AI imagery right now

Slide 13:
New target workflow
Show the new desired pipeline:
- minimal intake: brand + product name + manufacturer URL
- manufacturer page scrape
- manufacturer image download
- specs extraction
- AI copy generation
- possible YouTube match lookup
- human review gate
- Shopify export/publish later

Slide 14:
What remains reusable
Show reusable parts in green:
- CLI structure
- workflow runner shell
- review gate pattern
- artifact packaging
- SQLite run tracking
- provider abstraction

Slide 15:
What gets replaced first
Show replace/deprioritize parts in amber:
- image prompt builder
- AI image generation
- image QA for synthetic images
- reference-image-driven creative workflow

Slide 16:
YouTube pipeline status
Say clearly:
- YouTube search pipeline was not built yet
- reason: the video target definition was not yet known
- examples of missing requirements:
  - official manufacturer videos or third-party reviews
  - exact match by SKU or broader product-family match
  - best video or all candidate videos
  - embed policy for approval

Slide 17:
GSM workbook findings
Summarize the supplier file:
- large GSM dealer workbook
- useful for catalog enrichment
- contains SKU, descriptions, UPC, pricing, pack data
- does not contain manufacturer URLs, image URLs, or video links
- useful as enrichment, not as the only input source

Slide 18:
Recommended next step
Present the next practical step:
- define publish rules
- define new minimal input schema
- build GSM-first parser and scrape intake
- test on one GSM brand before expanding

Slide 19:
Optional repo review
Explain that the Python scripts can be reviewed directly in GitHub if desired.
Include a placeholder line like:
"If helpful, I can share the repository so you can inspect the implementation directly."

Slide 20:
Close
Title: Current State and Next Move
Bullets:
- The system foundation exists
- The intake assumptions changed
- The next phase is a workflow pivot, not a restart
- The fastest path is GSM-first ingestion and review-led publishing

Visual content requirements:
- include one architecture diagram
- include one “current vs next” comparison slide
- include one storage layer diagram for SQLite and LanceDB
- include one “reusable vs replace” slide
- use short bullets only
- avoid walls of text
- use clear section headers and concise labels
```

## What To Show In The Presentation

These are the best file references to mention visually:

- `src/shopify_workflow_system/cli.py`
- `src/shopify_workflow_system/workflows/pipeline.py`
- `src/shopify_workflow_system/storage/db.py`
- `src/shopify_workflow_system/storage/lance.py`
- `src/shopify_workflow_system/workflows/reference_index.py`
- `src/shopify_workflow_system/workflows/review_export.py`
- `README.md`

Do not waste slides on:

- `.venv`
- pytest internals
- package cache or tooling internals

## Suggested Talking Points

Use these lines in the presentation or Loom:

- "The current version is a Python-based local workflow scaffold."
- "It was built around structured product input and an AI-image-oriented path."
- "The architecture is modular enough that we can keep the workflow shell and replace the intake and media path."
- "SQLite was intended to track operational state: products, runs, artifacts, reviews, and provider calls."
- "LanceDB was intended to support visual reference retrieval, not act as the main product database."
- "The current pivot is about changing the front of the pipeline, not rebuilding everything from zero."
- "I did not build the YouTube discovery step yet because the matching criteria were still undefined."

## Client Message Draft

Use this as the message when sending the deck or Loom:

```text
I put together a walkthrough of the current Shopify workflow system so you can see exactly what exists today, how it is structured, and what parts are reusable as we pivot.

The current version is a Python-based local workflow scaffold that was originally built around structured product input, reference indexing, content generation, review, and Shopify-ready export. The main thing that now needs to change is the intake and image path, not the entire system.

In the walkthrough I show:
- the current workflow structure
- the core Python files and what each part does
- how SQLite and LanceDB fit into the design
- what is implemented versus what is still planned
- why the system now needs to pivot toward GSM-first ingestion, manufacturer images, and review-led publishing

I also call out that I have not built the YouTube discovery pipeline yet, because we had not defined exactly what kind of videos we want to match and embed.

If you want to inspect the code directly as well, I can share the GitHub repository so you can review the implementation in more detail.
```

## Recommendation

- Keep the presentation honest and operational.
- Do not try to sell the current system as production-ready.
- Position it as a reusable workflow foundation that now needs a front-end pivot.
- If showing storage, explain the role of SQLite and LanceDB conceptually unless you first seed real example data.
- If sharing the repository, do not include client-supplied spreadsheets or private supplier inputs.
