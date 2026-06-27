from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from storysprout.api.schemas import BookStatus, BookSummary


class BookIndex:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS books (
                    run_id TEXT PRIMARY KEY,
                    seed TEXT NOT NULL,
                    style TEXT NOT NULL,
                    title TEXT,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    run_dir TEXT NOT NULL,
                    error TEXT,
                    stage TEXT,
                    message TEXT
                )
                """
            )

    def upsert(
        self,
        *,
        run_id: str,
        seed: str,
        style: str,
        status: BookStatus,
        run_dir: Path,
        title: str | None = None,
        error: str | None = None,
        stage: str | None = None,
        message: str | None = None,
    ) -> None:
        created_at = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO books (run_id, seed, style, title, status, created_at, run_dir, error, stage, message)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id) DO UPDATE SET
                    title=excluded.title,
                    status=excluded.status,
                    error=excluded.error,
                    stage=excluded.stage,
                    message=excluded.message
                """,
                (
                    run_id,
                    seed,
                    style,
                    title,
                    status,
                    created_at,
                    str(run_dir),
                    error,
                    stage,
                    message,
                ),
            )

    def update_progress(
        self,
        run_id: str,
        *,
        status: BookStatus | None = None,
        title: str | None = None,
        error: str | None = None,
        stage: str | None = None,
        message: str | None = None,
    ) -> None:
        fields: list[str] = []
        values: list[object] = []
        for key, val in (
            ("status", status),
            ("title", title),
            ("error", error),
            ("stage", stage),
            ("message", message),
        ):
            if val is not None:
                fields.append(f"{key} = ?")
                values.append(val)
        if not fields:
            return
        values.append(run_id)
        with self._connect() as conn:
            conn.execute(f"UPDATE books SET {', '.join(fields)} WHERE run_id = ?", values)

    def get(self, run_id: str) -> sqlite3.Row | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM books WHERE run_id = ?", (run_id,)).fetchone()
        return row

    def list_recent(self, limit: int = 20) -> list[BookSummary]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM books ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            BookSummary(
                run_id=row["run_id"],
                seed=row["seed"],
                style=row["style"],
                title=row["title"],
                status=row["status"],
                created_at=row["created_at"],
                error=row["error"],
            )
            for row in rows
        ]

    def run_dir_for(self, run_id: str) -> Path | None:
        row = self.get(run_id)
        if row is None:
            return None
        return Path(row["run_dir"])

    def scan_runs_dir(self, runs_dir: Path) -> None:
        if not runs_dir.is_dir():
            return
        for child in sorted(runs_dir.iterdir()):
            if not child.is_dir():
                continue
            book_path = child / "book.json"
            if not book_path.is_file():
                continue
            if self.get(child.name) is not None:
                continue
            payload = json.loads(book_path.read_text(encoding="utf-8"))
            self.upsert(
                run_id=child.name,
                seed=payload.get("seed", ""),
                style=payload.get("style", "watercolor"),
                status="complete",
                run_dir=child,
                title=payload.get("title"),
                message="Imported from disk",
            )
