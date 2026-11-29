"""OpenRouter free-tier LLM client, prompt constants, retries, and safe fallbacks."""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

from core.evidence import parse_json_payload, validate_extracted_skills

load_dotenv()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_PRIMARY_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
FALLBACK_MODELS = [
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "nvidia/nemotron-3.5-lightning:free",
    "google/gemma-4-26b-a4b-it:free",
    "google/gemma-4-31b-it:free",
]
MAX_SESSION_LLM_CALLS = 20
REQUEST_TIMEOUT_SECONDS = 15.0

INTAKE_WORDING_PROMPT = (
    "You are a concise career advisor. Given a student's interests, strengths, and 3 pre-ranked "
    "technology roles, write one clear, encouraging sentence per role explaining why it fits them.\n"
    "Return ONLY valid JSON as an object mapping role_id to a single sentence string.\n"
    "Do not invent skills the student did not mention."
)

EVIDENCE_EXTRACT_PROMPT = (
    "You are a strict skill-evidence extractor. Given a target role's allowed skill_ids and a student's "
    "pasted resume or project text, extract ONLY skills clearly supported by the text.\n"
    "Return ONLY a JSON array of objects with exact keys: "
    '[{"skill_id": "<allowed_id>", "level": <int 1..3>, "snippet": "<exact verbatim substring from text>"}].\n'
    "Rules:\n"
    "- skill_id MUST be one of the provided allowed skill_ids.\n"
    "- level: 1 = basics/exposure, 2 = working/built project, 3 = strong/production-grade.\n"
    "- snippet MUST be copied verbatim word-for-word from the student's text.\n"
    "- If a skill is not supported by the text, omit it. Return [] if none match."
)

ROADMAP_RATIONALE_PROMPT = (
    "You are a curriculum planner. Given structured roadmap phases (timeline, learning_focus, hours_budget), "
    "write a crisp one-sentence rationale per phase explaining why those skills come in that sequence.\n"
    "Return ONLY valid JSON mapping phase_number as a string (e.g. \"1\") to one sentence."
)

INTERVIEW_PROBE_PROMPT = (
    "You are a supportive technical mentor evaluating a student's short answer to a readiness question.\n"
    "Compare their answer against the reference concept.\n"
    "Return ONLY valid JSON with keys: "
    '{"verdict": "Strong" | "Partial" | "Needs Review", "feedback": "<2 concise sentences>", "next_tip": "<1 actionable tip>"}.'
)


def is_demo_mode() -> bool:
    return os.getenv("DEMO_MODE", "0").strip() == "1"


def get_api_key() -> str:
    raw = os.getenv("OPENROUTER_API_KEY", "").strip().strip('"').strip("'").strip()
    if raw.lower().startswith("bearer "):
        raw = raw[7:].strip().strip('"').strip("'")
    if not raw or (raw.startswith("<") and raw.endswith(">")):
        return ""
    return raw


def get_model_chain() -> list[str]:
    primary = os.getenv("OPENROUTER_MODEL", DEFAULT_PRIMARY_MODEL).strip() or DEFAULT_PRIMARY_MODEL
    chain = [primary]
    for model_id in FALLBACK_MODELS:
        if model_id not in chain:
            chain.append(model_id)
    return chain


def is_ai_available(calls_used: int = 0) -> tuple[bool, str | None]:
    """Check whether live OpenRouter calls are permitted in the current session."""
    if is_demo_mode():
        return False, "DEMO_MODE=1 is active. Using offline rule-based engine."
    if not get_api_key():
        return False, "AI features are off (no OPENROUTER_API_KEY set). Manual checklist still works."
    if calls_used >= MAX_SESSION_LLM_CALLS:
        return False, "AI limit reached for this session (20 calls). You can keep using the checklist."
    return True, None


def _make_client(api_key: str) -> OpenAI:
    return OpenAI(
        base_url=OPENROUTER_BASE_URL,
        api_key=api_key,
        timeout=REQUEST_TIMEOUT_SECONDS,
        default_headers={
            "HTTP-Referer": os.getenv("APP_URL", "https://github.com/PranjaySrivastava/CareerPath_AI"),
            "X-Title": "CareerPath AI",
        },
    )


def _call_openrouter_with_fallback(
    system_prompt: str,
    user_payload: str,
    max_tokens: int,
    temperature: float,
    calls_used: int,
    client_factory: Any = _make_client,
) -> tuple[str | None, str | None, int, str | None]:
    """Call OpenRouter primary model with one retry on fallback model.

    Returns (response_text, model_used, updated_calls_used, error_notice).
    """
    available, reason = is_ai_available(calls_used)
    if not available:
        return None, None, calls_used, reason

    api_key = get_api_key()
    models = get_model_chain()
    attempts = models[:3]  # primary + provider-diverse fallbacks on 429/error
    client = client_factory(api_key)
    last_error = ""

    for model_id in attempts:
        if calls_used >= MAX_SESSION_LLM_CALLS:
            return None, None, calls_used, "AI limit reached for this session."
        try:
            calls_used += 1
            resp = client.chat.completions.create(
                model=model_id,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_payload},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
            )
            content = resp.choices[0].message.content if resp.choices else None
            if content and content.strip():
                return content.strip(), model_id, calls_used, None
            last_error = f"Empty response from {model_id}"
        except Exception as exc:
            last_error = str(exc)

    return None, None, calls_used, f"OpenRouter unavailable ({last_error[:80]}). Using deterministic fallback."


def enhance_role_reasons(
    ranked_roles: list[dict[str, Any]],
    interests: list[str],
    strengths_text: str,
    calls_used: int = 0,
    client_factory: Any = _make_client,
) -> dict[str, Any]:
    """Optionally polish one-line reasons for top-3 rule-ranked roles via OpenRouter."""
    payload = json.dumps(
        {
            "interests": interests,
            "strengths": strengths_text,
            "roles": [{"role_id": r["role_id"], "title": r["title"]} for r in ranked_roles],
        },
        ensure_ascii=False,
    )
    raw, model_used, calls_used, notice = _call_openrouter_with_fallback(
        system_prompt=INTAKE_WORDING_PROMPT,
        user_payload=payload,
        max_tokens=400,
        temperature=0.4,
        calls_used=calls_used,
        client_factory=client_factory,
    )
    if raw:
        try:
            parsed = parse_json_payload(raw)
            if isinstance(parsed, dict):
                updated = []
                for item in ranked_roles:
                    new_item = dict(item)
                    ai_reason = parsed.get(item["role_id"])
                    if isinstance(ai_reason, str) and ai_reason.strip():
                        new_item["reason"] = ai_reason.strip()
                    updated.append(new_item)
                return {
                    "roles": updated,
                    "used_ai": True,
                    "model_used": model_used,
                    "calls_used": calls_used,
                    "notice": None,
                }
        except Exception:
            notice = "Could not parse AI wording; showing rule-based reasons."

    return {
        "roles": ranked_roles,
        "used_ai": False,
        "model_used": None,
        "calls_used": calls_used,
        "notice": notice,
    }


def extract_skill_evidence(
    role: dict[str, Any],
    pasted_text: str,
    calls_used: int = 0,
    client_factory: Any = _make_client,
) -> dict[str, Any]:
    """Extract and strictly validate skill evidence snippets from pasted text."""
    cleaned = pasted_text.strip()
    if not cleaned:
        return {
            "extracted": [],
            "dropped_count": 0,
            "used_ai": False,
            "model_used": None,
            "calls_used": calls_used,
            "notice": "Paste resume, project, or README text first.",
        }

    skill_spec = [{"skill_id": s["id"], "name": s["name"]} for s in role.get("skills", [])]
    payload = json.dumps(
        {"role_title": role["title"], "allowed_skills": skill_spec, "student_text": cleaned},
        ensure_ascii=False,
    )
    raw, model_used, calls_used, notice = _call_openrouter_with_fallback(
        system_prompt=EVIDENCE_EXTRACT_PROMPT,
        user_payload=payload,
        max_tokens=800,
        temperature=0.0,
        calls_used=calls_used,
        client_factory=client_factory,
    )

    if not raw:
        return {
            "extracted": [],
            "dropped_count": 0,
            "used_ai": False,
            "model_used": None,
            "calls_used": calls_used,
            "notice": notice or "Could not read the text. Use the checklist or try a shorter paste.",
        }

    valid, dropped = validate_extracted_skills(raw, role, cleaned)
    if not valid and dropped > 0:
        return {
            "extracted": [],
            "dropped_count": dropped,
            "used_ai": True,
            "model_used": model_used,
            "calls_used": calls_used,
            "notice": "Could not verify verbatim snippets from the text. Use the checklist or try a clearer paste.",
        }

    notice = None
    if not valid:
        notice = (
            f"No skills matching {role['title']} were found in that text. "
            "Paste projects relevant to this role or click 'Insert sample text'."
        )

    return {
        "extracted": valid,
        "dropped_count": dropped,
        "used_ai": True,
        "model_used": model_used,
        "calls_used": calls_used,
        "notice": notice,
    }


def generate_roadmap_rationales(
    phases: list[dict[str, Any]],
    calls_used: int = 0,
    client_factory: Any = _make_client,
) -> dict[str, Any]:
    """Generate one-sentence AI rationales per roadmap phase (no personal text sent)."""
    phase_summary = [
        {
            "phase_number": p["phase_number"],
            "timeline": p["timeline"],
            "learning_focus": p["learning_focus"],
            "hours_budget": p["hours_budget"],
        }
        for p in phases
    ]
    raw, model_used, calls_used, notice = _call_openrouter_with_fallback(
        system_prompt=ROADMAP_RATIONALE_PROMPT,
        user_payload=json.dumps({"phases": phase_summary}, ensure_ascii=False),
        max_tokens=300,
        temperature=0.4,
        calls_used=calls_used,
        client_factory=client_factory,
    )
    if raw:
        try:
            parsed = parse_json_payload(raw)
            if isinstance(parsed, dict):
                updated = []
                for p in phases:
                    new_p = dict(p)
                    ai_note = parsed.get(str(p["phase_number"]))
                    if isinstance(ai_note, str) and ai_note.strip():
                        new_p["rationale"] = ai_note.strip()
                    updated.append(new_p)
                return {
                    "phases": updated,
                    "used_ai": True,
                    "model_used": model_used,
                    "calls_used": calls_used,
                    "notice": None,
                }
        except Exception:
            notice = "AI rationale formatting failed; using template rationales."

    return {
        "phases": phases,
        "used_ai": False,
        "model_used": None,
        "calls_used": calls_used,
        "notice": notice,
    }


def evaluate_interview_probe(
    skill_name: str,
    question: str,
    reference_hint: str,
    student_answer: str,
    calls_used: int = 0,
    client_factory: Any = _make_client,
) -> dict[str, Any]:
    """Evaluate a student's readiness probe answer with OpenRouter + keyword fallback."""
    cleaned = student_answer.strip()
    if not cleaned:
        return {
            "verdict": "Needs Review",
            "feedback": "Enter a short 2–3 sentence answer before requesting feedback.",
            "next_tip": f"Key concept to cover: {reference_hint}",
            "used_ai": False,
            "model_used": None,
            "calls_used": calls_used,
        }

    payload = json.dumps(
        {
            "skill": skill_name,
            "question": question,
            "reference_concept": reference_hint,
            "student_answer": cleaned,
        },
        ensure_ascii=False,
    )
    raw, model_used, calls_used, _ = _call_openrouter_with_fallback(
        system_prompt=INTERVIEW_PROBE_PROMPT,
        user_payload=payload,
        max_tokens=300,
        temperature=0.2,
        calls_used=calls_used,
        client_factory=client_factory,
    )
    if raw:
        try:
            parsed = parse_json_payload(raw)
            if isinstance(parsed, dict) and parsed.get("feedback"):
                return {
                    "verdict": parsed.get("verdict", "Partial"),
                    "feedback": str(parsed.get("feedback", "")).strip(),
                    "next_tip": str(parsed.get("next_tip", reference_hint)).strip(),
                    "used_ai": True,
                    "model_used": model_used,
                    "calls_used": calls_used,
                }
        except Exception:
            pass

    # Deterministic fallback comparison against reference hint keywords
    ref_words = {w.strip(".,()/").lower() for w in reference_hint.split() if len(w) > 4}
    ans_words = {w.strip(".,()/").lower() for w in cleaned.split()}
    overlap = len(ref_words & ans_words)
    verdict = "Strong" if overlap >= 3 else ("Partial" if overlap >= 1 else "Needs Review")
    return {
        "verdict": verdict,
        "feedback": (
            f"Offline check matched {overlap} key concept term(s) for {skill_name}. "
            f"Reference benchmark: {reference_hint}"
        ),
        "next_tip": "Compare your explanation against the benchmark and practise explaining it aloud in 60 seconds.",
        "used_ai": False,
        "model_used": None,
        "calls_used": calls_used,
    }
