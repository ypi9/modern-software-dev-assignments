from __future__ import annotations

import re
from typing import List

from ollama import chat
from pydantic import BaseModel

from ..config import DEFAULT_OLLAMA_MODEL, get_settings

# LLM extraction: requires `ollama serve` and a pulled model (default: llama3.2:3b).
# Generated: system prompt for Ollama structured action-item extraction (Exercise 1).
LLM_SYSTEM_PROMPT = """You extract actionable tasks from meeting notes or free-form text.
Return one discrete task per item, phrased as a concise imperative (e.g. "Set up database").
Strip list markers, checkboxes, and prefixes like todo:/action:/next: from each item.
Ignore narrative or non-actionable sentences. Return JSON only."""


class ActionItemsResponse(BaseModel):
    """Structured output schema for Ollama (JSON object with items array)."""

    items: list[str]


BULLET_PREFIX_PATTERN = re.compile(r"^\s*([-*•]|\d+\.)\s+")
KEYWORD_PREFIXES = (
    "todo:",
    "action:",
    "next:",
)


def _is_action_line(line: str) -> bool:
    stripped = line.strip().lower()
    if not stripped:
        return False
    if BULLET_PREFIX_PATTERN.match(stripped):
        return True
    if any(stripped.startswith(prefix) for prefix in KEYWORD_PREFIXES):
        return True
    if "[ ]" in stripped or "[todo]" in stripped:
        return True
    return False


def extract_action_items(text: str) -> List[str]:
    lines = text.splitlines()
    extracted: List[str] = []
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if _is_action_line(line):
            cleaned = BULLET_PREFIX_PATTERN.sub("", line)
            cleaned = cleaned.strip()
            # Trim common checkbox markers
            cleaned = cleaned.removeprefix("[ ]").strip()
            cleaned = cleaned.removeprefix("[todo]").strip()
            extracted.append(cleaned)
    # Fallback: if nothing matched, heuristically split into sentences and pick imperative-like ones
    if not extracted:
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        for sentence in sentences:
            s = sentence.strip()
            if not s:
                continue
            if _looks_imperative(s):
                extracted.append(s)
    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: List[str] = []
    for item in extracted:
        lowered = item.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        unique.append(item)
    return unique


def _looks_imperative(sentence: str) -> bool:
    words = re.findall(r"[A-Za-z']+", sentence)
    if not words:
        return False
    first = words[0]
    # Crude heuristic: treat these as imperative starters
    imperative_starters = {
        "add",
        "create",
        "implement",
        "fix",
        "update",
        "write",
        "check",
        "verify",
        "refactor",
        "document",
        "design",
        "investigate",
    }
    return first.lower() in imperative_starters


def _deduplicate_items(items: List[str]) -> List[str]:
    seen: set[str] = set()
    unique: List[str] = []
    for item in items:
        lowered = item.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        unique.append(item)
    return unique


def extract_action_items_llm(text: str) -> List[str]:
    """Extract action items using Ollama with structured JSON output (Exercise 1)."""
    if not text.strip():
        return []

    response = chat(
        model=get_settings().ollama_model,
        messages=[
            {"role": "system", "content": LLM_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Extract action items from these notes:\n\n{text}",
            },
        ],
        format=ActionItemsResponse.model_json_schema(),
        options={"temperature": 0},
    )

    parsed = ActionItemsResponse.model_validate_json(response.message.content)
    cleaned = [item.strip() for item in parsed.items if item.strip()]
    return _deduplicate_items(cleaned)
