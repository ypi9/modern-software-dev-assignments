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
TODO
``` 

Generated/Modified Code Snippets:
```
TODO: List all modified code files with the relevant line numbers. (We anticipate there may be multiple scattered changes here – just produce as comprehensive of a list as you can.)
```


### Exercise 4: Use Agentic Mode to Automate a Small Task
Prompt: 
```
TODO
``` 

Generated Code Snippets:
```
TODO: List all modified code files with the relevant line numbers.
```


### Exercise 5: Generate a README from the Codebase
Prompt: 
```
TODO
``` 

Generated Code Snippets:
```
TODO: List all modified code files with the relevant line numbers.
```


## SUBMISSION INSTRUCTIONS
1. Hit a `Command (⌘) + F` (or `Ctrl + F`) to find any remaining `TODO`s in this file. If no results are found, congratulations – you've completed all required fields. 
2. Make sure you have all changes pushed to your remote repository for grading.
3. Submit via Gradescope. 