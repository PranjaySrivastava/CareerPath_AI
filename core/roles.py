"""Role catalogue loading and deterministic rule-based intake ranking."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ROLES_PATH = DATA_DIR / "roles.json"


def _load_roles_file(path: Path = ROLES_PATH) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_roles_metadata(path: Path = ROLES_PATH) -> dict[str, Any]:
    """Return attribution metadata for the curated O*NET 31.0 role catalogue."""
    return _load_roles_file(path).get("metadata", {})


def load_roles(path: Path = ROLES_PATH) -> list[dict[str, Any]]:
    """Load all curated roles from JSON."""
    return list(_load_roles_file(path).get("roles", []))


def get_role(role_id: str, roles: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
    """Lookup a single role by its id; returns None if unknown."""
    catalogue = roles if roles is not None else load_roles()
    for role in catalogue:
        if role.get("id") == role_id:
            return role
    return None


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def rank_roles_by_rules(
    interests: list[str],
    strengths_text: str = "",
    goals_selected: list[str] | None = None,
    roles: list[dict[str, Any]] | None = None,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    """Deterministically rank curated roles using tag & keyword overlap."""
    catalogue = roles if roles is not None else load_roles()
    interest_set = {item.strip().lower() for item in interests if item.strip()}
    strength_tokens = _tokenize(strengths_text)
    goal_tokens = _tokenize(" ".join(goals_selected or []))

    scored: list[tuple[float, dict[str, Any], list[str]]] = []
    for idx, role in enumerate(catalogue):
        tags = {str(t).lower() for t in role.get("tags", [])}
        skill_tokens: set[str] = set()
        for skill in role.get("skills", []):
            skill_tokens |= _tokenize(skill.get("name", ""))
            skill_tokens |= _tokenize(skill.get("id", "").replace("_", " "))

        matched_interests = sorted(interest_set & tags)
        matched_keywords = sorted((strength_tokens & (tags | skill_tokens)) - interest_set)
        goal_hits = len(goal_tokens & tags)

        score = (len(matched_interests) * 3.0) + (len(matched_keywords) * 1.5) + (goal_hits * 0.5)
        # Deterministic tie-breaker preserving catalogue priority order
        sort_score = score - (idx * 0.001)

        reasons: list[str] = []
        if matched_interests:
            reasons.append(f"matches your interest in {', '.join(matched_interests)}")
        if matched_keywords:
            reasons.append(f"aligns with your background in {', '.join(matched_keywords[:3])}")
        if not reasons:
            reasons.append("broad foundational tech track with clear entry milestones")

        reason_text = reasons[0].capitalize() + (f" and {reasons[1]}" if len(reasons) > 1 else "") + "."
        scored.append((sort_score, role, [reason_text]))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        {
            "role": item[1],
            "role_id": item[1]["id"],
            "title": item[1]["title"],
            "reason": item[2][0],
            "skill_count": len(item[1].get("skills", [])),
        }
        for item in scored[:top_k]
    ]
