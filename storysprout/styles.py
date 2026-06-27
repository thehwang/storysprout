from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ArtStyle:
    id: str
    label: str
    prefix: str
    suffix: str


STYLES: dict[str, ArtStyle] = {
    "watercolor": ArtStyle(
        id="watercolor",
        label="Soft Watercolor",
        prefix="Children's picture book, soft watercolor washes, gentle pastel palette.",
        suffix="Warm lighting, hand-painted feel, age 4-8, no text or letters in the image.",
    ),
    "storybook": ArtStyle(
        id="storybook",
        label="Classic Storybook",
        prefix="Classic illustrated children's storybook, rich colors, friendly shapes.",
        suffix="Clear composition, whimsical but readable, no text or letters in the image.",
    ),
    "nightlight": ArtStyle(
        id="nightlight",
        label="Nightlight Glow",
        prefix="Cozy bedtime story illustration, deep blues and warm golden highlights.",
        suffix="Soft glow, calm mood, age 4-8, no text or letters in the image.",
    ),
}


def get_style(style_id: str) -> ArtStyle:
    key = style_id.lower().strip()
    if key not in STYLES:
        choices = ", ".join(STYLES)
        raise ValueError(f"Unknown style {style_id!r}. Choose one of: {choices}")
    return STYLES[key]
