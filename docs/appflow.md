# appflow.md: CareerPath AI screen and user flow

Version 1.0 | Companion to PRD.md and TRD.md

## 1. Screen map

```mermaid
flowchart TD
    A[Home] --> B[Discover: intake chat]
    B --> C[Top 3 role cards]
    C -->|pick a role| D[Skill check]
    D --> E{Paste evidence?}
    E -->|yes| F[Extract skills with AI]
    E -->|no| G[Use checklist]
    F -->|success| H[Gap view]
    F -->|fail| I[Notice: checklist fallback] --> G
    G --> H
    H --> J[Roadmap: hours and weeks]
    J --> K[Phases with projects]
    K --> L[Progress dashboard]
    L -->|tick project| L
    L -->|export| M[Download profile.json]
    A -->|load demo profile| H
```

## 2. Screens

### S1: Home
- Title, one-line promise, three buttons: "Start discovery", "Load demo profile", "Import profile".
- Footer: O*NET credit and link to AI disclosure in README.

### S2: Discover (intake)
- Chat-style prompts, one question at a time:
  1. Which of these would help you most? (multi-select: discover roles, assess skills, find gaps, roadmap, projects, track progress)
  2. What do you enjoy? (multi-select: data, building apps, design, problem solving, writing, numbers)
  3. What are you good at today? (free text, optional)
- Button: "Show my top 3 roles".
- Empty state: if no selection, show a hint, not an error.

### S3: Top 3 roles
- Three cards: role title, one-line reason, skill count.
- Each card: "Choose this role" button.
- Small label: "Ranked with AI wording; the ranking uses rules" (when AI is on), or "Ranked by rules" (when off).

### S4: Skill check
- Left: checklist. Each skill has a 0 to 3 selector with labels: none, basics, working, strong.
- Right (expandable): "Add evidence" text area with an "Extract skills" button.
- Extraction result: list of detected skills, each with the quoted snippet and an accept or reject toggle.
- Notice area: shows fallback messages in plain words.
- Button: "See my gaps".

### S5: Gap view
- Two columns:
  - **Missing skills** (sorted by gap size), each with a reason, for example "Your level: 1 of 3 needed".
  - **Claimed but not evidenced** (over-listed), each with "Add evidence or lower your level".
- Readiness preview (before roadmap).
- Button: "Build my roadmap".
- Footer note: what this cannot prove.

### S6: Roadmap
- Inputs: hours per week (slider 2 to 30), weeks (slider 4 to 24).
- Output table in the slide 3 format:

| Timeline | Learning focus | Suggested activity | Project | Hours |
|---|---|---|---|---|

- Summary line: "Total: X hours over Y weeks."
- Button: "Track my progress".
- Each phase shows the AI rationale (one sentence) when AI is on.

### S7: Progress
- Readiness percentage (large number) and a bar.
- Project list with checkboxes; ticking one updates readiness immediately.
- Buttons: "Export profile and progress" (downloads JSON), "Import" (uploads JSON).
- Reset button with a confirmation.

## 3. Error and empty states

| Situation | What the user sees |
|---|---|
| No API key | Banner: "AI features are off. Checklist still works." |
| Extraction fails | Notice: "Could not read the text. Use the checklist or try a shorter paste." |
| No skills selected | Gap view says "Rate at least one skill to see gaps." |
| Corrupt import file | "This file could not be read. Check that it is a CareerPath AI export." |
| Daily AI cap reached (20 calls) | "AI limit reached for this session. You can keep using the checklist." |

## 4. Demo path (for the recording, under 3 minutes)

1. Home: click "Load demo profile" (0:00 to 0:15).
2. Gap view: point to a missing skill and its evidence (0:15 to 0:50).
3. Roadmap: change hours from 10 to 6 and show the table update (0:50 to 1:30).
4. Progress: tick one project and show readiness rise (1:30 to 2:00).
5. Close: show the README mapping table and the "what this cannot prove" note (2:00 to 2:30).

## 5. Navigation rules

- Sidebar holds the seven steps; locked steps are greyed out until their prerequisite is complete.
- Back buttons never lose data (state is kept in `st.session_state`).
- Changing the role resets the gap and roadmap, with a confirmation.
