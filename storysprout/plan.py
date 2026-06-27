from __future__ import annotations

import json

from genblaze_core.exceptions import ProviderError
from genblaze_gmicloud import chat

from storysprout.config import Settings
from storysprout.models import StoryPlan
from storysprout.styles import ArtStyle

PLAN_SYSTEM = """You are a gentle children's book author and art director.
Given a seed idea, write a short picture book for ages 4-8.
Keep language simple, warm, and safe. No violence, fear beyond mild worry, or adult themes.
Each page needs distinct visual action for an illustrator.
Return ONLY valid JSON matching the requested schema."""


def _plan_json_hint() -> str:
    return (
        "Return ONLY a single JSON object with no markdown fences, matching this schema:\n"
        f"{json.dumps(StoryPlan.model_json_schema(), indent=2)}"
    )


def _chat_models(settings: Settings) -> list[str]:
    """Primary model first, then fallbacks (deduped, order preserved)."""
    seen: set[str] = set()
    ordered: list[str] = []
    for m in (settings.chat_model, *settings.chat_model_fallbacks):
        if m not in seen:
            seen.add(m)
            ordered.append(m)
    return ordered


def _parse_story_plan(text: str) -> StoryPlan:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        if text.endswith("```"):
            text = text.rsplit("```", 1)[0]
    return StoryPlan.model_validate_json(text.strip())


def _chat_plan(model: str, user: str, settings: Settings, *, structured: bool):
    system = PLAN_SYSTEM if structured else f"{PLAN_SYSTEM}\n\n{_plan_json_hint()}"
    return chat(
        model,
        prompt=user,
        system=system,
        temperature=0.7,
        response_format=StoryPlan if structured else None,
        api_key=settings.gmi_api_key,
        timeout=120.0,
    )


def _is_model_unavailable(exc: ProviderError) -> bool:
    msg = str(exc).lower()
    return "404" in msg or "no matching target" in msg or "not found" in msg


def _is_structured_output_unavailable(exc: ProviderError) -> bool:
    msg = str(exc).lower()
    return "response_format" in msg or "response format" in msg


def plan_story(
    seed: str,
    style: ArtStyle,
    *,
    page_count: int,
    settings: Settings,
) -> StoryPlan:
    user = (
        f"Seed idea: {seed}\n"
        f"Target pages: {page_count}\n"
        f"Art direction: {style.label} — {style.prefix}\n"
        "Write exactly the requested number of pages with a clear beginning, middle, and end."
    )

    last_err: Exception | None = None
    for model in _chat_models(settings):
        structured = True
        while True:
            mode = "structured" if structured else "JSON prompt"
            print(f"  trying chat model: {model} ({mode})")
            try:
                response = _chat_plan(model, user, settings, structured=structured)
                if not response.text.strip():
                    raise RuntimeError("empty response")
                return _parse_story_plan(response.text)
            except ProviderError as exc:
                last_err = exc
                if structured and _is_structured_output_unavailable(exc):
                    print("  ↳ structured output unavailable, retrying with JSON prompt…")
                    structured = False
                    continue
                if _is_model_unavailable(exc):
                    print("  ↳ model unavailable, trying next…")
                    break
                raise
            except Exception as exc:
                last_err = exc
                raise
        continue

    raise RuntimeError(
        f"No GMI chat model worked. Tried: {', '.join(_chat_models(settings))}. "
        f"Last error: {last_err}. "
        "List models: GET https://api.gmi-serving.com/v1/models (see docs.gmicloud.ai)."
    ) from last_err


def load_plan_from_path(path) -> StoryPlan:
    from pathlib import Path

    return StoryPlan.model_validate_json(Path(path).read_text(encoding="utf-8"))


def resolve_run_paths(path) -> tuple[Path, Path]:
    """Return (run_dir, plan_path) for a plan file or run directory."""
    from pathlib import Path

    p = Path(path)
    if p.is_dir():
        plan_path = p / "plan.json"
        if not plan_path.is_file():
            raise FileNotFoundError(f"No plan.json in run directory: {p}")
        return p, plan_path
    if p.is_file():
        return p.parent, p
    raise FileNotFoundError(f"Not found: {p}")


def load_fixture_plan() -> StoryPlan:
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "fixtures" / "sample_plan.json"
    return StoryPlan.model_validate_json(path.read_text(encoding="utf-8"))


def save_plan(plan: StoryPlan, path) -> None:
    from pathlib import Path

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
