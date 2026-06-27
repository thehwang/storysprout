from __future__ import annotations

import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from storysprout.api.db import BookIndex
from storysprout.api.schemas import CreateBookRequest
from storysprout.config import Settings
from storysprout.events import GrowEvent
from storysprout.models import BookRecord
from storysprout.pipeline import grow_book
from storysprout.styles import get_style


class JobManager:
    def __init__(self, *, output_dir: Path, db: BookIndex) -> None:
        self.output_dir = output_dir
        self.runs_dir = output_dir / "runs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.db = db
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="grow")

    async def create(self, req: CreateBookRequest) -> str:
        settings = Settings.from_env()
        if not settings.has_gmi():
            raise RuntimeError("GMI_API_KEY is not set")

        use_b2 = not req.local
        if use_b2 and not settings.has_b2():
            raise RuntimeError("B2 credentials missing — use local=true or configure B2")

        run_id = uuid.uuid4().hex[:12]
        run_dir = self.runs_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        self.db.upsert(
            run_id=run_id,
            seed=req.seed,
            style=req.style,
            status="queued",
            run_dir=run_dir,
            message="Queued",
        )

        import asyncio

        loop = asyncio.get_running_loop()
        loop.run_in_executor(
            self._executor,
            self._run_sync,
            run_id,
            req,
            settings,
            run_dir,
            use_b2,
        )
        return run_id

    def _run_sync(
        self,
        run_id: str,
        req: CreateBookRequest,
        settings: Settings,
        run_dir: Path,
        use_b2: bool,
    ) -> None:
        try:
            style = get_style(req.style)

            def on_event(event: GrowEvent) -> None:
                self.db.update_progress(
                    run_id,
                    status="failed" if event.stage == "error" else "running",
                    stage=event.stage,
                    message=event.message,
                )

            self.db.update_progress(run_id, status="running", stage="planning", message="Starting…")

            book = grow_book(
                req.seed,
                style,
                page_count=req.pages,
                settings=settings,
                use_b2=use_b2,
                run_dir=run_dir,
                run_id=run_id,
                on_event=on_event,
            )

            self.db.update_progress(
                run_id,
                status="complete",
                title=book.title,
                stage="done",
                message="Book ready",
            )
        except Exception as exc:
            err = str(exc)
            self.db.update_progress(
                run_id,
                status="failed",
                stage="error",
                message=err,
                error=err,
            )
            traceback.print_exc()

    def load_book(self, run_id: str) -> tuple[BookRecord | None, dict | None]:
        row = self.db.get(run_id)
        if row is None:
            return None, None
        book_path = Path(row["run_dir"]) / "book.json"
        if not book_path.is_file():
            return None, None
        import json

        payload = json.loads(book_path.read_text(encoding="utf-8"))
        book = BookRecord.model_validate(payload)
        return book, payload
