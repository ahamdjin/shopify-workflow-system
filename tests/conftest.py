from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest
from PIL import Image, ImageDraw
from typer.testing import CliRunner

from shopify_workflow_system.cli import app


@pytest.fixture()
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture()
def workspace(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture()
def seeded_workspace(workspace: Path) -> Path:
    library = workspace / "library" / "premium-iron"
    library.mkdir(parents=True)
    _make_image(library / "iron-gate-01.png", (245, 240, 235), accent=(33, 36, 39))
    _make_image(library / "iron-gate-02.png", (232, 236, 238), accent=(42, 47, 51))
    (library / "metadata.json").write_text(
        json.dumps(
            {
                "category": "Gate",
                "style": "Luxury modern",
                "tags": ["premium", "clean lines", "retail"],
                "use_case": "Shopify hero reference",
                "notes": "Calm premium framing",
            }
        ),
        encoding="utf-8",
    )

    products_dir = workspace / "products" / "source"
    products_dir.mkdir(parents=True)
    _make_image(products_dir / "product-source-1.png", (242, 242, 236), accent=(68, 75, 80))
    _make_image(products_dir / "product-source-2.png", (236, 233, 228), accent=(60, 68, 73))

    csv_path = workspace / "products.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "product_id",
                "title",
                "category",
                "source_image_paths",
                "vendor",
                "tags",
                "key_features",
                "materials",
                "target_style",
                "notes",
                "target_aspect_ratio",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "product_id": "gate-001",
                "title": "Empire Iron Gate",
                "category": "Gate",
                "source_image_paths": "products/source/product-source-1.png|products/source/product-source-2.png",
                "vendor": "Empire",
                "tags": "iron|premium|modern",
                "key_features": "arched frame|matte finish|clean silhouette",
                "materials": "iron|steel",
                "target_style": "Luxury modern",
                "notes": "Prioritize hero-ready angles",
                "target_aspect_ratio": "1:1",
            }
        )
    return workspace


def _make_image(path: Path, background: tuple[int, int, int], accent: tuple[int, int, int]) -> None:
    image = Image.new("RGB", (1200, 1200), background)
    draw = ImageDraw.Draw(image)
    draw.rectangle((120, 220, 1080, 1020), fill=accent)
    draw.rectangle((180, 260, 1020, 320), fill=(background[0] - 10, background[1] - 10, background[2] - 10))
    image.save(path)


def invoke_in(workspace: Path, runner: CliRunner, args: list[str]):
    return runner.invoke(app, args, catch_exceptions=False, env={}, color=False, standalone_mode=True, obj=None, terminal_width=120)
