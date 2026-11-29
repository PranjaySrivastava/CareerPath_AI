"""Unit tests for 3-week phased roadmap scheduler and H * W invariant."""

import pytest

from core.gaps import analyze_gaps
from core.roadmap import build_roadmap
from core.roles import get_role


@pytest.mark.parametrize("hours_per_week,weeks", [(10, 12), (6, 12), (8, 10), (15, 4), (5, 7), (12, 24)])
def test_roadmap_hours_budget_invariant(hours_per_week: int, weeks: int):
    role = get_role("ai_ml_engineer")
    assert role is not None
    gaps = analyze_gaps(role, {"python": 2, "math_stats": 1}, [])

    roadmap = build_roadmap(role, gaps["missing"], hours_per_week=hours_per_week, weeks=weeks)
    assert roadmap["total_hours"] == hours_per_week * weeks
    assert sum(p["hours_budget"] for p in roadmap["phases"]) == hours_per_week * weeks


def test_roadmap_phase_lengths_match_3_week_blocks():
    role = get_role("full_stack_developer")
    assert role is not None
    gaps = analyze_gaps(role, {"html_css_js": 2}, [])

    roadmap = build_roadmap(role, gaps["missing"], hours_per_week=10, weeks=10)
    phases = roadmap["phases"]
    assert len(phases) == 4
    assert [p["weeks_in_phase"] for p in phases] == [3, 3, 3, 1]
    assert [p["timeline"] for p in phases] == ["Weeks 1–3", "Weeks 4–6", "Weeks 7–9", "Week 10"]


def test_roadmap_handles_zero_missing_skills():
    role = get_role("data_scientist")
    assert role is not None
    roadmap = build_roadmap(role, [], hours_per_week=6, weeks=6)
    assert len(roadmap["phases"]) == 2
    assert roadmap["total_hours"] == 36
