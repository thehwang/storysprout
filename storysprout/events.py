from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

GrowStage = Literal["planning", "art", "voice", "store", "done", "error"]


class GrowEvent(BaseModel):
    stage: GrowStage
    message: str
    page: int | None = None
    total_pages: int | None = None


def emit(on_event, event: GrowEvent) -> None:
    if on_event is not None:
        on_event(event)
    else:
        print(f"→ {event.message}")
