# brain.md: project memory for CareerPath AI

Read this first in every session. It is the short, stable context for building this project. Update it when a decision changes.

## What we are building

CareerPath AI: a Streamlit app that helps a student pick a career path, see skill gaps (missing and over-listed), get a phased roadmap built around their hours per week, and track progress. Built for the UnsaidTalks AI-Powered Career Development Hackathon, due 29 Nov 2026, 8:30 PM IST.

## Non-negotiable rules

1. The repo must be **public** on GitHub.
2. Screen recording must be linked in README.md via **Google Drive**.
3. Every AI tool, API and model must be **listed** in the README (Claude Haiku 5.5, Anthropic API, and any other used).
4. Code starts at **11:30 AM IST** (event build window). Planning docs are fine earlier.
5. Never commit API keys. `.env` stays in `.gitignore`.
6. Use only data we are allowed to share. Credit O*NET 31.0 (CC BY 4.0).

## Architecture in one paragraph

Deterministic Python does the thinking that must be right: gap calculation, roadmap scheduling, readiness. Claude Haiku 5.5 only extracts skills from pasted text (returning validated JSON) and writes short wording. If the LLM fails, the manual checklist still works. The app keeps no database; state lives in `st.session_state` and exported JSON.

## Key decisions (do not re-debate during the build)

| Decision | Choice | Why |
|---|---|---|
| UI | Streamlit | Fastest for forms and tables |
| LLM | Claude Haiku 5.5 | Cheap, fast; AI is supporting, not the core |
| Data | Local JSON | No free-tier database pauses |
| Roles | 4 to 5 curated roles | Accuracy over breadth; time-boxed |
| Gap logic | Rules, not LLM | Judges can trace results |
| Roadmap phases | 3-week blocks | Matches the event's example format |
| Hosting | Local run required; hosting optional | Brief requires repo and video only |

## Conventions

- Python 3.11. Type hints on core functions.
- Core logic in `core/`, no Streamlit imports there (so tests run without a UI).
- All LLM output passes through `core/evidence.py` validation before display.
- Prompts are constants in `core/llm.py`.
- Demo data lives in `data/demo/`; user data is written to `data/user/` (git-ignored).
- Commit messages: short imperative summary, one line.

## Scope cut order (if behind schedule)

1. Opportunities feature (drop).
2. Reduce roles to 3.
3. Replace evidence extraction with checklist only.
4. Never cut: gap calculation, roadmap, progress tracking, demo profiles.

## Known limits (state these in README and UI)

- The tool cannot verify skills; evidence is a snippet from the student's own text.
- Role skills come from one occupational source and may not match a specific employer.
- Roadmap activities are templates plus short AI wording, not a validated curriculum.

## Current status

- [ ] Repo skeleton and role data
- [ ] Gap engine + tests
- [ ] Roadmap scheduler + tests
- [ ] Progress tracking
- [ ] Haiku extraction with fallback
- [ ] Streamlit UI
- [ ] Demo profiles
- [ ] Demo video (Drive link)
- [ ] README
- [ ] Clean-clone test and Unstop submission

Update the checklist as items complete.
