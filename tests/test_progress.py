"""Unit tests for progress and readiness calculation."""

from core.progress import calculate_readiness
from core.roadmap import build_roadmap
from core.roles import get_role


def test_readiness_percentage_and_unlocked_skills():
    role = get_role("full_stack_developer")
    assert role is not None
    roadmap = build_roadmap(role, [], hours_per_week=10, weeks=12)
    phases = roadmap["phases"]
    assert len(phases) == 4

    r0 = calculate_readiness(phases, {})
    assert r0["readiness_pct"] == 0
    assert r0["completed"] == 0

    r1 = calculate_readiness(phases, {"fs_p1": True})
    assert r1["readiness_pct"] == 25
    assert r1["completed"] == 1
    assert "html_css_js" in r1["unlocked_skill_ids"]

    r_all = calculate_readiness(phases, {"fs_p1": True, "fs_p2": True, "fs_p3": True, "fs_p4": True})
    assert r_all["readiness_pct"] == 100
    assert r_all["completed"] == 4
