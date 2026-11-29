# TRD: CareerPath AI

Version 1.0 | 29 Nov 2026 | Companion to PRD.md

## 1. Overview

A single Python Streamlit app. Deterministic logic (gap calculation, roadmap scheduling, progress) lives in plain Python modules and is tested. Free-tier LLMs via OpenRouter are used only for skill extraction from pasted text and for wording. All state is local.

## 2. Stack

| Layer | Choice | Reason |
|---|---|---|
| UI | Streamlit (Python 3.11+) | Fastest route to forms, tables, tabs |
| Logic | Plain Python 3.11 | Testable, no framework lock-in |
| LLM | Free models on OpenRouter via OpenAI-compatible API (`openai` Python SDK): primary `google/gemma-4-26b-a4b-it:free`, fallbacks `google/gemma-4-31b-it:free`, `nvidia/nemotron-3.5-lightning:free` | Zero cost, fast MoE inference, native structured output support, easily swappable via `OPENROUTER_MODEL` |
| Data | JSON files in `data/` | No database, no free-tier pauses |
| Tests | pytest | Gap and roadmap correctness |
| Video | OBS Studio (recording), Google Drive (hosting the file) | Free |

## 3. Repository layout

```
CareerPath-AI/
  app.py                  Streamlit entry point, page routing
  core/
    roles.py              load roles, list role options
    gaps.py               missing and over-listed skill calculation
    roadmap.py            phase scheduling from weeks and hours
    progress.py           done state, readiness percentage
    evidence.py           validate extracted skills, attach snippets
    llm.py                OpenRouter client, prompts, JSON parsing, retries
    storage.py            read and write profile.json and progress.json
  data/
    roles.json            4 to 5 roles with skills (O*NET 31.0 source)
    demo/*.json           3 synthetic profiles
  tests/
    test_gaps.py
    test_roadmap.py
    test_progress.py
    test_evidence.py
  README.md
  requirements.txt
  .gitignore              includes .env, data/user/
  .env.example            OPENROUTER_API_KEY=, OPENROUTER_MODEL=
```

## 4. Data model

**roles.json**

```json
{
  "roles": [
    {
      "id": "ai_ml_engineer",
      "title": "AI/ML Engineer",
      "source": "O*NET 31.0, CC BY 4.0",
      "skills": [
        {"id": "python", "name": "Python", "weight": 3},
        {"id": "math_stats", "name": "Mathematics and statistics", "weight": 3},
        {"id": "ml_basics", "name": "Machine learning fundamentals", "weight": 3},
        {"id": "data_analysis", "name": "Data analysis", "weight": 2},
        {"id": "git", "name": "Version control (Git)", "weight": 1}
      ]
    }
  ]
}
```

**profile.json** (session or exported)

```json
{
  "interests": ["data", "problem solving"],
  "goal_role": "ai_ml_engineer",
  "skills": {"python": 2, "math_stats": 1},
  "evidence": [
    {"skill_id": "python", "snippet": "Built a scraper with requests and pandas", "source": "pasted_readme"}
  ],
  "hours_per_week": 10,
  "weeks": 12
}
```

**progress.json**

```json
{
  "goal_role": "ai_ml_engineer",
  "projects": {"phase_1_project": true, "phase_2_project": false}
}
```

## 5. Core algorithms

**Gap calculation (`gaps.py`)**

- For each target skill, current level = profile level (0 to 3), default 0.
- Missing: target skill where current level < 2. Gap size = (2 minus current) times weight.
- Over-listed: a skill the student claims at level 2 or 3 with no evidence snippet. Flag as "claimed, not evidenced."
- Output sorted by gap size descending, ties broken by weight.

**Roadmap scheduling (`roadmap.py`)**

- Input: missing skills sorted by gap size, hours per week (H), weeks (W).
- Phase length = 3 weeks; number of phases = ceil(W / 3). Last phase takes the remaining weeks.
- Assign missing skills to phases in order, two skills per phase, wrapping if needed.
- Each phase: `hours_budget = H × weeks_in_phase`; `project` taken from the role's project list; `activity` from a template keyed by skill.
- Invariant: sum of hours budgets equals H × W. Test this.

**Readiness (`progress.py`)**

- readiness = completed projects divided by total projects, rounded to whole percent.

**Evidence extraction (`evidence.py`, `llm.py`)**

- Prompt sends the role's skill ids and the pasted text. Model returns JSON: `[{"skill_id": str, "level": int 0 to 3, "snippet": str}]`.
- Validate: skill_id must exist in the role; level must be 0 to 3; snippet must be a substring of the pasted text. Drop anything that fails.
- On failure (timeout, bad JSON, rate limit): retry once, then show the fallback notice and continue with the checklist.

## 6. LLM usage

| Call | Input | Output | Max tokens | Fallback |
|---|---|---|---|---|
| Intake to top 3 roles | Interests and strengths | Ranked role ids with one-line reason | 400 | Keyword score over role tags |
| Evidence extraction | Role skills and pasted text | JSON as in section 5 | 800 | Manual checklist |
| Roadmap wording | Phase data (no personal text) | One-sentence rationale per phase | 300 | Template text |

- Session cap: 20 LLM calls (counter in `st.session_state`).
- Prompts live in `core/llm.py` as constants, so they can be shown in the README.
- Temperature 0 for extraction; default for wording.

## 7. Configuration

- `OPENROUTER_API_KEY` from environment or `.env` (loaded with python-dotenv).
- `OPENROUTER_MODEL` (optional, defaults to `google/gemma-4-26b-a4b-it:free`); `llm.py` targets `https://openrouter.ai/api/v1` and rotates through fallback `:free` models (`google/gemma-4-31b-it:free`, `nvidia/nemotron-3.5-lightning:free`) if a free endpoint is rate-limited.
- `DEMO_MODE=1` forces cached responses and no network calls.

## 8. Error handling

| Condition | Behaviour |
|---|---|
| Missing API key | Disable AI features, show notice, checklist works |
| API error or timeout | Retry once, then fallback notice |
| Invalid JSON from model | Drop item, keep valid ones, show count dropped |
| Corrupt progress.json | Rename to `.bak`, start fresh, notify user |
| Unknown role id | Ignore and show role list |

## 9. Testing

- Unit tests for gaps, roadmap (hours invariant), progress, and evidence validation.
- Manual end-to-end check on the three demo profiles before freeze (18:00).
- Clean-clone check: `pip install -r requirements.txt` then `streamlit run app.py`, with no key set, must still run in DEMO_MODE.

## 10. Security and privacy

- No secrets in the repo. `.env` is git-ignored.
- Pasted text is sent only when the user clicks "Extract" and is not stored beyond session memory unless exported.
- Use synthetic or consented sample text in demos.

## 11. Dependencies (requirements.txt)

```
streamlit
openai
python-dotenv
pytest
```

## 12. Deployment

Local run is required. Hosting is optional; if done, use a platform with no sleep-on-idle for the demo window, and set the key as a platform secret.
