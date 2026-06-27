from __future__ import annotations

from pydantic import BaseModel, Field


class StoryPage(BaseModel):
    page: int = Field(ge=1, description="1-based page number")
    text: str = Field(description="Short narration text for this page (1-3 sentences, child-friendly)")
    illustration_prompt: str = Field(
        description="Visual scene description for the illustrator — characters, setting, action"
    )


class StoryPlan(BaseModel):
    title: str
    character_bible: str = Field(
        description="Consistent character description: name, species, colors, clothes, personality cues"
    )
    art_style_notes: str = Field(description="Extra art-direction notes for visual consistency")
    pages: list[StoryPage] = Field(min_length=1, max_length=8)


class BookPageRecord(BaseModel):
    page: int
    text: str
    illustration_prompt: str
    image_url: str | None = None
    image_sha256: str | None = None
    audio_url: str | None = None
    audio_sha256: str | None = None


class BookRecord(BaseModel):
    seed: str
    style: str
    title: str
    character_bible: str
    art_style_notes: str
    pages: list[BookPageRecord]
    manifest_uris: list[str] = Field(default_factory=list)


class ImageCheckpoint(BaseModel):
    """Saved after ART so --from-plan can skip PLAN/ART and run VOICE only."""

    seed: str
    style: str
    pages: list[BookPageRecord]
    manifest_uris: list[str] = Field(default_factory=list)
