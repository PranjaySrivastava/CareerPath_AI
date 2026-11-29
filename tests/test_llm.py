"""Unit tests for OpenRouter LLM wrapper, retries, fallback rotation, and DEMO_MODE."""

import json
from types import SimpleNamespace

from core import llm
from core.roles import get_role


def test_demo_mode_disables_network_calls(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-placeholder-key")
    role = get_role("ai_ml_engineer")
    assert role is not None

    res = llm.extract_skill_evidence(role, "Built a Python scraper using pandas.")
    assert res["used_ai"] is False
    assert "DEMO_MODE=1" in (res["notice"] or "")


def test_retry_on_fallback_model_and_validate_snippet(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "0")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-placeholder-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "google/gemma-4-26b-a4b-it:free")

    calls = []

    class FakeCompletions:
        def create(self, model, messages, max_tokens, temperature):
            calls.append(model)
            if len(calls) == 1:
                raise RuntimeError("429 rate limited")
            payload = json.dumps(
                [{"skill_id": "python", "level": 2, "snippet": "Built a Python scraper using pandas."}]
            )
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=payload))])

    fake_client_factory = lambda api_key: SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))

    role = get_role("ai_ml_engineer")
    assert role is not None
    res = llm.extract_skill_evidence(
        role,
        "Built a Python scraper using pandas.",
        calls_used=0,
        client_factory=fake_client_factory,
    )
    assert calls == ["google/gemma-4-26b-a4b-it:free", "nvidia/nemotron-3-ultra-550b-a55b:free"]
    assert res["used_ai"] is True
    assert res["model_used"] == "nvidia/nemotron-3-ultra-550b-a55b:free"
    assert res["calls_used"] == 2
    assert len(res["extracted"]) == 1
    assert res["extracted"][0]["skill_id"] == "python"
