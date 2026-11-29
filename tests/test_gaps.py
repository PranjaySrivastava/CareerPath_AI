"""Unit tests for bidirectional skill gap analysis."""

from core.gaps import analyze_gaps
from core.roles import get_role


def test_missing_skills_sorted_by_gap_size_and_weight():
    role = get_role("ai_ml_engineer")
    assert role is not None
    # python (w=3, lvl=2 -> not missing), math_stats (w=3, lvl=1 -> gap=3),
    # data_analysis (w=2, lvl=0 -> gap=4), ml_basics (w=3, lvl=0 -> gap=6)
    skills = {"python": 2, "math_stats": 1, "data_analysis": 0, "ml_basics": 0, "deep_learning_llm": 1, "git": 2}
    evidence = [
        {"skill_id": "python", "snippet": "Built pandas CLI"},
        {"skill_id": "git", "snippet": "Pushed branches to GitHub"},
    ]

    result = analyze_gaps(role, skills, evidence)
    missing_ids = [item["skill_id"] for item in result["missing"]]
    assert missing_ids == ["ml_basics", "data_analysis", "math_stats", "deep_learning_llm"]
    assert result["missing"][0]["gap_size"] == 6
    assert result["over_listed"] == []
    assert len(result["verified"]) == 2


def test_over_listed_skills_flagged_when_no_evidence():
    role = get_role("full_stack_developer")
    assert role is not None
    skills = {"html_css_js": 3, "react_ui": 2, "backend_apis": 0}
    evidence = [{"skill_id": "html_css_js", "snippet": "Built responsive landing page"}]

    result = analyze_gaps(role, skills, evidence)
    over_ids = [item["skill_id"] for item in result["over_listed"]]
    assert over_ids == ["react_ui"]
    assert "Claimed, not evidenced" in result["over_listed"][0]["reason"]
