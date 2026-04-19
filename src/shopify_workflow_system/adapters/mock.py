from __future__ import annotations

import hashlib
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from shopify_workflow_system.adapters.base import EmbeddingProvider, ImageGenerationProvider, ProviderBundle, TextProvider, VisionProvider
from shopify_workflow_system.models import ContentPackage, ProductBrief, ProductRecord, PromptPackage, ReferenceRecord, VisionScore

EMBEDDING_DIMENSION = 64


def _tokens(value: str) -> list[str]:
    return [token.strip(" ,.-").lower() for token in value.split() if token.strip(" ,.-")]


class DeterministicEmbeddingProvider(EmbeddingProvider):
    name = "deterministic-embedding"

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = np.zeros(EMBEDDING_DIMENSION, dtype=np.float32)
        tokens = _tokens(text) or ["blank"]
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            for index in range(EMBEDDING_DIMENSION):
                vector[index] += (digest[index % len(digest)] / 255.0) - 0.5
        norm = np.linalg.norm(vector)
        if norm == 0:
            return vector.tolist()
        return (vector / norm).tolist()


class MockTextProvider(TextProvider):
    name = "mock-text"

    def create_content(self, product: ProductRecord, brief: ProductBrief, references: list[ReferenceRecord]) -> ContentPackage:
        style = product.target_style or (references[0].style if references and references[0].style else "clean studio")
        bullets = [
            f"Built for {product.category.lower()} shoppers who want a {style.lower()} look.",
            f"Highlights: {', '.join(product.key_features[:3]) or 'clear visual consistency and commercial clarity'}.",
            f"Materials and finish cues: {', '.join(product.materials[:2]) or 'neutral premium presentation'}.",
        ]
        alt_texts = [
            f"{product.title} hero image in a {style.lower()} retail presentation.",
            f"{product.title} detail image showing finish and silhouette.",
            f"{product.title} alternate angle for Shopify gallery use.",
        ]
        return ContentPackage(
            shopify_title=f"{product.title} | {product.category}",
            description=f"{brief.summary} Styled for Shopify with concise, conversion-ready detail and a premium but clear visual tone.",
            bullets=bullets,
            alt_texts=alt_texts,
            seo_title=f"{product.title} - {product.category}",
            seo_description=f"Shop {product.title} with clean visuals, structured product copy, and ready-to-publish assets.",
        )

    def create_prompt_package(self, product: ProductRecord, brief: ProductBrief, references: list[ReferenceRecord], content: ContentPackage) -> PromptPackage:
        reference_notes = "; ".join(
            f"{reference.title} ({reference.style or reference.category or 'reference'})"
            for reference in references[:3]
        )
        style_notes = [
            product.target_style or "premium retail simplicity",
            "clean e-commerce presentation",
            "high commercial clarity",
        ]
        prompt = (
            f"Create a premium Shopify product image set for {product.title}. "
            f"Category: {product.category}. "
            f"Use this brief: {brief.summary}. "
            f"Reference direction: {reference_notes or 'clean premium reference set'}. "
            f"Target style notes: {', '.join(style_notes)}."
        )
        negative_prompt = "busy layout, watermark, logo, cluttered background, unreadable framing, distorted object"
        return PromptPackage(
            prompt=prompt,
            negative_prompt=negative_prompt,
            style_notes=style_notes,
            reference_ids=[reference.reference_id for reference in references],
        )


class MockVisionProvider(VisionProvider):
    name = "mock-vision"

    def score_image(self, image_path: Path, product: ProductRecord, prompt_package: PromptPackage, references: list[ReferenceRecord]) -> VisionScore:
        with Image.open(image_path) as image:
            pixels = np.asarray(image.convert("RGB"), dtype=np.float32)
        brightness = float(np.mean(pixels) / 255.0)
        contrast = float(np.std(pixels) / 255.0)
        reference_bonus = min(0.1 * len(references), 0.3)
        relevance = min(0.55 + reference_bonus, 0.95)
        cleanliness = max(0.55, 0.88 - abs(brightness - 0.65))
        quality = min(0.55 + contrast + 0.15, 0.95)
        commercial_readiness = min((cleanliness + quality) / 2.0, 0.95)
        style_fit = min(0.6 + reference_bonus + (0.05 if product.target_style else 0.0), 0.95)
        overall = round((relevance + cleanliness + quality + commercial_readiness + style_fit) / 5.0, 3)
        flags: list[str] = []
        if brightness < 0.25:
            flags.append("image_too_dark")
        if contrast < 0.08:
            flags.append("low_visual_separation")
        return VisionScore(
            overall=overall,
            relevance=round(relevance, 3),
            cleanliness=round(cleanliness, 3),
            quality=round(quality, 3),
            commercial_readiness=round(commercial_readiness, 3),
            style_fit=round(style_fit, 3),
            summary=f"Mock vision review scored the image at {overall:.2f} overall with a premium-retail bias.",
            flags=flags,
        )


class MockImageGenerationProvider(ImageGenerationProvider):
    name = "mock-image-gen"

    def generate_images(self, product: ProductRecord, prompt_package: PromptPackage, output_dir: Path, count: int = 3) -> list[Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        seed = int(hashlib.sha256(prompt_package.prompt.encode("utf-8")).hexdigest()[:8], 16)
        randomizer = random.Random(seed)
        generated_paths: list[Path] = []
        for index in range(count):
            width = 1400
            height = 1400
            image = Image.new("RGB", (width, height), self._background_color(randomizer, index))
            draw = ImageDraw.Draw(image)
            self._paint_scene(draw, width, height, randomizer, index)
            path = output_dir / f"{product.product_id}-{index + 1}.png"
            image.save(path)
            generated_paths.append(path)
        return generated_paths

    def _background_color(self, randomizer: random.Random, index: int) -> tuple[int, int, int]:
        palette = [
            (238, 234, 228),
            (223, 228, 231),
            (240, 240, 235),
            (229, 222, 210),
        ]
        return palette[index % len(palette)]

    def _paint_scene(self, draw: ImageDraw.ImageDraw, width: int, height: int, randomizer: random.Random, index: int) -> None:
        horizon = int(height * 0.72)
        draw.rectangle((0, horizon, width, height), fill=(120 + index * 10, 126 + index * 10, 120 + index * 6))
        panel_width = width // 12
        gap = max(14, panel_width // 3)
        x = 120 + (index * 18)
        while x < width - 120:
            top = 220 + randomizer.randint(-10, 18)
            draw.rectangle((x, top, x + panel_width, horizon), fill=(34, 41, 44))
            x += panel_width + gap
        rail_y = int(horizon * 0.56)
        draw.rectangle((80, rail_y, width - 80, rail_y + 16), fill=(52, 58, 61))
        draw.rectangle((80, rail_y + 140, width - 80, rail_y + 154), fill=(52, 58, 61))


def default_provider_bundle() -> ProviderBundle:
    return ProviderBundle(
        embeddings=DeterministicEmbeddingProvider(),
        text=MockTextProvider(),
        vision=MockVisionProvider(),
        image_generation=MockImageGenerationProvider(),
    )
