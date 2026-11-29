"""Unit tests for rule-based role ranking, demo profiles, and corrupt JSON handling."""

from pathlib import Path

from core.roles import rank_roles_by_rules
from core.storage import export_bundle, import_bundle, load_demo_profiles, read_json_safe


def test_rank_roles_by_rules_returns_top_3_relevant():
    ranked = rank_roles_by_rules(
        interests=["data", "problem solving"],
        strengths_text="Python and basic mathematics",
    )
    assert len(ranked) == 3
    top_ids = [r["role_id"] for r in ranked]
    assert "ai_ml_engineer" in top_ids[:2]


def test_demo_profiles_load_cleanly():
    demos = load_demo_profiles()
    assert len(demos) == 3
    ids = {d["id"] for d in demos}
    assert ids == {"asha_aiml", "rohan_fullstack", "meera_data"}


def test_corrupt_json_is_backed_up_to_bak(tmp_path: Path):
    corrupt_file = tmp_path / "progress.json"
    corrupt_file.write_text("{bad json", encoding="utf-8")

    data, warning = read_json_safe(corrupt_file, {"projects": {}})
    assert data == {"projects": {}}
    assert warning is not None
    assert (tmp_path / "progress.json.bak").exists()


def test_export_and_import_bundle_roundtrip():
    profile = {"goal_role": "ai_ml_engineer", "skills": {"python": 2}}
    progress = {"goal_role": "ai_ml_engineer", "projects": {"aiml_p1": True}}
    raw = export_bundle(profile, progress)
    p_out, prog_out = import_bundle(raw)
    assert p_out == profile
    assert prog_out == progress
