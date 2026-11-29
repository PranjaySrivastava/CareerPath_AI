# PRD: CareerPath AI

Version 1.0 | 29 Nov 2026 | Hackathon MVP (build window 11:30 AM to 8:30 PM IST)

## 1. Problem

Students know they want a career but not where they stand, what skills they lack, or what to do next. Generic platforms show course catalogues or unverified claims, not a plan built around their own work and time.

## 2. Target user

A student (undergraduate or early career) who wants to move toward a tech role and has limited time, around 5 to 10 hours per week.

## 3. Goals

- G1: Recommend 3 suitable career paths from the student's interests and strengths.
- G2: Assess current skills from a checklist and optional pasted evidence.
- G3: Show skill gaps in both directions: missing skills and listed but unused skills.
- G4: Generate a phased roadmap from goal, hours per week, and weeks.
- G5: Give one practical project per phase.
- G6: Track progress and show a readiness percentage.

**Non-goals for the MVP:** user accounts, live job-board data, certification, payments, hosted deployment (optional), opportunity listings (feature 7).

## 4. Success criteria (hackathon)

- A judge can run the app from a fresh clone using the README in under 5 minutes.
- The full flow (intake, gaps, roadmap, progress tick) runs end to end with no network, using the saved demo profiles.
- Every gap shown has a visible reason (a checklist answer or a quoted snippet).
- The roadmap total hours match the student's hours per week times weeks.

## 5. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR1 | Chat-style intake asks about interests, strengths, and goal, and returns top 3 roles from the curated role list | Must |
| FR2 | Skill checklist for the selected role; each skill rated 0 to 3 | Must |
| FR3 | Paste resume or README text; Haiku extracts skills as JSON; each extracted skill keeps its quoted snippet | Should |
| FR4 | If extraction fails or the API is unavailable, fall back to the checklist with a visible notice | Must |
| FR5 | Gap view: missing skills (target minus current) and over-listed skills (claimed but unused in evidence) | Must |
| FR6 | Roadmap: inputs are goal, hours per week, weeks; outputs are phases with timeline, learning focus, activity, project, and hours budget | Must |
| FR7 | Each phase lists one project with a short spec and a done checkbox | Must |
| FR8 | Progress: checkboxes saved to a local JSON file; readiness = done projects divided by total | Must |
| FR9 | Export and import the profile and progress as JSON | Should |
| FR10 | Three saved demo profiles loadable with one click | Must |
| FR11 | Opportunities list (feature 7) | Could |

## 6. Non-functional requirements

- **Reliability:** Demo path must work offline. All LLM output is schema-checked before display.
- **Privacy:** No personal data is sent to free-tier model endpoints. The API key is read from an environment variable and never committed.
- **Transparency:** Every AI-generated item is labelled as AI-generated. The app states what it cannot prove.
- **Performance:** Each screen responds in under 3 seconds with cached data; LLM calls are capped at 20 per session.
- **Accessibility:** Readable at a laptop width; no information relies on colour alone.

## 7. Data and sources

- Role catalogue: 4 to 5 roles, each with a skill list, in `data/roles.json`. Source: O*NET 31.0 Database (USDOL/ETA, CC BY 4.0). Credit shown in the app footer and README.
- Demo profiles: 3 synthetic student profiles in `data/demo/`.

## 8. Scope and priority cuts

1. Drop FR11 (opportunities).
2. Reduce roles to 3.
3. Replace FR3 with the checklist only.
4. Never cut FR5, FR6, FR8, or FR10.

## 9. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| API failure or rate limit during demo | Broken demo | Cached outputs, checklist fallback, backup recording |
| Scope overrun | Unfinished flow | Freeze at 18:00; cut list in section 8 |
| Overclaiming accuracy | Judge distrust | Limits section in README; "what this cannot prove" in UI |
| Rules breach (pre-event code) | Disqualification | Start code at 11:30 unless rules allow otherwise |

## 10. Milestones

| Time (IST) | Milestone |
|---|---|
| 12:30 | Gap engine and roadmap scheduler pass tests |
| 15:30 | Intake, extraction, and gaps work in UI |
| 18:00 | Freeze: end-to-end on three demo profiles |
| 19:50 | Repo public, video linked, submitted |
