"""Unit tests for AI evidence validation and JSON payload extraction."""

from core.evidence import validate_extracted_skills
from core.roles import get_role


def test_validate_extracted_skills_keeps_only_verified_substrings():
    role = get_role("ai_ml_engineer")
    assert role is not None
    source_text = (
        "Built a Python CSV grade-tracker CLI using pandas and unit tests.\n"
        "Used Git to push weekly lab assignments."
    )
    raw = [
        {
            "skill_id": "python",
            "level": 2,
            "snippet": "Built a Python CSV grade-tracker CLI using pandas and unit tests.",
        },
        {
            "skill_id": "ml_basics",
            "level": 3,
            "snippet": "Trained a 10-layer neural network in PyTorch",  # hallucinated, not in source_text
        },
        {
            "skill_id": "unknown_skill",  # not in role
            "level": 2,
            "snippet": "Used Git to push weekly lab assignments.",
        },
        {
            "skill_id": "git",
            "level": 9,  # invalid level
            "snippet": "Used Git to push weekly lab assignments.",
        },
        {
            "skill_id": "data_analysis",
            "level": True,  # bool rejected
            "snippet": "Used Git to push weekly lab assignments.",
        },
    ]

    valid, dropped = validate_extracted_skills(raw, role, source_text)
    assert len(valid) == 1
    assert valid[0]["skill_id"] == "python"
    assert valid[0]["level"] == 2
    assert dropped == 4


def test_validate_extracted_skills_parses_fenced_json_string():
    role = get_role("data_scientist")
    assert role is not None
    source_text = "Wrote SQL window functions for retention analysis."
    raw_str = """```json
    [{"skill_id": "sql_analytics", "level": 2, "snippet": "Wrote SQL window functions for retention analysis."}]
    ```"""

    valid, dropped = validate_extracted_skills(raw_str, role, source_text)
    assert len(valid) == 1
    assert valid[0]["skill_id"] == "sql_analytics"
    assert dropped == 0
