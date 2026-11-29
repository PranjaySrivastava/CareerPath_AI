"""Deterministic progress tracking and readiness calculation."""

from __future__ import annotations

from typing import Any


def calculate_readiness(
    phases: list[dict[str, Any]],
    projects_done: dict[str, bool] | None = None,
) -> dict[str, Any]:
    """Compute completed projects, total projects, and whole-percent readiness.

    Also tracks which skills have been practiced/unlocked by completed projects.
    """
    done_map = projects_done or {}
    total = len(phases)
    completed = 0
    unlocked_skills: set[str] = set()

    for phase in phases:
        project = phase.get("project", {})
        pid = project.get("id")
        base_id = project.get("base_id")
        is_done = bool(done_map.get(pid) or (base_id and done_map.get(base_id)))
        if is_done:
            completed += 1
            for sid in project.get("skills_covered", []):
                unlocked_skills.add(sid)
            for sid in phase.get("focus_skill_ids", []):
                unlocked_skills.add(sid)

    readiness_pct = round((completed / total) * 100) if total > 0 else 0
    return {
        "completed": completed,
        "total": total,
        "readiness_pct": readiness_pct,
        "unlocked_skill_ids": sorted(unlocked_skills),
    }
