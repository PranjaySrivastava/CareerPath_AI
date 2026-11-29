# CareerPath AI: Hackathon Build Guide

UnsaidTalks AI-Powered Career Development Hackathon | Build window 11:30 AM to 8:30 PM IST | Prepared 29 Nov 2026

## 1. What the event requires

**Mission:** Build a platform with seven features (discover career paths, assess skills, identify skill gaps, AI roadmap, practical projects, track progress, prepare for opportunities) plus your own idea.

**Mandatory submission:**

- Public GitHub repo. A private repo is disqualified.
- Screen recording of the working project, linked in README.md via a Google Drive link.
- Source code, setup instructions, tech stack, and a short explanation.
- Every AI tool, API, model, and third-party service clearly listed.
- Submit the repo link on Unstop, where you registered.

**Optional:** A live hosted link gives an edge, but is not required.

**Roadmap format expected:** Inputs are goal, current skills, hours per week, and weeks. Output is phases with a timeline, learning focus, and suggested activity.

## 2. What to build

**Working name:** CareerPath AI, a chat-driven career platform covering features 1 to 6, with an evidence-traced skill gap check as your own idea.

| # | Feature | MVP behaviour |
|---|---|---|
| 1 | Discover career paths | Short chat intake on interests and strengths, then top 3 roles from 4 to 5 curated roles |
| 2 | Assess skills | Skill checklist (level 0 to 3) plus optional pasted resume or README text |
| 3 | Identify skill gaps | Target role skills minus current skills, shown as missing and over-listed |
| 4 | AI roadmap | Phased plan built from goal, hours per week, and weeks, in the slide 3 format |
| 5 | Practical projects | One project per phase, with a short spec and a done checkbox |
| 6 | Track progress | Checkboxes saved to a local JSON file, with a readiness percentage |
| 7 | Prepare for opportunities | Skip unless time is left |
| + | Your idea | Each skill claim linked to a quoted snippet from the student's own work |

**Architecture rule:** Python handles the gap calculation and phase scheduling. Claude Haiku 5.5 only extracts skills from pasted text and writes wording, returning JSON that is validated before display. If the API fails, the checklist path still works.

**Data:** Hand-curate 4 to 5 roles with skill lists in a JSON file, citing O*NET 31.0 (CC BY 4.0) as the source.

**Roadmap logic:** Split the total weeks into blocks of about 3 weeks. Give each block the highest-priority gap skills, one suggested activity, one project milestone, and an hours budget (hours per week times weeks in the block).

## 3. Build timeline (IST)

| Time | Work | Done when |
|---|---|---|
| 12:00 to 12:30 | Public repo, README skeleton, role data JSON | Repo runs an empty app |
| 12:30 to 14:00 | Gap engine and roadmap scheduler, with tests | Sample profile gives correct gaps and phases |
| 14:00 to 15:30 | Haiku extraction with schema check, plus manual fallback | Pasted text yields validated skills |
| 15:30 to 17:00 | Streamlit UI: intake, results, roadmap | Happy path works end to end |
| 17:00 to 18:00 | Progress tracking and three saved demo profiles | Demo runs with no network |
| 18:00 | **Freeze.** Cut anything that fails | |
| 18:00 to 18:45 | Record the 2 to 3 minute demo, upload to Drive, set "anyone with link" | Link opens when logged out |
| 18:45 to 19:30 | README | Complete |
| 19:30 to 19:50 | Clean-clone test, remove any keys, confirm repo is public | Fresh clone runs |
| 19:50 | Submit on Unstop | Submitted with buffer before 20:30 |

## 4. Demo script (2 to 3 minutes)

- 0:00 to 0:20: One specific student problem and one stat.
- 0:20 to 0:40: What the product does, not how it works.
- 0:40 to 2:30: Live flow: intake, then gaps with evidence, then roadmap, then tick off one project.
- Never open the editor or terminal on screen. Demo only the running app.

## 5. README checklist

- Problem statement with a named user and their current workaround
- Mapping table from the seven mission features to what you built
- Drive link to the screen recording, near the top
- Tech stack and every AI tool, API and model used (for example Claude Haiku 5.5)
- AI disclosure: which code was generated and which was written by hand
- Data credits: O*NET 31.0, USDOL/ETA, CC BY 4.0
- Setup steps, with the API key set as an environment variable
- Known limits: what the tool cannot prove, the number of roles, sample data
- Prior art: how this differs from existing tools

## 6. Security and rules

- Keep the API key in an environment variable. Add `.env` to `.gitignore`.
- Use only work you have the right to share.
- Do not use personal CVs on free tiers that use data for training. Use synthetic or consented samples.

## 7. Scope cuts, in order

1. Drop feature 7 (opportunities).
2. Reduce roles to 3.
3. Replace Haiku extraction with the manual checklist.
4. Never cut the gap calculation, the roadmap, or the demo recording.
