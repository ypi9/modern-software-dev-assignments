# Action Item Extractor

A minimal FastAPI + SQLite application that turns free-form notes into a
checklist of action items. Notes can be extracted with either a fast
rule-based heuristic or a local LLM via [Ollama](https://ollama.com/).

This is the Week 2 assignment for CS146S (Modern Software Development).

## Features

- **Two extractors**, side by side:
  - `extract_action_items()` — bullet/checkbox/keyword heuristics, no
    dependencies, runs in microseconds.
  - `extract_action_items_llm()` — calls a local LLM through Ollama using
    structured JSON output (Pydantic schema) so the response is guaranteed
    to be a `list[str]`.
- **Persistence**: notes and action items are stored in SQLite; the DB
  location is configurable.
- **Minimal HTML frontend** with three buttons:
  - **Extract** — heuristic extractor.
  - **Extract LLM** — Ollama-powered extractor.
  - **List Notes** — fetches and renders all saved notes.
- **Typed API contract**: every endpoint uses Pydantic schemas, so the
  OpenAPI spec at `/docs` is accurate.
- **Targeted error handling**: a missing Ollama server returns `503`, a
  malformed LLM response returns `502`, and missing rows return `404`.

## Project layout

```
week2/
├── app/
│   ├── main.py              FastAPI app, lifespan, error handlers
│   ├── config.py            Settings (DB path, Ollama model)
│   ├── schemas.py           Pydantic request/response models
│   ├── db.py                SQLite layer (context-managed connection)
│   ├── routers/
│   │   ├── notes.py         /notes endpoints
│   │   └── action_items.py  /action-items endpoints
│   └── services/
│       └── extract.py       Heuristic + LLM extractors
├── frontend/
│   └── index.html           Single-page UI served from /
├── tests/
│   ├── test_extract.py      Unit tests for both extractors
│   └── test_api.py          API tests with TestClient
├── assignment.md            Course assignment
├── writeup.md               Submission writeup
└── README.md                This file
```

## Setup

The repo uses [Poetry](https://python-poetry.org/) for dependency management;
all commands below assume you run them from the **repository root**
(`modern-software-dev-assignments/`), not from `week2/`.

### 1. Install dependencies

```bash
poetry install
```

This creates a virtualenv and installs FastAPI, Uvicorn, Pydantic,
python-dotenv, the Ollama Python client, and the dev tools
(pytest, ruff, black).

### 2. Install and start Ollama (optional, required only for "Extract LLM")

```bash
# macOS
brew install --cask ollama
ollama serve         # leave running in another terminal

# Pull a small model (default is llama3.2:3b, ~2 GB)
ollama pull llama3.2:3b
```

If Ollama is not running, the rule-based `/action-items/extract` still works
and `/action-items/extract-llm` will return a clean `503` with the message
"Ollama is not reachable...".

### 3. Configuration (optional)

All configuration is read from environment variables (or a `.env` file at
the repo root). Defaults are sensible for local development.

| Variable        | Default                | Description                              |
|-----------------|------------------------|------------------------------------------|
| `DATABASE_PATH` | `week2/data/app.db`    | SQLite database file location.           |
| `OLLAMA_MODEL`  | `llama3.2:3b`          | Ollama model used by the LLM extractor.  |

Example `.env`:

```dotenv
OLLAMA_MODEL=mistral-nemo:12b
DATABASE_PATH=/tmp/week2.db
```

### 4. Run the server

```bash
poetry run uvicorn week2.app.main:app --reload
```

Then open <http://127.0.0.1:8000/> for the UI, or <http://127.0.0.1:8000/docs>
for the auto-generated OpenAPI documentation.

## API reference

All endpoints return JSON. Request and response shapes are formally defined
in [`week2/app/schemas.py`](app/schemas.py).

### Notes

| Method | Path                    | Body                | Response               | Notes                                  |
|--------|-------------------------|---------------------|------------------------|----------------------------------------|
| POST   | `/notes`                | `{content: str}`    | `NoteOut` (201)        | `content` must be non-empty.           |
| GET    | `/notes`                | -                   | `list[NoteOut]`        | Newest first. Powers "List Notes".     |
| GET    | `/notes/{note_id}`      | -                   | `NoteOut` (or 404)     |                                        |

`NoteOut`:

```json
{ "id": 1, "content": "...", "created_at": "2026-05-26 12:34:56" }
```

### Action items

| Method | Path                                 | Body                              | Response               | Notes                                                   |
|--------|--------------------------------------|-----------------------------------|------------------------|---------------------------------------------------------|
| POST   | `/action-items/extract`              | `{text: str, save_note?: bool}`   | `ExtractResponse`      | Heuristic (rule-based) extraction.                      |
| POST   | `/action-items/extract-llm`          | `{text: str, save_note?: bool}`   | `ExtractResponse`      | Ollama-powered extraction. Requires `ollama serve`.     |
| GET    | `/action-items?note_id=`             | -                                 | `list[ActionItemOut]`  | Filter by `note_id` (optional). Newest first.           |
| POST   | `/action-items/{id}/done`            | `{done?: bool}`                   | `MarkDoneResponse`     | 404 if the id does not exist.                           |

`ExtractResponse`:

```json
{ "note_id": 7, "items": [{ "id": 12, "text": "Set up database" }, ...] }
```

`ActionItemOut`:

```json
{
  "id": 12,
  "note_id": 7,
  "text": "Set up database",
  "done": false,
  "created_at": "2026-05-26 12:34:56"
}
```

### HTTP status codes

| Status | Meaning                                                                |
|--------|------------------------------------------------------------------------|
| 200    | OK                                                                     |
| 201    | Note created                                                           |
| 400    | Required field missing (e.g. whitespace-only `content`)                |
| 404    | Resource (note / action item) not found                                |
| 422    | Pydantic validation failure (missing fields, `text` < 1 char, etc.)    |
| 500    | Unexpected database error (logged server-side)                         |
| 502    | LLM returned malformed JSON or an explicit error                       |
| 503    | Ollama is unreachable (run `ollama serve` and try again)               |

## Running the tests

The test suite uses **pytest** and runs entirely without Ollama (the LLM
extractor is mocked, and `httpx.ConnectError` is simulated for the 503 path).

```bash
poetry run pytest week2/tests/ -v
```

Expected output: `15 passed`.

| File                              | What it covers                                                         |
|-----------------------------------|------------------------------------------------------------------------|
| [`tests/test_extract.py`](tests/test_extract.py) | Unit tests for `extract_action_items()` and `extract_action_items_llm()` (mocked Ollama). |
| [`tests/test_api.py`](tests/test_api.py)         | End-to-end tests using `TestClient` against a per-test temp SQLite DB. |

Run a single file:

```bash
poetry run pytest week2/tests/test_extract.py -v
```

Filter by name:

```bash
poetry run pytest week2/tests/ -k extract_llm -v
```

## Development tools

```bash
poetry run ruff check week2/        # lint
poetry run black week2/             # format
```

Configuration lives in the repo-root [`pyproject.toml`](../pyproject.toml).

## Architecture notes

- **Database initialization** runs inside FastAPI's `lifespan` context
  manager, not at module import time, so tests can create a clean app with
  a temporary database via the `DATABASE_PATH` env var.
- **Settings** are resolved once via `@lru_cache(1)`-decorated
  `get_settings()`; tests call `get_settings.cache_clear()` between cases to
  pick up new env vars.
- **The `extract_action_items_llm` function** uses Ollama structured outputs
  (`format=ActionItemsResponse.model_json_schema()`) with
  `options={"temperature": 0}` for deterministic JSON-only responses, then
  parses the result through Pydantic for validation.
- **The router layer never touches `sqlite3.Row`**; the DB layer returns
  plain dicts so the routers can construct Pydantic models directly.

## License

Course assignment material; no license claimed.
