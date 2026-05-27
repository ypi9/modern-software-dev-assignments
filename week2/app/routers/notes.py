"""Notes API router (Exercise 3 refactor).

Uses Pydantic schemas for both request validation and response serialization
so the contract is visible in OpenAPI and enforced at the type system.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from .. import db
from ..schemas import NoteCreate, NoteOut

router = APIRouter(prefix="/notes", tags=["notes"])


@router.post("", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def create_note(payload: NoteCreate) -> NoteOut:
    content = payload.content.strip()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="content is required"
        )
    note_id = db.insert_note(content)
    note = db.get_note(note_id)
    if note is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="failed to persist note",
        )
    return NoteOut(**note)


@router.get("", response_model=list[NoteOut])
def list_all_notes() -> list[NoteOut]:
    return [NoteOut(**row) for row in db.list_notes()]


@router.get("/{note_id}", response_model=NoteOut)
def get_single_note(note_id: int) -> NoteOut:
    row = db.get_note(note_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="note not found"
        )
    return NoteOut(**row)
