# StorySprout

**One sentence grows into an illustrated, narrated storybook.**

W1 CLI spike for the [Backblaze Generative Media Hackathon](https://backblaze-generative-media.devpost.com/) — orchestrated with [Genblaze](https://github.com/backblaze-labs/genblaze), models via [GMI Cloud](https://console.gmicloud.ai/), assets on **Backblaze B2**.

## Quick start

```bash
cd personal/StorySprout
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env   # fill GMI_API_KEY + B2 credentials
```

### Dry run (no API keys)

```bash
storysprout grow "a shy dragon afraid of the dark" --dry-run
# → output/dry-run/plan.json (fixture story plan)
```

### Plan only (LLM → JSON)

```bash
storysprout grow "a shy dragon afraid of the dark" --plan-only --style watercolor
```

### Full pipeline (PLAN → ART → VOICE → B2)

```bash
storysprout grow "a shy dragon afraid of the dark" --style watercolor --pages 5
```

Without B2 credentials, save locally:

```bash
storysprout grow "..." --local
# → output/runs/<run_id>/plan.json + images.json + book.json
```

## Web app (W2/W3)

Build the React reader once:

```bash
cd web && npm install && npm run build
```

Run the API + static UI (imports existing books from `output/runs/`):

```bash
storysprout serve
# → http://127.0.0.1:8000
```

Development with hot reload:

```bash
# terminal 1
storysprout serve --reload

# terminal 2
cd web && npm run dev   # Vite on :5173, proxies /api → :8000
```

Open a finished book directly, e.g. `http://127.0.0.1:8000/book/900b59b29946`.

### API

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/api/books` | Start grow job (`seed`, `style`, `pages`, `local`) |
| `GET` | `/api/books/{run_id}` | Book detail + pages when complete |
| `GET` | `/api/books/{run_id}/events` | SSE progress stream |
| `GET` | `/api/books` | Recent books index |

Resume after ART (CLI):

```bash
storysprout grow "..." --from-plan output/runs/<run_id> --local
```

## Pipeline

1. **PLAN** — GMI `chat()` → structured `StoryPlan` JSON (title, character bible, pages)
2. **ART** — Genblaze `Pipeline.batch_run` → one illustration per page (Seedream)
3. **VOICE** — Genblaze `Pipeline.batch_run` → one TTS clip per page (MiniMax via GMI)
4. **STORE** — `ObjectStorageSink` → Backblaze B2 + `book.json` manifest index

## Styles

| ID | Description |
|----|-------------|
| `watercolor` | Soft watercolor (default) |
| `storybook` | Classic illustrated storybook |
| `nightlight` | Cozy bedtime glow |

## Environment

| Variable | Purpose |
|----------|---------|
| `GMI_API_KEY` | [GMI Cloud](https://console.gmicloud.ai/) — chat, image, TTS |
| `B2_KEY_ID`, `B2_APP_KEY`, `B2_BUCKET` | [Backblaze B2](https://www.backblaze.com/b2/cloud-storage.html) |
| `STORYSPROUT_CHAT_MODEL` | Optional LLM override |
| `STORYSPROUT_IMAGE_MODEL` | Optional image model override |
| `STORYSPROUT_TTS_MODEL` | Optional TTS model override |

## License

MIT
