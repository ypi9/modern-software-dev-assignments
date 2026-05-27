"""Action items API router.

Endpoints:

* ``POST /action-items/extract``      - heuristic extractor (rule-based).
* ``POST /action-items/extract-llm``  - Ollama-powered extractor (Exercise 4).
* ``GET  /action-items``              - list persisted action items.
* ``POST /action-items/{id}/done``    - toggle the done flag.
"""

from __future__ import annotations

import logging
from typing import Callable, Optional

import httpx
from fastapi import APIRouter, HTTPException, status
from ollama import ResponseError
from pydantic import ValidationError

from .. import db
from ..schemas import (
    ActionItemOut,
    ExtractedActionItem,
    ExtractRequest,
    ExtractResponse,
    MarkDoneRequest,
    MarkDoneResponse,
)
from ..services.extract import extract_action_items, extract_action_items_llm

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/action-items", tags=["action-items"])


def _run_extraction(
    payload: ExtractRequest, extractor: Callable[[str], list[str]]
) -> ExtractResponse:
    """Shared persistence + serialization path for both extractors."""
    text = payload.text.strip()
    if not text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="text is required"
        )

    note_id: Optional[int] = db.insert_note(text) if payload.save_note else None
    items = extractor(text)
    ids = db.insert_action_items(items, note_id=note_id)
    return ExtractResponse(
        note_id=note_id,
        items=[ExtractedActionItem(id=i, text=t) for i, t in zip(ids, items)],
    )


@router.post("/extract", response_model=ExtractResponse)
def extract(payload: ExtractRequest) -> ExtractResponse:
    """Heuristic (rule-based) action-item extraction."""
    return _run_extraction(payload, extract_action_items)


@router.post("/extract-llm", response_model=ExtractResponse)
def extract_llm(payload: ExtractRequest) -> ExtractResponse:
    """LLM-powered action-item extraction via Ollama (Exercise 4).

    Surfaces transport and parsing failures as targeted HTTP errors so clients
    can show a useful message instead of an opaque 500.
    """
    try:
        return _run_extraction(payload, extract_action_items_llm)
    except (ConnectionError, httpx.ConnectError, httpx.HTTPError) as exc:
        logger.warning("Ollama unreachable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Ollama is not reachable. Run `ollama serve` and ensure the "
                "configured model is pulled."
            ),
        ) from exc
    except ResponseError as exc:
        logger.warning("Ollama responded with error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Ollama responded with an error: {exc}",
        ) from exc
    except ValidationError as exc:
        logger.warning("Ollama returned malformed JSON: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="LLM returned a response that did not match the expected schema.",
        ) from exc


@router.get("", response_model=list[ActionItemOut])
def list_action_items(note_id: Optional[int] = None) -> list[ActionItemOut]:
    return [ActionItemOut(**row) for row in db.list_action_items(note_id=note_id)]


@router.post("/{action_item_id}/done", response_model=MarkDoneResponse)
def mark_done(action_item_id: int, payload: MarkDoneRequest) -> MarkDoneResponse:
    updated = db.mark_action_item_done(action_item_id, payload.done)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="action item not found"
        )
    return MarkDoneResponse(id=action_item_id, done=payload.done)
