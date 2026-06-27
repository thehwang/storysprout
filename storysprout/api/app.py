from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from storysprout.api.db import BookIndex
from storysprout.api.jobs import JobManager
from storysprout.api.schemas import (
    BookDetailResponse,
    BookStatusResponse,
    BookSummary,
    CreateBookRequest,
    CreateBookResponse,
    StyleOption,
)
from storysprout.styles import STYLES
from storysprout.provenance import provenance_from_payload

load_dotenv()

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "output"
WEB_DIST = Path(__file__).resolve().parents[2] / "web" / "dist"
DB_PATH = OUTPUT_DIR / "storysprout.db"

index = BookIndex(DB_PATH)
jobs = JobManager(output_dir=OUTPUT_DIR, db=index)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    index.scan_runs_dir(OUTPUT_DIR / "runs")
    yield
    jobs._executor.shutdown(wait=False)


app = FastAPI(title="StorySprout", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/styles", response_model=list[StyleOption])
def list_styles() -> list[StyleOption]:
    return [StyleOption(id=s.id, label=s.label) for s in STYLES.values()]


@app.get("/api/books", response_model=list[BookSummary])
def list_books() -> list[BookSummary]:
    return index.list_recent()


@app.post("/api/books", response_model=CreateBookResponse)
async def create_book(req: CreateBookRequest) -> CreateBookResponse:
    try:
        run_id = await jobs.create(req)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return CreateBookResponse(run_id=run_id, status="queued")


@app.get("/api/books/{run_id}", response_model=BookDetailResponse)
def get_book(run_id: str) -> BookDetailResponse:
    row = index.get(run_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Book not found")

    book, payload = jobs.load_book(run_id)
    provenance = provenance_from_payload(payload) if payload else None
    return BookDetailResponse(
        run_id=run_id,
        status=row["status"],
        title=row["title"] or (book.title if book else None),
        error=row["error"],
        stage=row["stage"],
        message=row["message"],
        book=book if row["status"] == "complete" else None,
        created_at=row["created_at"],
        book_url=payload.get("book_url") if payload else None,
        provenance=provenance,
    )


@app.get("/api/books/{run_id}/status", response_model=BookStatusResponse)
def book_status(run_id: str) -> BookStatusResponse:
    row = index.get(run_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return BookStatusResponse(
        run_id=run_id,
        status=row["status"],
        title=row["title"],
        error=row["error"],
        stage=row["stage"],
        message=row["message"],
    )


@app.get("/api/books/{run_id}/events")
async def book_events(run_id: str) -> StreamingResponse:
    if index.get(run_id) is None:
        raise HTTPException(status_code=404, detail="Book not found")

    async def event_stream():
        last_key = ""
        while True:
            row = index.get(run_id)
            if row is None:
                break
            key = f"{row['stage']}:{row['message']}:{row['status']}"
            if key != last_key:
                payload = {
                    "stage": row["stage"] or row["status"],
                    "message": row["message"] or "",
                    "status": row["status"],
                }
                yield f"data: {json.dumps(payload)}\n\n"
                last_key = key
            if row["status"] in ("complete", "failed"):
                break
            await asyncio.sleep(0.75)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


if WEB_DIST.is_dir():
    assets_dir = WEB_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    def spa(full_path: str) -> FileResponse:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404)
        target = WEB_DIST / full_path
        if target.is_file():
            return FileResponse(target)
        return FileResponse(WEB_DIST / "index.html")
