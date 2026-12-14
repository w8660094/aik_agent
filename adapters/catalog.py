"""Validate the synthetic catalog and bind each category to a known skill."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from PIL import Image, ImageDraw
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from public_agent.batch_runner import BatchSKUItem
from public_agent.sop.skill_engine import SkillRegistry


class Sample(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True, str_min_length=1)

    sku_id: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")
    category: str
    title: str
    mock_title: str
    expected: Literal["passed", "dlq_needs_review"]


def load_samples(path: Path, skills_root: Path) -> tuple[list[Sample], SkillRegistry]:
    samples = TypeAdapter(list[Sample]).validate_json(path.read_bytes())
    if not samples or len({s.sku_id.casefold() for s in samples}) != len(samples):
        raise ValueError("Expected a nonempty catalog with unique SKU IDs")
    registry = SkillRegistry(skills_root)
    entries = registry.list_index()
    if len(entries) != len(list(skills_root.glob("*/SKILL.md"))):
        raise ValueError("Duplicate skill name")
    for row in samples:
        skill, score = registry.match_for_category_with_score([row.category], row.title)
        # Guard against the core choosing the first entry on a zero-score match.
        if score <= 0 or row.category not in skill.category_match:
            raise ValueError("No explicit category rule")
        spec = skill.evaluation_policy.resolve_text_spec("title")
        if "DEMO_ONLY" not in spec.banned_terms:
            raise ValueError("Missing required sample rule")
    return samples, registry


def build_item(row: Sample, root: Path) -> BatchSKUItem:
    folder = root / row.sku_id
    folder.mkdir(parents=True, exist_ok=True)
    product = folder / "product.json"
    image = folder / "reference.png"
    product.write_text(json.dumps({
        "platform": "coupang", "product_id": row.sku_id, "category_path": [row.category],
        "title": row.title, "images": [{"local_path": image.name}],
    }, ensure_ascii=False), encoding="utf-8")
    canvas = Image.new("RGB", (320, 320), "white")
    draw = ImageDraw.Draw(canvas)
    if row.category == "home":
        draw.rounded_rectangle((36, 80, 284, 240), radius=14, fill="royalblue")
    else:
        draw.pieslice((35, 45, 285, 265), start=0, end=180, fill="seagreen")
    canvas.save(image)
    return BatchSKUItem(sku_id=row.sku_id, product_json_path=product, main_image_path=image)
