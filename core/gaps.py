"""Deterministic bidirectional skill-gap analysis."""

from __future__ import annotations

from typing import Any


def _clamp_level(value: Any) -> int:
    try:
        lvl = int(value)
    except (TypeError, ValueError):
        return 0
    return max(0, min(3, lvl))


def analyze_gaps(
    role: dict[str, Any],
    skill_levels: dict[str, int],
    evidence: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute missing skills, over-listed (un-evidenced) skills, and verified skills.

    Rules (per TRD.md):
    - Missing: target skill where current level < 2; gap_size = (2 - current) * weight.
      Sorted by gap_size descending, ties broken by weight descending.
    - Over-listed: skill claimed at level 2 or 3 with no non-empty evidence snippet.
    """
    evidence_by_skill: dict[str, list[dict[str, Any]]] = {}
    for item in evidence or []:
        sid = item.get("skill_id")
        snippet = str(item.get("snippet", "")).strip()
        if sid and snippet:
            evidence_by_skill.setdefault(sid, []).append(item)

    missing: list[dict[str, Any]] = []
    over_listed: list[dict[str, Any]] = []
    verified: list[dict[str, Any]] = []
    skill_matrix: list[dict[str, Any]] = []

    earned_weight = 0
    total_target_weight = 0

    for skill in role.get("skills", []):
        sid = skill["id"]
        name = skill["name"]
        weight = int(skill.get("weight", 1))
        current = _clamp_level(skill_levels.get(sid, 0))
        snippets = evidence_by_skill.get(sid, [])
        has_evidence = len(snippets) > 0

        total_target_weight += 2 * weight
        earned_weight += min(current, 2) * weight

        if current < 2:
            gap_size = (2 - current) * weight
            status = "missing"
            missing.append(
                {
                    "skill_id": sid,
                    "name": name,
                    "category": skill.get("category", "General"),
                    "weight": weight,
                    "current_level": current,
                    "target_level": 2,
                    "gap_size": gap_size,
                    "activity": skill.get("activity", f"Practise {name}."),
                    "reason": f"Your level: {current} of 2+ target (weight {weight}).",
                }
            )
        elif not has_evidence:
            status = "un_evidenced"
            over_listed.append(
                {
                    "skill_id": sid,
                    "name": name,
                    "category": skill.get("category", "General"),
                    "weight": weight,
                    "current_level": current,
                    "reason": "Claimed, not evidenced — add a resume/README snippet or lower your self-rating.",
                }
            )
        else:
            status = "verified"
            verified.append(
                {
                    "skill_id": sid,
                    "name": name,
                    "category": skill.get("category", "General"),
                    "weight": weight,
                    "current_level": current,
                    "snippets": [s["snippet"] for s in snippets],
                    "reason": f"Verified at level {current}/3 with {len(snippets)} evidence snippet(s).",
                }
            )

        skill_matrix.append(
            {
                "skill_id": sid,
                "name": name,
                "current_level": current,
                "target_level": 2,
                "weight": weight,
                "has_evidence": has_evidence,
                "status": status,
            }
        )

    missing.sort(key=lambda item: (item["gap_size"], item["weight"]), reverse=True)
    over_listed.sort(key=lambda item: (item["current_level"], item["weight"]), reverse=True)

    readiness_preview_pct = (
        round((earned_weight / total_target_weight) * 100) if total_target_weight > 0 else 0
    )

    return {
        "missing": missing,
        "over_listed": over_listed,
        "verified": verified,
        "skill_matrix": skill_matrix,
        "readiness_preview_pct": readiness_preview_pct,
        "has_any_rating": any(_clamp_level(v) > 0 for v in skill_levels.values()),
    }
