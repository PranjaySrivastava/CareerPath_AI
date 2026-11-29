"""Deterministic 3-week phased roadmap scheduler."""

from __future__ import annotations

import math
from typing import Any


def _format_timeline(start_week: int, end_week: int) -> str:
    if start_week == end_week:
        return f"Week {start_week}"
    return f"Weeks {start_week}–{end_week}"


def build_roadmap(
    role: dict[str, Any],
    missing_skills: list[dict[str, Any]],
    hours_per_week: int,
    weeks: int,
) -> dict[str, Any]:
    """Generate 3-week phase blocks matching the exact hours_per_week * weeks budget.

    Rules (per TRD.md):
    - Phase length = 3 weeks; num_phases = ceil(weeks / 3); last phase gets remainder.
    - Assign missing skills in priority order, 2 skills per phase (wrapping if needed).
      If no skills are missing, cycle through the role's highest-weight skills for mastery.
    - Each phase: hours_budget = hours_per_week * weeks_in_phase.
    - Invariant: sum(phase.hours_budget) == hours_per_week * weeks.
    """
    safe_hours = max(1, int(hours_per_week))
    safe_weeks = max(1, int(weeks))
    num_phases = math.ceil(safe_weeks / 3)

    skill_pool = list(missing_skills)
    if not skill_pool:
        skill_pool = sorted(
            [
                {
                    "skill_id": s["id"],
                    "name": s["name"],
                    "weight": s.get("weight", 1),
                    "activity": s.get("activity", f"Deepen applied mastery in {s['name']}."),
                }
                for s in role.get("skills", [])
            ],
            key=lambda s: s["weight"],
            reverse=True,
        )

    projects = list(role.get("projects", []))
    phases: list[dict[str, Any]] = []
    skill_cursor = 0
    week_cursor = 1

    for idx in range(num_phases):
        remaining_weeks = safe_weeks - (idx * 3)
        weeks_in_phase = min(3, remaining_weeks)
        start_week = week_cursor
        end_week = week_cursor + weeks_in_phase - 1
        week_cursor = end_week + 1

        phase_skills: list[dict[str, Any]] = []
        if skill_pool:
            count_for_phase = min(2, len(skill_pool))
            for _ in range(count_for_phase):
                phase_skills.append(skill_pool[skill_cursor % len(skill_pool)])
                skill_cursor += 1

        if projects:
            base_project = projects[idx % len(projects)]
            project_id = base_project["id"] if idx < len(projects) else f"{base_project['id']}_ext_{idx + 1}"
            project_obj = {
                "id": project_id,
                "base_id": base_project["id"],
                "title": base_project["title"],
                "spec": base_project["spec"],
                "deliverable": base_project.get("deliverable", ""),
                "skills_covered": base_project.get("skills_covered", []),
            }
        else:
            project_obj = {
                "id": f"{role['id']}_phase_{idx + 1}",
                "base_id": f"{role['id']}_phase_{idx + 1}",
                "title": f"Phase {idx + 1} Applied Mini-Project",
                "spec": "Build and document a small portfolio artifact applying this phase's skills.",
                "deliverable": "Public GitHub repository with README.",
                "skills_covered": [s["skill_id"] for s in phase_skills],
            }

        learning_focus = " & ".join(s["name"] for s in phase_skills) if phase_skills else role["title"]
        activities = [s.get("activity", f"Practise {s['name']}.") for s in phase_skills]
        suggested_activity = " ".join(activities) if activities else "Complete guided practice exercises."
        hours_budget = safe_hours * weeks_in_phase

        phases.append(
            {
                "phase_number": idx + 1,
                "timeline": _format_timeline(start_week, end_week),
                "start_week": start_week,
                "end_week": end_week,
                "weeks_in_phase": weeks_in_phase,
                "hours_budget": hours_budget,
                "learning_focus": learning_focus,
                "focus_skill_ids": [s["skill_id"] for s in phase_skills],
                "suggested_activity": suggested_activity,
                "project": project_obj,
                "rationale": (
                    f"Prioritizes {learning_focus} within your {hours_budget}-hour block "
                    f"before advancing to the next milestone."
                ),
            }
        )

    total_hours = sum(p["hours_budget"] for p in phases)
    return {
        "role_id": role["id"],
        "role_title": role["title"],
        "hours_per_week": safe_hours,
        "weeks": safe_weeks,
        "total_hours": total_hours,
        "phases": phases,
    }
