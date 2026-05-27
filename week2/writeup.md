# Week 2 Write-up
Tip: To preview this markdown file
- On Mac, press `Command (⌘) + Shift + V`
- On Windows/Linux, press `Ctrl + Shift + V`

## INSTRUCTIONS

Fill out all of the `TODO`s in this file.

## SUBMISSION DETAILS

Name: **TODO** \
SUNet ID: **TODO** \
Citations: **TODO**

This assignment took me about **TODO** hours to do. 


## YOUR RESPONSES
For each exercise, please include what prompts you used to generate the answer, in addition to the location of the generated response. Make sure to clearly add comments in your code documenting which parts are generated.

### Exercise 1: Scaffold a New Feature
Prompt: 
```
Implement extract_action_items_llm() with Ollama using structured JSON output
(Pydantic schema), OLLAMA_MODEL env var defaulting to llama3.2:3b, temperature 0,
empty-input early return, and deduplication. See attached plan.
``` 

Generated Code Snippets:
```
week2/app/services/extract.py
  - Lines 13-14: DEFAULT_OLLAMA_MODEL, Ollama prerequisite comment
  - Lines 16-21: LLM_SYSTEM_PROMPT (system instructions for extraction)
  - Lines 24-27: ActionItemsResponse Pydantic schema for structured output
  - Lines 108-116: _deduplicate_items helper (shared post-processing)
  - Lines 119-141: extract_action_items_llm() — Ollama chat, format schema, parse, dedup
```

Prerequisites: `ollama serve`, `ollama pull llama3.2:3b` (or set `OLLAMA_MODEL`).
Smoke test: empty input returns `[]` without calling Ollama.
```

### Exercise 2: Add Unit Tests
Prompt: 
```
TODO 2: Add Unit Tests
Write unit tests for extract_action_items_llm() covering multiple inputs
(e.g., bullet lists, keyword-prefixed lines, empty input) in
week2/tests/test_extract.py.
``` 

Generated Code Snippets:
```
week2/tests/test_extract.py
  - Lines 1-13: Imports (json, SimpleNamespace, unittest.mock.patch, pytest)
                and updated module imports
  - Lines 37-43: _fake_chat_response helper (builds JSON-encoded ChatResponse stub)
  - Lines 46-50: test_llm_empty_input_returns_empty_without_calling_ollama
                (empty + whitespace-only input; asserts chat is never called)
  - Lines 53-67: test_llm_bullet_list_returns_parsed_items (bullet list case)
  - Lines 70-86: test_llm_keyword_prefixed_lines (todo:/action:/next: case)
  - Lines 89-94: test_llm_strips_whitespace_and_drops_blanks
                (post-processing of LLM output)
  - Lines 97-102: test_llm_deduplicates_case_insensitively
  - Lines 105-118: test_llm_invokes_chat_with_expected_arguments
                  (verifies model, temperature=0, JSON schema format, message roles)
  - Lines 121-128: test_llm_respects_ollama_model_env_var (OLLAMA_MODEL override)
  - Lines 131-135: test_llm_raises_on_invalid_json_response (Pydantic validation)
```

Tests use `unittest.mock.patch.object(extract_module, "chat", ...)` so they are
deterministic and do not require a running Ollama server.
All 9 tests pass via `poetry run pytest week2/tests/test_extract.py`.
```

### Exercise 3: Refactor Existing Code for Clarity
Prompt: 
```
TODO 3: Refactor Existing Code for Clarity
Perform a refactor of the code in the backend, focusing in particular on
well-defined API contracts/schemas, database layer cleanup, app
lifecycle/configuration, and error handling.
``` 

Generated/Modified Code Snippets:
```
NEW FILES
  week2/app/schemas.py
    - NoteCreate / NoteOut          (notes contract)
    - ExtractRequest / ExtractResponse / ExtractedActionItem
    - ActionItemOut                 (full action item record)
    - MarkDoneRequest / MarkDoneResponse
  week2/app/config.py
    - Settings dataclass (database_path, ollama_model)
    - get_settings() with @lru_cache(1)
    - DEFAULT_OLLAMA_MODEL, DEFAULT_DB_PATH constants
    - load_dotenv() called once at module load

MODIFIED FILES
  week2/app/db.py
    - Module-level DB constants replaced with config-driven paths
    - New context-managed connection() helper (commit on success,
      rollback on exception, always closes)
    - init_db uses executescript for both tables in one call
    - Row -> dict conversion done in db layer (_row_to_dict,
      _action_item_row_to_dict); routers no longer touch sqlite3.Row
    - Added get_action_item() for 404 checks
    - mark_action_item_done() now returns bool (whether a row matched)
    - insert_action_items() short-circuits on empty iterable

  week2/app/main.py
    - Lifespan context manager replaces import-time init_db() side effect
    - Removed unused imports (Any, Dict, Optional, HTTPException)
    - Added sqlite3.Error global exception handler -> JSON 500
    - Frontend path constants pulled to module level

  week2/app/routers/notes.py
    - Pydantic NoteCreate/NoteOut replace Dict[str, Any] payloads
    - response_model on every route -> appears in OpenAPI schema
    - 201 Created on POST
    - Added GET /notes (list all)

  week2/app/routers/action_items.py
    - Pydantic schemas everywhere (ExtractRequest/Response,
      MarkDoneRequest/Response, ActionItemOut)
    - response_model declared per route
    - mark_done returns 404 when no row matched (was silent no-op)

  week2/app/services/extract.py
    - Removed local load_dotenv(); centralized via config.py
    - extract_action_items_llm now reads model via get_settings()
    - DEFAULT_OLLAMA_MODEL re-imported from config (single source of truth)

  week2/tests/test_extract.py
    - Updated imports to use config.DEFAULT_OLLAMA_MODEL
    - Added autouse fixture _clear_settings_cache so env-var test sees
      fresh Settings instead of the cached one
```

Verification:
- `poetry run pytest week2/tests/test_extract.py -v` -> 9 passed
- End-to-end TestClient smoke test exercised /, /action-items/extract,
  /action-items list, /action-items/{id}/done (both existing + missing),
  /notes/{id} (both existing + missing), empty-text validation.
  Frontend JSON contract preserved (`{note_id, items:[{id,text}]}`).
```


### Exercise 4: Use Agentic Mode to Automate a Small Task
Prompt: 
```
TODO 4: Use Agentic Mode to Automate Small Tasks
1. Integrate the LLM-powered extraction as a new endpoint. Update the
   frontend to include an "Extract LLM" button that, when clicked, triggers
   the extraction process via the new endpoint.
2. Expose one final endpoint to retrieve all notes. Update the frontend to
   include a "List Notes" button that, when clicked, fetches and displays
   them.
``` 

Generated Code Snippets:
```
BACKEND
  week2/app/routers/action_items.py
    - Refactored common persistence path into _run_extraction(payload, extractor)
      so /extract and /extract-llm share serialization + db logic.
    - NEW: POST /action-items/extract-llm endpoint
        * Uses extract_action_items_llm from services.extract
        * Translates transport/parse failures to targeted HTTP errors:
            - httpx.ConnectError / ConnectionError / httpx.HTTPError -> 503
            - ollama.ResponseError                                   -> 502
            - pydantic.ValidationError                                -> 502
        * Logs each failure mode via the module logger.

  week2/app/routers/notes.py
    - GET /notes (list all) was already added during Exercise 3 refactor
      and is reused here as the "List Notes" endpoint.

FRONTEND
  week2/frontend/index.html
    - Added "Extract LLM" button (#extract-llm) alongside "Extract".
    - Added "Saved notes" section with a "List Notes" button (#list-notes).
    - Refactored JS:
        * Shared renderItems(items) helper (extract + extract-llm reuse it).
        * Shared runExtract(endpoint, label) helper hits either endpoint.
        * loadNotes() fetches GET /notes and renders Note cards.
        * Surface backend error detail (e.g. 503 Ollama down) inline instead
          of a generic toast.
        * Added escapeHtml() to defend against unsafe textarea content.

TESTS
  week2/tests/test_api.py (NEW)
    - test_extract_llm_returns_items
        * Mocks extract_action_items_llm, asserts response shape + persistence.
    - test_extract_llm_rejects_empty_text
        * 422 from Pydantic min_length=1.
    - test_extract_llm_returns_503_when_ollama_unreachable
        * Simulates httpx.ConnectError -> 503 with "Ollama" detail.
    - test_list_notes_empty
    - test_list_notes_returns_persisted_notes_newest_first
        * Verifies content order + required fields.
    - test_extract_heuristic_round_trip
        * Regression for the original /extract endpoint.
    - Uses a per-test tmp_path SQLite DB via the DATABASE_PATH env var to
      isolate test state.
```

Verification: `poetry run pytest week2/tests/ -v` -> 15 passed (9 existing,
6 new). TestClient confirms the new buttons exist in the served HTML and
that `/action-items/extract-llm` is registered in the OpenAPI spec.
```


### Exercise 5: Generate a README from the Codebase
Prompt: 
```
TODO 5: Generate a README from the Codebase
Use Cursor to analyze the current codebase and generate a well-structured
README.md file. The README should include, at a minimum:
  - A brief overview of the project
  - How to set up and run the project
  - API endpoints and functionality
  - Instructions for running the test suite
``` 

Generated Code Snippets:
```
NEW FILE
  week2/README.md  (full document, ~180 lines)

Sections included:
  - Header + one-paragraph overview
  - Features (heuristic vs. LLM extractor, persistence, frontend buttons,
    typed API contract, error handling)
  - Project layout (annotated tree)
  - Setup
      1. poetry install
      2. Install + start Ollama (optional, only for Extract LLM);
         covers brew install, ollama serve, ollama pull llama3.2:3b
      3. Configuration table: DATABASE_PATH, OLLAMA_MODEL
      4. Run command: poetry run uvicorn week2.app.main:app --reload
  - API reference
      * Notes endpoints (POST/GET, response shapes)
      * Action items endpoints (extract, extract-llm, list, done)
      * Example JSON for NoteOut / ExtractResponse / ActionItemOut
      * HTTP status code table (200-503)
  - Running the tests
      * poetry run pytest week2/tests/ -v
      * Per-file breakdown of test_extract.py vs test_api.py
      * Filter examples (-k, single file)
  - Development tools (ruff, black)
  - Architecture notes
      * Lifespan-based DB init
      * Cached Settings via @lru_cache(1)
      * Ollama structured outputs + Pydantic validation
      * DB layer returns dicts, not sqlite3.Row
  - License note

The README was synthesized from:
  - app/main.py            (lifespan, mounted routes)
  - app/config.py          (env vars, defaults)
  - app/schemas.py         (request/response shapes)
  - app/routers/*.py       (endpoint list, status codes)
  - app/services/extract.py (heuristic + Ollama details)
  - frontend/index.html    (button labels)
  - tests/                 (commands + coverage summary)
  - pyproject.toml         (Poetry + tooling)
```



## SUBMISSION INSTRUCTIONS
1. Hit a `Command (⌘) + F` (or `Ctrl + F`) to find any remaining `TODO`s in this file. If no results are found, congratulations – you've completed all required fields. 
2. Make sure you have all changes pushed to your remote repository for grading.
3. Submit via Gradescope. 