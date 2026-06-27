from __future__ import annotations

import argparse
import os
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv

from storysprout.config import Settings
from storysprout.pipeline import grow_book, load_image_checkpoint
from storysprout.plan import load_fixture_plan, load_plan_from_path, plan_story, resolve_run_paths, save_plan
from storysprout.styles import get_style


def _cmd_grow(args: argparse.Namespace) -> int:
    settings = Settings.from_env()
    style = get_style(args.style)

    if args.dry_run:
        plan = load_fixture_plan()
        out = Path(args.output) / "dry-run"
        save_plan(plan, out / "plan.json")
        print(f"✓ Dry run — wrote fixture plan to {out / 'plan.json'}")
        print(f"  Title: {plan.title}")
        print(f"  Pages: {len(plan.pages)}")
        return 0

    if not settings.has_gmi():
        print("Error: GMI_API_KEY is not set. Copy .env.example → .env or use --dry-run.", file=sys.stderr)
        return 1

    use_b2 = not args.local
    if use_b2 and not settings.has_b2():
        print(
            "Error: B2 credentials missing (B2_KEY_ID, B2_APP_KEY, B2_BUCKET). "
            "Use --local to save under output/ without B2.",
            file=sys.stderr,
        )
        return 1

    if args.plan_only:
        plan = plan_story(args.seed, style, page_count=args.pages, settings=settings)
        out = Path(args.output)
        path = out / "plans" / f"{plan.title[:40].strip().replace(' ', '-').lower()}.json"
        save_plan(plan, path)
        print(f"✓ Plan only — {path}")
        print(json_preview(plan.model_dump()))
        return 0

    plan = None
    image_checkpoint = None
    run_id = uuid.uuid4().hex[:12]
    run_dir: Path = Path(args.output) / "runs" / run_id

    if args.from_plan:
        try:
            resume_dir, plan_path = resolve_run_paths(Path(args.from_plan))
        except FileNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        images_path = resume_dir / "images.json"
        if not images_path.is_file():
            print(
                f"Error: {images_path} not found.\n"
                "  --from-plan needs a run directory (or plan.json path) with images.json "
                "from a prior grow that finished ART.\n"
                "  Run a full grow once, or copy plan.json + images.json into the same folder.",
                file=sys.stderr,
            )
            return 1

        plan = load_plan_from_path(plan_path)
        image_checkpoint = load_image_checkpoint(images_path)
        run_dir = resume_dir
        run_id = resume_dir.name
        style = get_style(image_checkpoint.style)

    book = grow_book(
        args.seed,
        style,
        page_count=args.pages,
        settings=settings,
        plan=plan,
        image_checkpoint=image_checkpoint,
        use_b2=use_b2,
        run_dir=run_dir,
        run_id=run_id,
    )
    print(f"\n✓ «{book.title}» — {len(book.pages)} pages")
    for p in book.pages:
        print(f"  p{p.page}: image={_short(p.image_url)}  audio={_short(p.audio_url)}")
    return 0


def json_preview(obj: dict) -> str:
    import json

    return json.dumps(obj, indent=2, ensure_ascii=False)[:800] + "…"


def _short(url: str | None) -> str:
    if not url:
        return "(failed)"
    return url if len(url) < 60 else url[:57] + "…"


def main(argv: list[str] | None = None) -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(
        prog="storysprout",
        description="One sentence grows into an illustrated, narrated storybook.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    grow = sub.add_parser("grow", help="Grow a storybook from a seed sentence")
    grow.add_argument("seed", help='Seed idea, e.g. "a shy dragon afraid of the dark"')
    grow.add_argument(
        "--style",
        default="watercolor",
        choices=["watercolor", "storybook", "nightlight"],
        help="Illustration style (default: watercolor)",
    )
    grow.add_argument("--pages", type=int, default=5, help="Number of pages (default: 5)")
    grow.add_argument("--dry-run", action="store_true", help="Write fixture plan only, no API calls")
    grow.add_argument("--plan-only", action="store_true", help="Run PLAN stage only (LLM → JSON)")
    grow.add_argument(
        "--from-plan",
        metavar="PATH",
        help="Resume from a run dir or plan.json + images.json (skip PLAN/ART, run VOICE only)",
    )
    grow.add_argument("--local", action="store_true", help="Skip B2 upload; artifacts still under output/runs/")
    grow.add_argument("--output", default="output", help="Local output directory (default: output/)")
    grow.set_defaults(func=_cmd_grow)

    serve = sub.add_parser("serve", help="Run the web UI + FastAPI backend")
    serve.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    serve.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8000")),
        help="Bind port (default: PORT env or 8000)",
    )
    serve.add_argument("--reload", action="store_true", help="Auto-reload on code changes")
    serve.set_defaults(func=_cmd_serve)

    args = parser.parse_args(argv)
    return args.func(args)


def _cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run(
        "storysprout.api.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
