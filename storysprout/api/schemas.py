from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from storysprout.models import BookRecord
from storysprout.provenance import BookProvenance


BookStatus = Literal["queued", "running", "complete", "failed"]


class StyleOption(BaseModel):
    id: str
    label: str


class CreateBookRequest(BaseModel):
    seed: str = Field(min_length=3, max_length=500)
    style: str = "watercolor"
    pages: int = Field(default=5, ge=3, le=8)
    local: bool = True


class CreateBookResponse(BaseModel):
    run_id: str
    status: BookStatus


class BookSummary(BaseModel):
    run_id: str
    seed: str
    style: str
    title: str | None
    status: BookStatus
    created_at: str
    error: str | None = None


class BookStatusResponse(BaseModel):
    run_id: str
    status: BookStatus
    title: str | None = None
    error: str | None = None
    stage: str | None = None
    message: str | None = None


class BookDetailResponse(BookStatusResponse):
    book: BookRecord | None = None
    created_at: str | None = None
    book_url: str | None = None
    provenance: BookProvenance | None = None
