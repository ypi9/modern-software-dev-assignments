"""Pydantic request/response schemas (Exercise 3 refactor).

Centralizes API contracts so routers, OpenAPI docs, and clients share one
source of truth instead of free-form ``Dict[str, Any]`` payloads.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class NoteCreate(BaseModel):
    """Request body for creating a note."""

    content: str = Field(..., min_length=1, description="Raw note text.")


class NoteOut(BaseModel):
    """Note as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    content: str
    created_at: str


class ExtractRequest(BaseModel):
    """Request body for ``POST /action-items/extract``."""

    text: str = Field(..., min_length=1, description="Free-form notes to scan.")
    save_note: bool = Field(
        default=False,
        description="If true, persist the input text as a note before extraction.",
    )


class ExtractedActionItem(BaseModel):
    """Lightweight projection of an action item returned by /extract."""

    id: int
    text: str


class ExtractResponse(BaseModel):
    """Response body for ``POST /action-items/extract``."""

    note_id: Optional[int] = Field(
        default=None, description="Persisted note id, present iff save_note was true."
    )
    items: list[ExtractedActionItem]


class ActionItemOut(BaseModel):
    """Full action item record returned by listing endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    note_id: Optional[int]
    text: str
    done: bool
    created_at: str


class MarkDoneRequest(BaseModel):
    """Request body for marking an action item complete or incomplete."""

    done: bool = True


class MarkDoneResponse(BaseModel):
    """Response body for ``POST /action-items/{id}/done``."""

    id: int
    done: bool
