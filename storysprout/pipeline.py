from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from genblaze_core import Modality, Pipeline
from genblaze_core.pipeline.result import PipelineResult
from genblaze_gmicloud import GMICloudImageProvider

from storysprout.config import Settings
from storysprout.events import GrowEvent, emit
from storysprout.gmi_audio import StorySproutAudioProvider
from storysprout.models import BookPageRecord, BookRecord, ImageCheckpoint, StoryPlan
from storysprout.plan import plan_story, save_plan
from storysprout.provenance import build_provenance
from storysprout.storage import make_storage_sink, upload_json
from storysprout.styles import ArtStyle

GrowCallback = Callable[[GrowEvent], None] | None


def _first_asset_url(result: PipelineResult) -> tuple[str | None, str | None]:
    for step in result.run.steps:
        for asset in step.assets:
            return asset.url, asset.sha256
    return None, None


def _build_image_prompt(page_text: str, illustration: str, plan: StoryPlan, style: ArtStyle) -> str:
    return (
        f"{style.prefix} "
        f"Characters (keep consistent): {plan.character_bible}. "
        f"{plan.art_style_notes}. "
        f"Scene: {illustration}. "
        f"Mood from narration: {page_text}. "
        f"{style.suffix}"
    )


def _generate_images(
    plan: StoryPlan,
    style: ArtStyle,
    settings: Settings,
    sink,
) -> list[PipelineResult]:
    prompts = [
        _build_image_prompt(p.text, p.illustration_prompt, plan, style) for p in plan.pages
    ]
    pipe = (
        Pipeline("storysprout-art")
        .step(
            GMICloudImageProvider(api_key=settings.gmi_api_key),
            model=settings.image_model,
            prompt="placeholder",
            modality=Modality.IMAGE,
            seed=settings.image_seed,
            aspect_ratio="4:3",
            fallback_models=["reve-create-20250915"],
        )
    )
    return pipe.batch_run(prompts=prompts, sink=sink, max_concurrency=3, fail_fast=False)


def _generate_audio(plan: StoryPlan, settings: Settings, sink) -> list[PipelineResult]:
    prompts = [p.text for p in plan.pages]
    pipe = (
        Pipeline("storysprout-voice")
        .step(
            StorySproutAudioProvider(api_key=settings.gmi_api_key),
            model=settings.tts_model,
            prompt="placeholder",
            modality=Modality.AUDIO,
            voice_id="presenter_female",
            fallback_models=["inworld-tts-1.5-mini"],
        )
    )
    return pipe.batch_run(prompts=prompts, sink=sink, max_concurrency=3, fail_fast=False)


def _image_checkpoint_from_results(
    plan: StoryPlan,
    image_results: list[PipelineResult],
    *,
    seed: str,
    style: ArtStyle,
) -> ImageCheckpoint:
    manifest_uris: list[str] = []
    pages: list[BookPageRecord] = []
    for i, page in enumerate(plan.pages):
        img_url, img_hash = _first_asset_url(image_results[i])
        if image_results[i].manifest.manifest_uri:
            manifest_uris.append(image_results[i].manifest.manifest_uri)
        pages.append(
            BookPageRecord(
                page=page.page,
                text=page.text,
                illustration_prompt=page.illustration_prompt,
                image_url=img_url,
                image_sha256=img_hash,
            )
        )
    return ImageCheckpoint(
        seed=seed,
        style=style.id,
        pages=pages,
        manifest_uris=sorted(set(manifest_uris)),
    )


def save_image_checkpoint(checkpoint: ImageCheckpoint, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(checkpoint.model_dump_json(indent=2), encoding="utf-8")


def load_image_checkpoint(path: Path) -> ImageCheckpoint:
    return ImageCheckpoint.model_validate_json(path.read_text(encoding="utf-8"))


def grow_book(
    seed: str,
    style: ArtStyle,
    *,
    page_count: int,
    settings: Settings,
    plan: StoryPlan | None = None,
    image_checkpoint: ImageCheckpoint | None = None,
    use_b2: bool = True,
    run_dir: Path | None = None,
    run_id: str | None = None,
    on_event: GrowCallback = None,
) -> BookRecord:
    if plan is None:
        emit(on_event, GrowEvent(stage="planning", message=f"Planning story ({settings.chat_model})…"))
        plan = plan_story(seed, style, page_count=page_count, settings=settings)
    elif image_checkpoint is not None:
        emit(
            on_event,
            GrowEvent(stage="planning", message=f"Resuming — skipping PLAN/ART ({plan.title})"),
        )

    run_id = run_id or uuid.uuid4().hex[:12]
    if run_dir is not None:
        run_dir.mkdir(parents=True, exist_ok=True)
        save_plan(plan, run_dir / "plan.json")

    sink = None
    backend = None
    if use_b2:
        sink, backend = make_storage_sink(
            settings.b2_bucket,
            key_id=settings.b2_key_id,
            app_key=settings.b2_app_key,
        )

    manifest_uris: list[str] = []
    image_pages: list[BookPageRecord]

    if image_checkpoint is not None:
        if len(image_checkpoint.pages) != len(plan.pages):
            raise ValueError(
                f"Checkpoint has {len(image_checkpoint.pages)} pages but plan has {len(plan.pages)}"
            )
        image_pages = image_checkpoint.pages
        manifest_uris.extend(image_checkpoint.manifest_uris)
        for i, page in enumerate(plan.pages):
            if image_pages[i].page != page.page:
                raise ValueError(
                    f"Page mismatch at index {i}: checkpoint p{image_pages[i].page} vs plan p{page.page}"
                )
    else:
        emit(
            on_event,
            GrowEvent(
                stage="art",
                message=f"Generating {len(plan.pages)} illustrations ({settings.image_model})…",
                total_pages=len(plan.pages),
            ),
        )
        image_results = _generate_images(plan, style, settings, sink)
        checkpoint = _image_checkpoint_from_results(plan, image_results, seed=seed, style=style)
        image_pages = checkpoint.pages
        manifest_uris.extend(checkpoint.manifest_uris)
        for i, page in enumerate(plan.pages):
            if image_results[i].error_summary():
                emit(
                    on_event,
                    GrowEvent(
                        stage="art",
                        message=f"Page {page.page} image warning: {image_results[i].error_summary()}",
                        page=page.page,
                        total_pages=len(plan.pages),
                    ),
                )
        if run_dir is not None:
            save_image_checkpoint(checkpoint, run_dir / "images.json")
            emit(on_event, GrowEvent(stage="art", message="Illustrations saved to checkpoint"))

    emit(
        on_event,
        GrowEvent(
            stage="voice",
            message=f"Generating {len(plan.pages)} narration clips ({settings.tts_model})…",
            total_pages=len(plan.pages),
        ),
    )
    audio_results = _generate_audio(plan, settings, sink)

    pages: list[BookPageRecord] = []
    for i, page in enumerate(plan.pages):
        img = image_pages[i]
        aud_url, aud_hash = _first_asset_url(audio_results[i])
        if audio_results[i].error_summary():
            emit(
                on_event,
                GrowEvent(
                    stage="voice",
                    message=f"Page {page.page} audio warning: {audio_results[i].error_summary()}",
                    page=page.page,
                    total_pages=len(plan.pages),
                ),
            )
        if audio_results[i].manifest.manifest_uri:
            manifest_uris.append(audio_results[i].manifest.manifest_uri)
        pages.append(
            BookPageRecord(
                page=page.page,
                text=page.text,
                illustration_prompt=page.illustration_prompt,
                image_url=img.image_url,
                image_sha256=img.image_sha256,
                audio_url=aud_url,
                audio_sha256=aud_hash,
            )
        )

    book = BookRecord(
        seed=seed,
        style=style.id,
        title=plan.title,
        character_bible=plan.character_bible,
        art_style_notes=plan.art_style_notes,
        pages=pages,
        manifest_uris=sorted(set(manifest_uris)),
    )

    book_payload = book.model_dump()
    book_payload["run_id"] = run_id
    book_payload["created_at"] = datetime.now(UTC).isoformat()

    book_url: str | None = None

    if backend:
        emit(on_event, GrowEvent(stage="store", message="Uploading book.json to Backblaze B2…"))
        date = datetime.now(UTC).strftime("%Y-%m-%d")
        key = f"storysprout/runs/default/{date}/{run_id}/book.json"
        book_url = upload_json(backend, key, book_payload)

    book_payload["provenance"] = build_provenance(
        settings,
        book,
        run_id=run_id,
        use_b2=use_b2,
        book_url=book_url,
    ).model_dump()
    if book_url:
        book_payload["book_url"] = book_url

    if run_dir is not None:
        (run_dir / "book.json").write_text(json.dumps(book_payload, indent=2), encoding="utf-8")
        emit(on_event, GrowEvent(stage="store", message="Saved book.json locally"))

    if backend and book_url:
        date = datetime.now(UTC).strftime("%Y-%m-%d")
        key = f"storysprout/runs/default/{date}/{run_id}/book.json"
        upload_json(backend, key, book_payload)
        emit(on_event, GrowEvent(stage="store", message="Uploaded to B2"))

    emit(
        on_event,
        GrowEvent(stage="done", message=f"«{book.title}» — {len(book.pages)} pages ready"),
    )

    return book
