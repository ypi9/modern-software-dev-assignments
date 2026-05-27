"""API-level tests for the FastAPI app (Exercise 4).

Uses ``TestClient`` against a temporary SQLite database and mocks the
LLM extractor so tests do not require a running Ollama server.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterator
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from ..app.config import get_settings


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Spin up a fresh app + DB for each test."""
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    get_settings.cache_clear()

    # Importing main triggers router wiring; lifespan creates the schema.
    from ..app.main import app

    with TestClient(app) as test_client:
        yield test_client

    get_settings.cache_clear()


# ---------------------------------------------------------------------------
# /action-items/extract-llm
# ---------------------------------------------------------------------------


def test_extract_llm_returns_items(client: TestClient) -> None:
    with patch(
        "week2.app.routers.action_items.extract_action_items_llm",
        return_value=["Set up database", "Write tests"],
    ):
        response = client.post(
            "/action-items/extract-llm",
            json={"text": "- Set up DB\n- Write tests", "save_note": True},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["note_id"] is not None
    assert [item["text"] for item in body["items"]] == [
        "Set up database",
        "Write tests",
    ]
    assert all(isinstance(item["id"], int) for item in body["items"])


def test_extract_llm_rejects_empty_text(client: TestClient) -> None:
    response = client.post(
        "/action-items/extract-llm", json={"text": "", "save_note": False}
    )
    assert response.status_code == 422


def test_extract_llm_returns_503_when_ollama_unreachable(client: TestClient) -> None:
    with patch(
        "week2.app.routers.action_items.extract_action_items_llm",
        side_effect=httpx.ConnectError("Connection refused"),
    ):
        response = client.post(
            "/action-items/extract-llm",
            json={"text": "- do the thing", "save_note": False},
        )

    assert response.status_code == 503
    assert "Ollama" in response.json()["detail"]


# ---------------------------------------------------------------------------
# GET /notes  (used by the new "List Notes" button)
# ---------------------------------------------------------------------------


def test_list_notes_empty(client: TestClient) -> None:
    response = client.get("/notes")
    assert response.status_code == 200
    assert response.json() == []


def test_list_notes_returns_persisted_notes_newest_first(client: TestClient) -> None:
    client.post("/notes", json={"content": "first note"})
    client.post("/notes", json={"content": "second note"})

    response = client.get("/notes")
    assert response.status_code == 200
    notes = response.json()
    assert [n["content"] for n in notes] == ["second note", "first note"]
    assert all({"id", "content", "created_at"} <= n.keys() for n in notes)


# ---------------------------------------------------------------------------
# Existing /action-items/extract (heuristic) still works post-refactor
# ---------------------------------------------------------------------------


def test_extract_heuristic_round_trip(client: TestClient) -> None:
    response = client.post(
        "/action-items/extract",
        json={
            "text": "- [ ] Set up database\n* Write tests",
            "save_note": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["note_id"] is not None
    texts = [item["text"] for item in body["items"]]
    assert "Set up database" in texts
    assert "Write tests" in texts
