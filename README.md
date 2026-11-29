# CareerPath AI

> **From career confusion to an evidence-backed, time-budgeted development journey.**
> Built for the **UnsaidTalks AI-Powered Career Development Hackathon** (29 Nov 2026).

---

## Working Demo Video & Live App

- **Screen Recording (Google Drive):** [Watch CareerPath AI Demo Video](https://drive.google.com/file/d/1kLM0RO6zUQbra_IhDJtAV_VmjDDnLSQJ/view?usp=sharing) (`https://drive.google.com/file/d/1kLM0RO6zUQbra_IhDJtAV_VmjDDnLSQJ/view?usp=sharing`)
- **Live Hosted App (Streamlit Cloud):** [careerpath-unsaidtalks.streamlit.app](https://careerpath-unsaidtalks.streamlit.app/) (`https://careerpath-unsaidtalks.streamlit.app/`)

---

## 1. Problem Statement

Students like **Asha (2nd-year B.Tech CS)** or **Rohan (3rd-year B.Tech IT)** know they want a software or AI career, but rely on scattered YouTube playlists, generic 50-item roadmaps, and self-guessed resume bullet points. They cannot easily answer three questions:
1. **Where do I currently stand?** (especially which claimed skills lack real project proof)
2. **What skills am I missing for my target role?**
3. **What should I build next inside my actual 6–12 free hours per week?**

**CareerPath AI** replaces guesswork with a **deterministic skill-gap & 3-week roadmap engine** paired with **strictly validated OpenRouter AI skill-evidence extraction**.

---

## 2. Mission Feature Mapping

| Hackathon Mission Feature | How CareerPath AI Implements It |
| :--- | :--- |
| **1. Discover career paths** | 3-prompt chat-style intake (`S2`) -> rule-ranked top 3 roles (`S3`) from 5 O\*NET-sourced tech tracks with optional OpenRouter wording polish |
| **2. Assess their skills** | Interactive 0–3 skill checklist + AI resume/README extractor (`S4`) that requires an exact verbatim snippet from the student's text |
| **3. Identify skill gaps** | Bidirectional Gap View (`S5`) + SVG Skill Radar showing **Missing skills** (weighted priority) AND **Claimed, not evidenced** skills |
| **4. Get an AI roadmap** | Time-budgeted 3-week phase generator (`S6`) locked to `hours/week × weeks` with interactive sliders and optional AI phase rationales |
| **5. Find practical projects** | 1 concrete portfolio project per 3-week phase with spec, deliverable, and skills covered |
| **6. Track progress** | Live Career Readiness % bar, project checkboxes saved to local JSON, skill-unlock badges, and JSON Export/Import (`S7`) |
| **7. Prepare for opportunities** | Lightweight Technical Interview & Readiness Probe (`S7`) with OpenRouter AI feedback + offline benchmark check |
| **+ Your Idea (Differentiator)** | **Bidirectional Evidence-Traced Skill Gaps:** flags over-listed claims (rated 2–3/3 with zero project evidence) and drops any LLM output lacking a verbatim substring quote |

---

## 3. Architecture & Prior Art Differentiation

Unlike generic LLM wrappers that hallucinate roadmaps or invent resume skills:
- **Deterministic Math in `core/`:** Role scoring (`roles.py`), gap prioritization (`gaps.py`), 3-week phase scheduling (`roadmap.py`, guaranteed `sum(phase_hours) == hours_per_week × weeks`), and readiness % (`progress.py`) run in pure, unit-tested Python with zero UI or network dependencies.
- **Substring-Verified AI (`evidence.py`, `llm.py`):** OpenRouter LLM extraction runs at `temperature=0` and passes every item through schema + exact substring validation before the user accepts or rejects it.
- **Zero-Key Offline Resilience:** Works out-of-the-box with 3 one-click synthetic student profiles (`data/demo/`) even when no API key is present or `DEMO_MODE=1`.

---

## 4. Tech Stack & AI / API / Service Disclosure

### Frameworks & Libraries
- **Python 3.11+**
- **Streamlit** (`streamlit`) — 7-screen interactive UI and custom SVG Skill Radar
- **OpenAI Python SDK** (`openai`) — OpenAI-compatible client targeting OpenRouter (`https://openrouter.ai/api/v1`)
- **python-dotenv** (`python-dotenv`) — environment configuration
- **pytest** (`pytest`) — automated unit and Streamlit `AppTest` verification

### AI Tools, APIs & Models Used
- **API Provider:** [OpenRouter](https://openrouter.ai/) (`https://openrouter.ai/api/v1`) using free-tier (`:free`) endpoints:
  - **Primary:** `nvidia/nemotron-3-ultra-550b-a55b:free`
  - **Fallback rotation (on rate limit / timeout):** `nvidia/nemotron-3.5-lightning:free`, `google/gemma-4-26b-a4b-it:free`, `google/gemma-4-31b-it:free`
- **Scoped AI Tasks (prompts defined as constants in `core/llm.py`):**
  1. `INTAKE_WORDING_PROMPT` — 1-sentence personalized fit reason for the 3 rule-ranked roles
  2. `EVIDENCE_EXTRACT_PROMPT` — strict JSON skill + verbatim snippet extraction from pasted resume/README text
  3. `ROADMAP_RATIONALE_PROMPT` — 1-sentence sequence rationale per phase (receives structured phase metadata only; no personal text sent)
  4. `INTERVIEW_PROBE_PROMPT` — concise 2-sentence feedback on the student's readiness probe answer
- **AI Development Disclosure:** Architecture, deterministic specs, and requirements were authored in `docs/` (`brain.md`, `PRD.md`, `TRD.md`, `appflow.md`); implementation, unit tests, and UI scaffolding were generated with AI coding assistance and verified via `pytest`.

### Data Credits
- **Role & Skill Taxonomy:** Curated 5-role subset derived from **O\*NET 31.0 Database (USDOL/ETA)**, licensed under **CC BY 4.0** (`https://www.onetcenter.org/database.html`).
- **Demo Profiles:** 3 synthetic student personas (`data/demo/*.json`); no real personal CVs are stored in the repository.

---

## 5. Setup & Run Instructions

### 1. Clone and install dependencies
```bash
git clone https://github.com/PranjaySrivastava/CareerPath_AI.git
cd CareerPath_AI
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment (optional for offline demo)
```bash
cp .env.example .env
# Edit .env and add your OpenRouter key:
# OPENROUTER_API_KEY=<your-openrouter-api-key>
# OPENROUTER_MODEL=nvidia/nemotron-3-ultra-550b-a55b:free
```
*No API key? Leave `.env` unset or set `DEMO_MODE=1`—the app automatically runs in offline rule-based mode and all 3 demo profiles work end-to-end.*

### 3. Run the app
```bash
streamlit run app.py
```

### 4. Run automated tests
```bash
python -m pytest -v
```

---

## 6. Known Limits (What This Tool Cannot Prove)

- **Self-reported & snippet-scoped:** Verbatim snippets prove a student wrote a phrase in pasted text, not production engineering proficiency or live coding speed.
- **Curated scope:** Covers 5 high-demand technology roles from one occupational reference source (O\*NET 31.0); individual employer hiring bars vary.
- **Guidance, not accredited curriculum:** Roadmap activities and projects are structured templates + short AI rationales intended to turn confusion into weekly action.
