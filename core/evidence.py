"""Validation of AI-extracted skill evidence against role schema and source text."""

from __future__ import annotations

import json
import re
from typing import Any


def parse_json_payload(text: str) -> Any:
    """Extract a JSON array or object from raw LLM text (handles markdown code fences)."""
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try locating outermost array or object
        arr_start, arr_end = cleaned.find("["), cleaned.rfind("]")
        if arr_start != -1 and arr_end > arr_start:
            return json.loads(cleaned[arr_start : arr_end + 1])
        obj_start, obj_end = cleaned.find("{"), cleaned.rfind("}")
        if obj_start != -1 and obj_end > obj_start:
            return json.loads(cleaned[obj_start : obj_end + 1])
        raise


def validate_extracted_skills(
    raw_items: Any,
    role: dict[str, Any],
    source_text: str,
) -> tuple[list[dict[str, Any]], int]:
    """Validate LLM-extracted skills before display.

    Checks:
    1. skill_id exists in the target role's skill list.
    2. level is an integer (not bool) in 0..3.
    3. snippet is a non-empty exact substring of source_text.

    Returns (valid_items, dropped_count).
    """
    if isinstance(raw_items, str):
        try:
            raw_items = parse_json_payload(raw_items)
        except Exception:
            return [], 1

    if isinstance(raw_items, dict) and "skills" in raw_items:
        raw_items = raw_items["skills"]

    if not isinstance(raw_items, list):
        return [], 1

    valid_skill_ids = {s["id"]: s["name"] for s in role.get("skills", [])}
    deduped: dict[str, dict[str, Any]] = {}
    dropped = 0

    for item in raw_items:
        if not isinstance(item, dict):
            dropped += 1
            continue

        skill_id = item.get("skill_id")
        level = item.get("level")
        snippet = item.get("snippet")

        if not isinstance(skill_id, str) or skill_id not in valid_skill_ids:
            dropped += 1
            continue

        if isinstance(level, bool) or not isinstance(level, int) or not (0 <= level <= 3):
            dropped += 1
            continue

        if not isinstance(snippet, str):
            dropped += 1
            continue

        trimmed_snippet = snippet.strip()
        if not trimmed_snippet or trimmed_snippet not in source_text:
            dropped += 1
            continue

        existing = deduped.get(skill_id)
        if existing is None or level >= existing["level"]:
            deduped[skill_id] = {
                "skill_id": skill_id,
                "skill_name": valid_skill_ids[skill_id],
                "level": level,
                "snippet": trimmed_snippet,
                "source": "pasted_text",
            }

    return list(deduped.values()), dropped
