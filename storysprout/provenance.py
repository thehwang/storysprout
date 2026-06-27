from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, Field

from storysprout.config import Settings
from storysprout.models import BookRecord


class PipelineStage(BaseModel):
    id: str
    label: str
    kid_label: str
    provider: str
    model: str


class BookProvenance(BaseModel):
    orchestrator: str = "Genblaze"
    storage: str | None = None
    stages: list[PipelineStage] = Field(default_factory=list)
    manifest_uris: list[str] = Field(default_factory=list)
    book_url: str | None = None
    image_seed: int | None = None
    run_id: str | None = None
    created_at: str | None = None


def build_provenance(
    settings: Settings,
    book: BookRecord,
    *,
    run_id: str,
    use_b2: bool,
    book_url: str | None = None,
) -> BookProvenance:
    return BookProvenance(
        orchestrator="Genblaze",
        storage="Backblaze B2" if use_b2 else "Local disk (demo)",
        stages=[
            PipelineStage(
                id="plan",
                label="Story planning",
                kid_label="A friendly writer dreamed up the story",
                provider="GMI Cloud",
                model=settings.chat_model,
            ),
            PipelineStage(
                id="art",
                label="Illustrations",
                kid_label="An artist painted every page",
                provider="GMI Cloud",
                model=settings.image_model,
            ),
            PipelineStage(
                id="voice",
                label="Narration",
                kid_label="A storyteller read the words aloud",
                provider="GMI Cloud",
                model=settings.tts_model,
            ),
        ],
        manifest_uris=list(book.manifest_uris),
        book_url=book_url,
        image_seed=settings.image_seed,
        run_id=run_id,
        created_at=datetime.now(UTC).isoformat(),
    )


def provenance_from_payload(payload: dict) -> BookProvenance | None:
    raw = payload.get("provenance")
    if raw is None:
        return legacy_provenance(payload)
    return BookProvenance.model_validate(raw)


def legacy_provenance(payload: dict) -> BookProvenance:
    """Best-effort provenance for books saved before the panel shipped."""
    settings = Settings.from_env()
    return BookProvenance(
        orchestrator="Genblaze",
        storage="Backblaze B2" if payload.get("book_url") else "Local disk (demo)",
        stages=[
            PipelineStage(
                id="plan",
                label="Story planning",
                kid_label="A friendly writer dreamed up the story",
                provider="GMI Cloud",
                model=settings.chat_model,
            ),
            PipelineStage(
                id="art",
                label="Illustrations",
                kid_label="An artist painted every page",
                provider="GMI Cloud",
                model=settings.image_model,
            ),
            PipelineStage(
                id="voice",
                label="Narration",
                kid_label="A storyteller read the words aloud",
                provider="GMI Cloud",
                model=settings.tts_model,
            ),
        ],
        manifest_uris=payload.get("manifest_uris") or [],
        book_url=payload.get("book_url"),
        image_seed=settings.image_seed,
        run_id=payload.get("run_id"),
        created_at=payload.get("created_at"),
    )
