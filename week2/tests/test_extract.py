import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from ..app.config import DEFAULT_OLLAMA_MODEL, get_settings
from ..app.services import extract as extract_module
from ..app.services.extract import extract_action_items, extract_action_items_llm


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    """Reset the cached Settings so env var changes are visible per test."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_extract_bullets_and_checkboxes():
    text = """
    Notes from meeting:
    - [ ] Set up database
    * implement API extract endpoint
    1. Write tests
    Some narrative sentence.
    """.strip()

    items = extract_action_items(text)
    assert "Set up database" in items
    assert "implement API extract endpoint" in items
    assert "Write tests" in items


# ---------------------------------------------------------------------------
# Tests for extract_action_items_llm (Exercise 2)
# Ollama.chat is mocked so tests are deterministic and do not require a
# running Ollama server.
# ---------------------------------------------------------------------------


def _fake_chat_response(items: list[str]) -> SimpleNamespace:
    """Build a stand-in for an ollama ChatResponse with a JSON message body."""
    return SimpleNamespace(
        message=SimpleNamespace(content=json.dumps({"items": items}))
    )


def test_llm_empty_input_returns_empty_without_calling_ollama():
    with patch.object(extract_module, "chat") as mock_chat:
        assert extract_action_items_llm("") == []
        assert extract_action_items_llm("   \n\t  ") == []
        mock_chat.assert_not_called()


def test_llm_bullet_list_returns_parsed_items():
    text = """
    - [ ] Set up database
    * implement API extract endpoint
    1. Write tests
    """.strip()
    expected = ["Set up database", "implement API extract endpoint", "Write tests"]

    with patch.object(
        extract_module, "chat", return_value=_fake_chat_response(expected)
    ) as mock_chat:
        items = extract_action_items_llm(text)

    assert items == expected
    mock_chat.assert_called_once()


def test_llm_keyword_prefixed_lines():
    text = """
    todo: refactor the database layer
    action: write integration tests
    next: deploy to staging
    """.strip()
    expected = [
        "Refactor the database layer",
        "Write integration tests",
        "Deploy to staging",
    ]

    with patch.object(
        extract_module, "chat", return_value=_fake_chat_response(expected)
    ):
        items = extract_action_items_llm(text)

    assert items == expected


def test_llm_strips_whitespace_and_drops_blanks():
    raw = ["  Set up database  ", "", "   ", "Write tests\n"]
    with patch.object(extract_module, "chat", return_value=_fake_chat_response(raw)):
        items = extract_action_items_llm("some notes")

    assert items == ["Set up database", "Write tests"]


def test_llm_deduplicates_case_insensitively():
    raw = ["Set up database", "set up database", "SET UP DATABASE", "Write tests"]
    with patch.object(extract_module, "chat", return_value=_fake_chat_response(raw)):
        items = extract_action_items_llm("some notes")

    assert items == ["Set up database", "Write tests"]


def test_llm_invokes_chat_with_expected_arguments():
    with patch.object(
        extract_module, "chat", return_value=_fake_chat_response([])
    ) as mock_chat:
        extract_action_items_llm("- do the thing")

    kwargs = mock_chat.call_args.kwargs
    assert kwargs["model"] == DEFAULT_OLLAMA_MODEL
    assert kwargs["options"] == {"temperature": 0}
    assert kwargs["format"]["type"] == "object"
    assert "items" in kwargs["format"]["properties"]
    roles = [m["role"] for m in kwargs["messages"]]
    assert roles == ["system", "user"]
    assert "- do the thing" in kwargs["messages"][1]["content"]


def test_llm_respects_ollama_model_env_var(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "mistral-nemo:12b")
    with patch.object(
        extract_module, "chat", return_value=_fake_chat_response([])
    ) as mock_chat:
        extract_action_items_llm("notes")

    assert mock_chat.call_args.kwargs["model"] == "mistral-nemo:12b"


def test_llm_raises_on_invalid_json_response():
    bad_response = SimpleNamespace(message=SimpleNamespace(content="not json at all"))
    with patch.object(extract_module, "chat", return_value=bad_response):
        with pytest.raises(Exception):
            extract_action_items_llm("notes")
