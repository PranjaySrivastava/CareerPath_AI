"""End-to-end Streamlit UI smoke tests running offline without an API key."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_app_boots_and_loads_demo_profile_offline(monkeypatch, tmp_path):
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr("core.storage.USER_DIR", tmp_path)

    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception
    assert at.session_state["screen"] == "S1"

    # Click "Load demo profile ->" on Home
    load_btns = [b for b in at.button if "Load demo profile" in b.label]
    assert len(load_btns) == 1
    load_btns[0].click().run()
    assert not at.exception
    assert at.session_state["screen"] == "S5"

    # Navigate to Roadmap S6
    next_roadmap = [b for b in at.button if "Build my roadmap" in b.label]
    assert len(next_roadmap) == 1
    next_roadmap[0].click().run()
    assert not at.exception
    assert at.session_state["screen"] == "S6"

    # Navigate to Progress S7
    next_prog = [b for b in at.button if "Track my progress" in b.label]
    assert len(next_prog) == 1
    next_prog[0].click().run()
    assert not at.exception
    assert at.session_state["screen"] == "S7"

    # Tick first project checkbox and verify no error
    assert len(at.checkbox) >= 1
    at.checkbox[0].check().run()
    assert not at.exception


def test_discovery_intake_to_skill_check_offline(monkeypatch, tmp_path):
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr("core.storage.USER_DIR", tmp_path)

    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()

    start_btns = [b for b in at.button if "Start discovery" in b.label]
    start_btns[0].click().run()
    assert not at.exception
    assert at.session_state["screen"] == "S2"

    show_btns = [b for b in at.button if "Show my top 3 roles" in b.label]
    show_btns[0].click().run()
    assert not at.exception
    assert at.session_state["screen"] == "S3"
    assert len(at.session_state["ranked_roles"]) == 3

    choose_btns = [b for b in at.button if b.label.startswith("Choose ")]
    choose_btns[0].click().run()
    assert not at.exception
    assert at.session_state["screen"] == "S4"

