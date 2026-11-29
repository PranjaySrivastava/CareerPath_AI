"""CareerPath AI — Streamlit application entry point and 7-screen workflow."""

from __future__ import annotations

import html
import math
import os
from typing import Any

import streamlit as st

from core.gaps import analyze_gaps
from core.llm import (
    MAX_SESSION_LLM_CALLS,
    enhance_role_reasons,
    evaluate_interview_probe,
    extract_skill_evidence,
    generate_roadmap_rationales,
    get_model_chain,
    is_ai_available,
)
from core.progress import calculate_readiness
from core.roadmap import build_roadmap
from core.roles import get_role, get_roles_metadata, load_roles, rank_roles_by_rules
from core.storage import (
    export_bundle,
    import_bundle,
    load_demo_profiles,
    load_user_state,
    save_user_state,
)

st.set_page_config(
    page_title="CareerPath AI — Evidence-Traced Career Companion",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

STEPS = [
    ("S1", "Home"),
    ("S2", "Discover"),
    ("S3", "Top 3 Roles"),
    ("S4", "Skill Check"),
    ("S5", "Gap View"),
    ("S6", "Roadmap"),
    ("S7", "Progress & Prep"),
]

GOAL_OPTIONS = [
    "discover roles",
    "assess skills",
    "find gaps",
    "roadmap",
    "projects",
    "track progress",
]

INTEREST_OPTIONS = [
    "data",
    "building apps",
    "design",
    "problem solving",
    "writing",
    "numbers",
]

LEVEL_LABELS = {
    0: "0 · None",
    1: "1 · Basics",
    2: "2 · Working",
    3: "3 · Strong",
}


def _inject_styles() -> None:
    st.markdown(
        """
        <style>
        .cp-card {
            background: #1E293B;
            border: 1px solid #334155;
            border-radius: 12px;
            padding: 1rem 1.2rem;
            margin-bottom: 0.75rem;
        }
        .cp-card-accent {
            background: linear-gradient(135deg, #1E293B 0%, #292524 100%);
            border: 1px solid #F59E0B;
            border-radius: 12px;
            padding: 1rem 1.2rem;
            margin-bottom: 0.75rem;
        }
        .cp-badge {
            display: inline-block;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            margin-right: 0.35rem;
        }
        .cp-badge-missing { background: #7F1D1D; color: #FECACA; border: 1px solid #EF4444; }
        .cp-badge-warn { background: #78350F; color: #FDE68A; border: 1px solid #F59E0B; }
        .cp-badge-ok { background: #064E3B; color: #A7F3D0; border: 1px solid #10B981; }
        .cp-badge-ai { background: #312E81; color: #C7D2FE; border: 1px solid #6366F1; }
        .cp-muted { color: #94A3B8; font-size: 0.88rem; }
        .cp-quote {
            border-left: 3px solid #F59E0B;
            padding: 0.35rem 0.75rem;
            margin: 0.35rem 0;
            background: #0F172A;
            border-radius: 0 6px 6px 0;
            font-size: 0.88rem;
            color: #E2E8F0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _init_session_state() -> None:
    if "initialized" in st.session_state:
        return

    saved_profile, saved_progress, warnings = load_user_state()
    st.session_state.initialized = True
    st.session_state.screen = "S1"
    st.session_state.llm_calls = 0
    st.session_state.storage_warnings = warnings
    st.session_state.profile = {
        "education": saved_profile.get("education", ""),
        "goals_selected": saved_profile.get("goals_selected", []),
        "interests": saved_profile.get("interests", []),
        "strengths_text": saved_profile.get("strengths_text", ""),
        "goal_role": saved_profile.get("goal_role", ""),
        "skills": saved_profile.get("skills", {}),
        "evidence": saved_profile.get("evidence", []),
        "sample_pasted_text": saved_profile.get("sample_pasted_text", ""),
        "hours_per_week": int(saved_profile.get("hours_per_week", 10)),
        "weeks": int(saved_profile.get("weeks", 12)),
    }
    st.session_state.progress = {
        "goal_role": saved_progress.get("goal_role", saved_profile.get("goal_role", "")),
        "projects": saved_progress.get("projects", {}),
    }
    st.session_state.ranked_roles = []
    st.session_state.ranking_used_ai = False
    st.session_state.ranking_model = None
    st.session_state.ranking_notice = None
    st.session_state.extracted_candidates = []
    st.session_state.extract_notice = None
    st.session_state.extract_dropped = 0
    st.session_state.extract_model = None
    for stale_key in [k for k in st.session_state if k.startswith("slider_")]:
        del st.session_state[stale_key]
    st.session_state.pasted_evidence_text = st.session_state.profile.get("sample_pasted_text", "")
    st.session_state.roadmap_rationales_cache = {}
    st.session_state.pending_role_switch = None
    st.session_state.pending_skill_updates = {}
    st.session_state.confirm_reset = False
    st.session_state.probe_results = {}


def _persist() -> None:
    save_user_state(st.session_state.profile, st.session_state.progress)


def _apply_loaded_profile(data: dict[str, Any], target_screen: str = "S5") -> None:
    role_id = data.get("goal_role", "")
    st.session_state.profile = {
        "education": data.get("education", ""),
        "goals_selected": list(data.get("goals_selected", [])),
        "interests": list(data.get("interests", [])),
        "strengths_text": data.get("strengths_text", ""),
        "goal_role": role_id,
        "skills": dict(data.get("skills", {})),
        "evidence": list(data.get("evidence", [])),
        "sample_pasted_text": data.get("sample_pasted_text", ""),
        "hours_per_week": int(data.get("hours_per_week", 10)),
        "weeks": int(data.get("weeks", 12)),
    }
    st.session_state.progress = {
        "goal_role": role_id,
        "projects": dict(data.get("projects_done", data.get("projects", {}))),
    }
    for stale_key in [k for k in st.session_state if k.startswith("slider_")]:
        del st.session_state[stale_key]
    st.session_state.pasted_evidence_text = st.session_state.profile.get("sample_pasted_text", "")
    st.session_state.pop("evidence_textarea", None)
    st.session_state.extracted_candidates = []
    st.session_state.extract_notice = None
    st.session_state.ranked_roles = rank_roles_by_rules(
        st.session_state.profile["interests"],
        st.session_state.profile["strengths_text"],
        st.session_state.profile["goals_selected"],
    )
    st.session_state.ranking_used_ai = False
    st.session_state.probe_results = {}
    st.session_state.screen = target_screen
    _persist()


def _render_skill_radar_svg(skill_matrix: list[dict[str, Any]]) -> str:
    """Render a crisp, dependency-free SVG Skill Radar comparing current vs target (level 2)."""
    n = len(skill_matrix)
    if n < 3:
        return ""
    size = 360
    cx, cy = size / 2, size / 2
    max_r = 112.0

    def pt(index: int, level: float) -> tuple[float, float]:
        angle = (-math.pi / 2) + (2 * math.pi * index / n)
        r = max_r * (level / 3.0)
        return cx + r * math.cos(angle), cy + r * math.sin(angle)

    rings = []
    for ring_lvl in (1, 2, 3):
        coords = " ".join(f"{pt(i, ring_lvl)[0]:.1f},{pt(i, ring_lvl)[1]:.1f}" for i in range(n))
        stroke = "#475569" if ring_lvl != 2 else "#F59E0B"
        dash = ' stroke-dasharray="4 3"' if ring_lvl == 2 else ""
        rings.append(
            f'<polygon points="{coords}" fill="none" stroke="{stroke}" stroke-width="1"{dash} opacity="0.65" />'
        )

    axes = []
    labels = []
    target_pts = []
    current_pts = []
    dots = []

    for i, item in enumerate(skill_matrix):
        x_end, y_end = pt(i, 3.0)
        axes.append(f'<line x1="{cx}" y1="{cy}" x2="{x_end:.1f}" y2="{y_end:.1f}" stroke="#334155" stroke-width="1" />')

        tx, ty = pt(i, float(item["target_level"]))
        target_pts.append(f"{tx:.1f},{ty:.1f}")

        cur_x, cur_y = pt(i, float(item["current_level"]))
        current_pts.append(f"{cur_x:.1f},{cur_y:.1f}")

        status = item["status"]
        dot_color = "#10B981" if status == "verified" else ("#F59E0B" if status == "un_evidenced" else "#EF4444")
        dots.append(f'<circle cx="{cur_x:.1f}" cy="{cur_y:.1f}" r="4.5" fill="{dot_color}" stroke="#0F172A" stroke-width="1.5" />')

        lx, ly = pt(i, 3.65)
        anchor = "middle"
        if lx < cx - 18:
            anchor = "end"
        elif lx > cx + 18:
            anchor = "start"
        short_name = html.escape(item["name"].split("&")[0].split("(")[0].strip()[:15])
        labels.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" fill="#CBD5E1" font-size="10.5" font-weight="600" '
            f'text-anchor="{anchor}" dominant-baseline="middle">{short_name}</text>'
        )

    svg = f"""
    <div style="display:flex;flex-direction:column;align-items:center;background:#1E293B;border:1px solid #334155;border-radius:12px;padding:0.75rem;">
      <svg viewBox="-55 -15 470 390" style="width:100%;max-width:420px;height:auto;">
        {''.join(rings)}
        {''.join(axes)}
        <polygon points="{' '.join(target_pts)}" fill="#F59E0B" fill-opacity="0.12" stroke="#F59E0B" stroke-width="1.5" stroke-dasharray="5 3" />
        <polygon points="{' '.join(current_pts)}" fill="#38BDF8" fill-opacity="0.28" stroke="#38BDF8" stroke-width="2.2" />
        {''.join(dots)}
        {''.join(labels)}
      </svg>
      <div style="font-size:0.78rem;color:#CBD5E1;margin-top:0.25rem;display:flex;gap:0.9rem;flex-wrap:wrap;justify-content:center;">
        <span><b style="color:#38BDF8;">━</b> Your Current Level</span>
        <span><b style="color:#F59E0B;">┄</b> Target Benchmark (2/3)</span>
        <span><b style="color:#10B981;">●</b> Verified</span>
        <span><b style="color:#F59E0B;">●</b> Claimed Only</span>
        <span><b style="color:#EF4444;">●</b> Missing Gap</span>
      </div>
    </div>
    """
    return svg


def _is_step_unlocked(code: str) -> bool:
    has_ranked = bool(st.session_state.ranked_roles)
    has_role = bool(st.session_state.profile.get("goal_role"))
    if code in ("S1", "S2"):
        return True
    if code == "S3":
        return has_ranked or has_role
    return has_role


def _render_sidebar() -> None:
    meta = get_roles_metadata()
    with st.sidebar:
        st.markdown("## 🧭 CareerPath AI")
        st.caption("Evidence-traced skill gaps & time-budgeted roadmaps")

        ai_ok, ai_msg = is_ai_available(st.session_state.llm_calls)
        if ai_ok:
            st.success(f"OpenRouter AI Ready · {st.session_state.llm_calls}/{MAX_SESSION_LLM_CALLS} calls")
            st.caption(f"Primary: `{get_model_chain()[0]}`")
        else:
            st.info(ai_msg or "Offline Rule Engine Active")

        st.divider()
        st.markdown("### Workflow")
        for code, label in STEPS:
            unlocked = _is_step_unlocked(code)
            is_current = st.session_state.screen == code
            prefix = "▶ " if is_current else ("✓ " if unlocked and code != "S1" else "🔒 " if not unlocked else "")
            if st.button(
                f"{prefix}{code} · {label}",
                key=f"nav_{code}",
                disabled=not unlocked,
                width="stretch",
                type="primary" if is_current else "secondary",
            ):
                st.session_state.screen = code
                st.rerun()

        role_id = st.session_state.profile.get("goal_role")
        if role_id:
            role = get_role(role_id)
            if role:
                st.divider()
                st.markdown(f"**Selected Goal:** {role['title']}")
                st.caption(
                    f"Budget: {st.session_state.profile['hours_per_week']} hrs/wk × "
                    f"{st.session_state.profile['weeks']} wks"
                )

        st.divider()
        st.caption(f"Data source: {meta.get('source', 'O*NET 31.0 (CC BY 4.0)')}")
        st.caption("Disclaimer: Self-ratings and pasted snippets cannot prove employer readiness.")


def _render_home() -> None:
    st.markdown("# Turn Career Confusion into an Evidence-Backed Plan")
    st.markdown(
        "Answer three core questions: **Where do I stand?** · **What skills am I missing (or claiming without proof)?** · "
        "**What should I build next in my real weekly hours?**"
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            '<div class="cp-card"><h4>1. Start Discovery</h4>'
            '<p class="cp-muted">Answer 3 quick prompts to get your top 3 matched tech roles.</p></div>',
            unsafe_allow_html=True,
        )
        if st.button("Start discovery →", type="primary", width="stretch"):
            st.session_state.screen = "S2"
            st.rerun()

    demos = load_demo_profiles()
    with c2:
        st.markdown(
            '<div class="cp-card-accent"><h4>2. Load Demo Profile (1-Click)</h4>'
            '<p class="cp-muted">Test offline end-to-end with realistic student personas.</p></div>',
            unsafe_allow_html=True,
        )
        if demos:
            demo_labels = {d["label"]: d for d in demos}
            chosen_label = st.selectbox(
                "Choose a demo student",
                options=list(demo_labels.keys()),
                label_visibility="collapsed",
            )
            if st.button("Load demo profile →", width="stretch"):
                _apply_loaded_profile(demo_labels[chosen_label], target_screen="S5")
                st.rerun()

    with c3:
        st.markdown(
            '<div class="cp-card"><h4>3. Import Saved Profile</h4>'
            '<p class="cp-muted">Resume from an exported CareerPath AI JSON file.</p></div>',
            unsafe_allow_html=True,
        )
        uploaded = st.file_uploader("Upload JSON", type=["json"], label_visibility="collapsed", key="home_import")
        if uploaded is not None:
            try:
                p_in, prog_in = import_bundle(uploaded.getvalue().decode("utf-8"))
                merged = dict(p_in)
                merged["projects"] = prog_in.get("projects", {})
                _apply_loaded_profile(merged, target_screen="S5")
                st.success("Imported profile successfully.")
                st.rerun()
            except Exception:
                st.error("This file could not be read. Check that it is a CareerPath AI export.")

    st.divider()
    st.markdown("### Platform Capabilities + Our Core Differentiator")
    cols = st.columns(4)
    cards = [
        ("1 · Discover", "Rule-ranked top 3 roles + optional OpenRouter AI wording."),
        ("2 · Assess", "0–3 skill checklist + AI snippet extractor from resume/README."),
        ("3 · Bidirectional Gaps", "Flags missing skills AND over-listed claims without evidence."),
        ("4 · Timed Roadmap", "3-week phases locked to your exact hours/week × weeks budget."),
        ("5 · Practical Projects", "One portfolio project per phase with clear deliverables."),
        ("6 · Progress Tracker", "Checkboxes update Career Readiness % and unlocked skills live."),
        ("7 · Interview Prep", "Targeted technical readiness probe with AI/benchmark feedback."),
        ("+ Evidence-Traced", "Every AI skill claim must match a verbatim quote from your text."),
    ]
    for idx, (title, desc) in enumerate(cards):
        css_cls = "cp-card-accent" if title.startswith("+") else "cp-card"
        with cols[idx % 4]:
            st.markdown(
                f'<div class="{css_cls}"><strong>{title}</strong><p class="cp-muted" style="margin-top:0.35rem;">{desc}</p></div>',
                unsafe_allow_html=True,
            )


def _render_discover() -> None:
    st.markdown("## S2 · Discover Your Career Path")
    st.caption("Chat-style intake: tell us what you want help with, what you enjoy, and what you know today.")

    profile = st.session_state.profile
    with st.container(border=True):
        st.markdown("**1. Which of these would help you most?**")
        goals = st.multiselect(
            "Select focus areas",
            options=GOAL_OPTIONS,
            default=[g for g in profile.get("goals_selected", []) if g in GOAL_OPTIONS],
            label_visibility="collapsed",
        )

        st.markdown("**2. What do you enjoy?**")
        interests = st.multiselect(
            "Select interests",
            options=INTEREST_OPTIONS,
            default=[i for i in profile.get("interests", []) if i in INTEREST_OPTIONS],
            label_visibility="collapsed",
        )

        st.markdown("**3. What are you good at today? (Optional)**")
        strengths = st.text_area(
            "Skills, coursework, or projects",
            value=profile.get("strengths_text", ""),
            placeholder="e.g., Python, basic maths, built a college HTML/CSS site, enjoy debugging...",
            height=90,
            label_visibility="collapsed",
        )
        education = st.text_input(
            "Current education / year (Optional)",
            value=profile.get("education", ""),
            placeholder="e.g., B.Tech Computer Science, 2nd Year",
        )

    if not interests and not strengths.strip():
        st.info("Hint: pick at least one interest or enter a strength above so we can tailor your top 3 roles.")

    col_back, col_next = st.columns([1, 2])
    with col_back:
        if st.button("← Back to Home", width="stretch"):
            st.session_state.screen = "S1"
            st.rerun()
    with col_next:
        if st.button("Show my top 3 roles →", type="primary", width="stretch"):
            profile["goals_selected"] = goals
            profile["interests"] = interests
            profile["strengths_text"] = strengths.strip()
            profile["education"] = education.strip()
            rule_ranked = rank_roles_by_rules(interests, strengths, goals)
            with st.spinner("Ranking best matching career paths..."):
                ai_res = enhance_role_reasons(
                    rule_ranked,
                    interests=interests,
                    strengths_text=strengths,
                    calls_used=st.session_state.llm_calls,
                )
            st.session_state.llm_calls = ai_res["calls_used"]
            st.session_state.ranked_roles = ai_res["roles"]
            st.session_state.ranking_used_ai = ai_res["used_ai"]
            st.session_state.ranking_model = ai_res["model_used"]
            st.session_state.ranking_notice = ai_res["notice"]
            st.session_state.screen = "S3"
            _persist()
            st.rerun()


def _select_role(role_id: str) -> None:
    current_role = st.session_state.profile.get("goal_role")
    if current_role and current_role != role_id and st.session_state.profile.get("skills"):
        st.session_state.pending_role_switch = role_id
        return
    _commit_role_switch(role_id)


def _commit_role_switch(role_id: str) -> None:
    old_role = st.session_state.profile.get("goal_role")
    st.session_state.profile["goal_role"] = role_id
    if old_role != role_id:
        st.session_state.profile["skills"] = {}
        st.session_state.profile["evidence"] = []
        st.session_state.progress = {"goal_role": role_id, "projects": {}}
        st.session_state.extracted_candidates = []
        st.session_state.roadmap_rationales_cache = {}
        st.session_state.probe_results = {}
    st.session_state.pending_role_switch = None
    st.session_state.screen = "S4"
    _persist()


def _render_top_roles() -> None:
    st.markdown("## S3 · Your Top 3 Recommended Roles")
    if st.session_state.ranking_used_ai:
        st.markdown(
            f'<span class="cp-badge cp-badge-ai">Ranked with AI wording ({st.session_state.ranking_model}); '
            f'ranking uses deterministic rules</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown('<span class="cp-badge cp-badge-warn">Ranked by rules</span>', unsafe_allow_html=True)
        if st.session_state.ranking_notice:
            st.caption(st.session_state.ranking_notice)

    if st.session_state.pending_role_switch:
        target = get_role(st.session_state.pending_role_switch)
        st.warning(
            f"Switching to **{target['title'] if target else st.session_state.pending_role_switch}** "
            "will reset your current skill checklist, gap view, and project progress."
        )
        c_yes, c_no = st.columns(2)
        if c_yes.button("Confirm role switch", type="primary", width="stretch"):
            _commit_role_switch(st.session_state.pending_role_switch)
            st.rerun()
        if c_no.button("Keep current role", width="stretch"):
            st.session_state.pending_role_switch = None
            st.rerun()

    ranked = st.session_state.ranked_roles or rank_roles_by_rules(
        st.session_state.profile.get("interests", []),
        st.session_state.profile.get("strengths_text", ""),
    )

    cols = st.columns(3)
    for idx, item in enumerate(ranked):
        role = item["role"]
        with cols[idx]:
            st.markdown(
                f"""
                <div class="cp-card" style="min-height:230px;">
                    <div class="cp-muted">#{idx + 1} Match · O*NET {role['onet_code']}</div>
                    <h3 style="margin:0.35rem 0;">{html.escape(role['title'])}</h3>
                    <p style="font-size:0.9rem;color:#E2E8F0;">{html.escape(item['reason'])}</p>
                    <p class="cp-muted">{html.escape(role['summary'])}</p>
                    <span class="cp-badge cp-badge-ok">{item['skill_count']} core skills</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(f"Choose {role['title']} →", key=f"choose_{role['id']}", type="primary", width="stretch"):
                _select_role(role["id"])
                st.rerun()

    with st.expander("Or browse all 5 curated roles"):
        for role in load_roles():
            r_col1, r_col2 = st.columns([4, 1])
            r_col1.markdown(f"**{role['title']}** — {role['summary']}")
            if r_col2.button("Select", key=f"browse_{role['id']}", width="stretch"):
                _select_role(role["id"])
                st.rerun()

    if st.button("← Back to Discovery"):
        st.session_state.screen = "S2"
        st.rerun()


def _render_skill_check() -> None:
    role = get_role(st.session_state.profile.get("goal_role", ""))
    if not role:
        st.warning("Please choose a target role first.")
        return

    st.markdown(f"## S4 · Skill Check & Evidence Extraction — {role['title']}")
    st.caption(
        "Rate each skill honestly (0–3) on the left. On the right, paste resume or project README text so AI "
        "can verify your claims with exact quoted snippets."
    )

    pending_updates = st.session_state.get("pending_skill_updates", {})
    if pending_updates:
        for sid, new_lvl in pending_updates.items():
            st.session_state[f"slider_{role['id']}_{sid}"] = new_lvl
        st.session_state.pending_skill_updates = {}

    ai_ok, ai_msg = is_ai_available(st.session_state.llm_calls)
    if not ai_ok:
        st.info(ai_msg or "AI features are off. Checklist still works.")

    left, right = st.columns([1.05, 0.95], gap="large")
    skills_state = dict(st.session_state.profile.get("skills", {}))
    evidence_state = list(st.session_state.profile.get("evidence", []))

    with left:
        st.markdown("### Manual Skill Checklist (0 to 3)")
        for skill in role["skills"]:
            sid = skill["id"]
            slider_key = f"slider_{role['id']}_{sid}"
            if slider_key not in st.session_state:
                st.session_state[slider_key] = max(0, min(3, int(skills_state.get(sid, 0))))
            st.markdown(f"**{skill['name']}** · <span class='cp-muted'>{skill['category']} · weight {skill['weight']}</span>", unsafe_allow_html=True)
            chosen = st.select_slider(
                f"Rate {skill['name']}",
                options=[0, 1, 2, 3],
                format_func=lambda v: LEVEL_LABELS[v],
                key=slider_key,
                label_visibility="collapsed",
            )
            skills_state[sid] = chosen
        st.session_state.profile["skills"] = skills_state

    with right:
        with st.expander("Add evidence from Resume / Project README (AI-Verified)", expanded=True):
            sample_fallback = (
                st.session_state.profile.get("sample_pasted_text")
                or f"Projects for {role['title']}:\n- Built and tested a working {role['skills'][0]['name']} project on GitHub.\n- Documented setup steps and key learnings."
            )
            if "evidence_textarea" not in st.session_state:
                st.session_state["evidence_textarea"] = st.session_state.pasted_evidence_text
            pasted = st.text_area(
                "Paste resume bullets or README text",
                height=165,
                placeholder="Paste project bullets, GitHub README, or coursework summary...",
                key="evidence_textarea",
            )
            st.session_state.pasted_evidence_text = pasted

            btn_sample, btn_extract = st.columns(2)
            if btn_sample.button("Insert sample text", width="stretch"):
                st.session_state.pasted_evidence_text = sample_fallback
                st.session_state.pop("evidence_textarea", None)
                st.rerun()

            if btn_extract.button("Extract with AI ✨", type="primary", width="stretch", disabled=not ai_ok):
                with st.spinner("Extracting & validating verbatim snippets via OpenRouter..."):
                    res = extract_skill_evidence(
                        role,
                        pasted,
                        calls_used=st.session_state.llm_calls,
                    )
                st.session_state.llm_calls = res["calls_used"]
                st.session_state.extracted_candidates = res["extracted"]
                st.session_state.extract_notice = res["notice"]
                st.session_state.extract_dropped = res["dropped_count"]
                st.session_state.extract_model = res["model_used"]
                st.rerun()

            if st.session_state.extract_notice:
                st.warning(st.session_state.extract_notice)

            if st.session_state.extract_dropped > 0:
                st.caption(
                    f"Schema & substring guard dropped {st.session_state.extract_dropped} unverified item(s) "
                    "that lacked an exact quote in your pasted text."
                )

            if st.session_state.extracted_candidates:
                st.markdown(
                    f"**Detected Verified Skills** "
                    f"(`{st.session_state.extract_model}` · AI-extracted, verbatim-checked):"
                )
                accepted_ids = []
                for idx, cand in enumerate(st.session_state.extracted_candidates):
                    keep = st.checkbox(
                        f"Accept **{cand['skill_name']}** → Level {cand['level']}/3",
                        value=True,
                        key=f"accept_cand_{idx}_{cand['skill_id']}",
                    )
                    st.markdown(f'<div class="cp-quote">"{html.escape(cand["snippet"])}"</div>', unsafe_allow_html=True)
                    if keep:
                        accepted_ids.append(cand)

                if st.button("Apply accepted evidence to my profile", width="stretch"):
                    existing_map = {e["skill_id"]: e for e in evidence_state if e.get("skill_id")}
                    pending_sliders = {}
                    for cand in accepted_ids:
                        new_lvl = max(int(skills_state.get(cand["skill_id"], 0)), cand["level"])
                        skills_state[cand["skill_id"]] = new_lvl
                        pending_sliders[cand["skill_id"]] = new_lvl
                        existing_map[cand["skill_id"]] = {
                            "skill_id": cand["skill_id"],
                            "snippet": cand["snippet"],
                            "source": "pasted_text",
                        }
                    st.session_state.pending_skill_updates = pending_sliders
                    st.session_state.profile["skills"] = skills_state
                    st.session_state.profile["evidence"] = list(existing_map.values())
                    _persist()
                    st.success(f"Applied {len(accepted_ids)} verified skill snippet(s).")
                    st.rerun()

            if evidence_state:
                st.divider()
                st.markdown(f"**Saved Evidence Snippets ({len(evidence_state)}):**")
                for ev in evidence_state:
                    st.markdown(
                        f"- `{ev['skill_id']}`: _{html.escape(ev['snippet'])}_"
                    )

    st.divider()
    nav1, nav2 = st.columns([1, 2])
    if nav1.button("← Back to Top 3 Roles", width="stretch"):
        st.session_state.screen = "S3"
        st.rerun()
    if nav2.button("See my gaps →", type="primary", width="stretch"):
        _persist()
        st.session_state.screen = "S5"
        st.rerun()


def _render_gaps() -> None:
    role = get_role(st.session_state.profile.get("goal_role", ""))
    if not role:
        st.warning("Choose a target role first.")
        return

    st.markdown(f"## S5 · Bidirectional Skill Gap View — {role['title']}")
    skills = st.session_state.profile.get("skills", {})
    evidence = st.session_state.profile.get("evidence", [])
    gaps = analyze_gaps(role, skills, evidence)

    if not gaps["has_any_rating"]:
        st.info("Rate at least one skill on S4 (Skill Check) to get an accurate gap analysis—showing full target gaps below.")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Skill Readiness Preview", f"{gaps['readiness_preview_pct']}%")
    m2.metric("Missing Skills", len(gaps["missing"]))
    m3.metric("Claimed, Not Evidenced", len(gaps["over_listed"]))
    m4.metric("Verified Strengths", len(gaps["verified"]))

    chart_col, summary_col = st.columns([1, 1.2], gap="large")
    with chart_col:
        st.markdown("### Visual Skill Radar")
        svg_html = _render_skill_radar_svg(gaps["skill_matrix"])
        if svg_html:
            st.markdown(svg_html, unsafe_allow_html=True)

    with summary_col:
        st.markdown("### Missing vs. Claimed-Only Breakdown")
        col_miss, col_over = st.columns(2)
        with col_miss:
            st.markdown("#### Missing Skills")
            if not gaps["missing"]:
                st.success("All target skills meet the 2/3 working threshold!")
            for item in gaps["missing"]:
                st.markdown(
                    f"""
                    <div class="cp-card">
                        <span class="cp-badge cp-badge-missing">MISSING · Gap {item['gap_size']}</span>
                        <div style="font-weight:700;margin-top:0.35rem;">{html.escape(item['name'])}</div>
                        <div class="cp-muted">{html.escape(item['reason'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        with col_over:
            st.markdown("#### Claimed, Not Evidenced ✨")
            if not gaps["over_listed"]:
                st.success("No un-evidenced claims detected.")
            for item in gaps["over_listed"]:
                st.markdown(
                    f"""
                    <div class="cp-card-accent">
                        <span class="cp-badge cp-badge-warn">OVER-LISTED · Lvl {item['current_level']}/3</span>
                        <div style="font-weight:700;margin-top:0.35rem;">{html.escape(item['name'])}</div>
                        <div class="cp-muted">{html.escape(item['reason'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    if gaps["verified"]:
        with st.expander(f"Verified Strengths ({len(gaps['verified'])})", expanded=False):
            for item in gaps["verified"]:
                st.markdown(f"**{item['name']}** — Level {item['current_level']}/3")
                for snip in item["snippets"]:
                    st.markdown(f'<div class="cp-quote">"{html.escape(snip)}"</div>', unsafe_allow_html=True)

    st.caption(
        "**What this cannot prove:** Skill levels come from your self-assessment and verbatim snippets from text you pasted. "
        "It does not verify live coding speed or match every specific employer's hiring bar."
    )

    nav1, nav2 = st.columns([1, 2])
    if nav1.button("← Back to Skill Check", width="stretch"):
        st.session_state.screen = "S4"
        st.rerun()
    if nav2.button("Build my roadmap →", type="primary", width="stretch"):
        st.session_state.screen = "S6"
        st.rerun()


def _render_roadmap() -> None:
    role = get_role(st.session_state.profile.get("goal_role", ""))
    if not role:
        st.warning("Choose a target role first.")
        return

    st.markdown(f"## S6 · Personalised Learning Roadmap — {role['title']}")
    st.caption("Built around your real study budget in 3-week blocks. Adjust the sliders to re-schedule instantly.")

    c_hrs, c_wks = st.columns(2)
    hours_per_week = c_hrs.slider(
        "Hours per week you can REALLY study",
        min_value=2,
        max_value=30,
        value=int(st.session_state.profile.get("hours_per_week", 10)),
        step=1,
    )
    weeks = c_wks.slider(
        "Target timeline (weeks)",
        min_value=4,
        max_value=24,
        value=int(st.session_state.profile.get("weeks", 12)),
        step=1,
    )
    st.session_state.profile["hours_per_week"] = hours_per_week
    st.session_state.profile["weeks"] = weeks
    _persist()

    gaps = analyze_gaps(role, st.session_state.profile.get("skills", {}), st.session_state.profile.get("evidence", []))
    roadmap = build_roadmap(role, gaps["missing"], hours_per_week=hours_per_week, weeks=weeks)
    phases = roadmap["phases"]

    cache_key = (
        role["id"],
        hours_per_week,
        weeks,
        tuple(m["skill_id"] for m in gaps["missing"]),
    )
    ai_ok, _ = is_ai_available(st.session_state.llm_calls)

    ctrl1, ctrl2 = st.columns([2, 1])
    ctrl1.markdown(
        f"### Total: **{roadmap['total_hours']} hours** over **{weeks} weeks** ({len(phases)} phases)"
    )
    if ctrl2.button("Refresh AI Phase Rationales ✨", disabled=not ai_ok, width="stretch"):
        with st.spinner("Generating concise AI rationales..."):
            ai_res = generate_roadmap_rationales(phases, calls_used=st.session_state.llm_calls)
        st.session_state.llm_calls = ai_res["calls_used"]
        if ai_res["used_ai"]:
            st.session_state.roadmap_rationales_cache[cache_key] = {
                "phases": ai_res["phases"],
                "model": ai_res["model_used"],
            }
        elif ai_res["notice"]:
            st.warning(ai_res["notice"])

    cached_ai = st.session_state.roadmap_rationales_cache.get(cache_key)
    display_phases = cached_ai["phases"] if cached_ai else phases
    if cached_ai:
        st.markdown(
            f'<span class="cp-badge cp-badge-ai">AI-generated phase rationales ({cached_ai["model"]})</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown('<span class="cp-badge cp-badge-warn">Deterministic template schedule (click above for AI notes)</span>', unsafe_allow_html=True)

    table_rows = [
        {
            "Timeline": p["timeline"],
            "Learning focus": p["learning_focus"],
            "Suggested activity": p["suggested_activity"],
            "Project": p["project"]["title"],
            "Hours": p["hours_budget"],
        }
        for p in display_phases
    ]
    st.dataframe(table_rows, width="stretch", hide_index=True)

    st.markdown("### Phase Projects & Deliverables")
    for p in display_phases:
        with st.expander(f"{p['timeline']} · {p['learning_focus']} ({p['hours_budget']} hrs) — Project: {p['project']['title']}"):
            st.markdown(f"**Why this phase:** {p['rationale']}")
            st.markdown(f"**Suggested activity:** {p['suggested_activity']}")
            st.markdown(f"**Project spec:** {p['project']['spec']}")
            if p["project"].get("deliverable"):
                st.markdown(f"**Deliverable:** {p['project']['deliverable']}")

    nav1, nav2 = st.columns([1, 2])
    if nav1.button("← Back to Gap View", width="stretch"):
        st.session_state.screen = "S5"
        st.rerun()
    if nav2.button("Track my progress →", type="primary", width="stretch"):
        st.session_state.screen = "S7"
        st.rerun()


def _render_progress() -> None:
    role = get_role(st.session_state.profile.get("goal_role", ""))
    if not role:
        st.warning("Choose a target role first.")
        return

    st.markdown(f"## S7 · Progress, Readiness & Interview Prep — {role['title']}")

    gaps = analyze_gaps(role, st.session_state.profile.get("skills", {}), st.session_state.profile.get("evidence", []))
    roadmap = build_roadmap(
        role,
        gaps["missing"],
        hours_per_week=st.session_state.profile.get("hours_per_week", 10),
        weeks=st.session_state.profile.get("weeks", 12),
    )
    phases = roadmap["phases"]
    projects_done = dict(st.session_state.progress.get("projects", {}))

    readiness = calculate_readiness(phases, projects_done)

    top_left, top_right = st.columns([1, 2])
    with top_left:
        st.markdown(
            f"""
            <div class="cp-card-accent" style="text-align:center;">
                <div class="cp-muted">CAREER READINESS</div>
                <div style="font-size:3rem;font-weight:800;color:#F59E0B;line-height:1.1;">{readiness['readiness_pct']}%</div>
                <div class="cp-muted">{readiness['completed']} of {readiness['total']} phase projects done</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with top_right:
        st.markdown("### Milestone Completion")
        st.progress(readiness["readiness_pct"] / 100.0)
        unlocked = readiness["unlocked_skill_ids"]
        skill_lookup = {s["id"]: s["name"] for s in role["skills"]}
        if unlocked:
            badges = " ".join(
                f'<span class="cp-badge cp-badge-ok">✓ {html.escape(skill_lookup.get(sid, sid))}</span>'
                for sid in unlocked
            )
            st.markdown(f"**Skills Practiced / Unlocked:**<br/>{badges}", unsafe_allow_html=True)
        else:
            st.caption("Complete your first phase project below to unlock skill milestones.")

    st.markdown("### Phase Project Checklist")
    changed = False
    for phase in phases:
        proj = phase["project"]
        pid = proj["id"]
        base_id = proj["base_id"]
        is_checked = bool(projects_done.get(pid) or projects_done.get(base_id))
        new_val = st.checkbox(
            f"**{phase['timeline']}** ({phase['hours_budget']} hrs) — {proj['title']}: {proj['spec']}",
            value=is_checked,
            key=f"chk_{role['id']}_{pid}",
        )
        if new_val != is_checked:
            projects_done[pid] = new_val
            if base_id != pid and not new_val:
                projects_done[base_id] = False
            changed = True

    if changed:
        st.session_state.progress = {"goal_role": role["id"], "projects": projects_done}
        _persist()
        st.rerun()

    st.divider()
    st.markdown("### Feature 7 · Opportunity & Interview Readiness Probe")
    st.caption("Practise explaining a core or un-evidenced skill aloud—get instant OpenRouter AI or benchmark feedback.")
    skill_options = {s["name"]: s for s in role["skills"]}
    chosen_skill_name = st.selectbox("Pick a skill to test yourself on", options=list(skill_options.keys()))
    chosen_skill = skill_options[chosen_skill_name]

    st.info(f"**Interview Question:** {chosen_skill['probe_question']}")
    ans_text = st.text_area(
        "Your 2–3 sentence answer",
        height=95,
        key=f"probe_ans_{chosen_skill['id']}",
        placeholder="Explain your approach concisely...",
    )
    if st.button("Check My Answer ✨", type="primary", key=f"probe_btn_{chosen_skill['id']}"):
        with st.spinner("Evaluating answer..."):
            probe_res = evaluate_interview_probe(
                skill_name=chosen_skill["name"],
                question=chosen_skill["probe_question"],
                reference_hint=chosen_skill["probe_hint"],
                student_answer=ans_text,
                calls_used=st.session_state.llm_calls,
            )
        st.session_state.llm_calls = probe_res["calls_used"]
        st.session_state.probe_results[chosen_skill["id"]] = probe_res

    saved_probe = st.session_state.probe_results.get(chosen_skill["id"])
    if saved_probe:
        badge_cls = (
            "cp-badge-ok"
            if saved_probe["verdict"] == "Strong"
            else ("cp-badge-warn" if saved_probe["verdict"] == "Partial" else "cp-badge-missing")
        )
        source_lbl = f"AI feedback ({saved_probe['model_used']})" if saved_probe["used_ai"] else "Offline benchmark check"
        st.markdown(
            f'<span class="cp-badge {badge_cls}">{saved_probe["verdict"]}</span> '
            f'<span class="cp-muted">{source_lbl}</span>',
            unsafe_allow_html=True,
        )
        st.write(saved_probe["feedback"])
        st.caption(f"**Tip:** {saved_probe['next_tip']}")

    st.divider()
    st.markdown("### Export, Import & Reset")
    ex1, ex2, ex3 = st.columns(3)
    bundle_json = export_bundle(st.session_state.profile, st.session_state.progress)
    ex1.download_button(
        "Export profile & progress (JSON)",
        data=bundle_json,
        file_name=f"careerpath_{role['id']}.json",
        mime="application/json",
        width="stretch",
    )
    imp = ex2.file_uploader("Import bundle", type=["json"], label_visibility="collapsed", key="prog_import")
    if imp is not None:
        try:
            p_in, prog_in = import_bundle(imp.getvalue().decode("utf-8"))
            merged = dict(p_in)
            merged["projects"] = prog_in.get("projects", {})
            _apply_loaded_profile(merged, target_screen="S7")
            st.rerun()
        except Exception:
            st.error("This file could not be read. Check that it is a CareerPath AI export.")

    if not st.session_state.confirm_reset:
        if ex3.button("Reset profile", width="stretch"):
            st.session_state.confirm_reset = True
            st.rerun()
    else:
        st.warning("Confirm resetting all current skills, evidence, and project checkboxes?")
        r_yes, r_no = st.columns(2)
        if r_yes.button("Yes, reset everything", type="primary", width="stretch"):
            _apply_loaded_profile({}, target_screen="S1")
            st.session_state.confirm_reset = False
            st.rerun()
        if r_no.button("Cancel reset", width="stretch"):
            st.session_state.confirm_reset = False
            st.rerun()


def _bridge_streamlit_secrets() -> None:
    """Populate os.environ from st.secrets when deployed on Streamlit Community Cloud."""
    try:
        for key in ("OPENROUTER_API_KEY", "OPENROUTER_MODEL", "DEMO_MODE", "APP_URL"):
            if not os.getenv(key) and key in st.secrets:
                os.environ[key] = str(st.secrets[key])
    except Exception:
        pass


def main() -> None:
    _bridge_streamlit_secrets()
    _inject_styles()
    _init_session_state()

    for warn in st.session_state.storage_warnings:
        st.warning(warn)

    _render_sidebar()

    screen = st.session_state.screen
    if screen == "S1":
        _render_home()
    elif screen == "S2":
        _render_discover()
    elif screen == "S3":
        _render_top_roles()
    elif screen == "S4":
        _render_skill_check()
    elif screen == "S5":
        _render_gaps()
    elif screen == "S6":
        _render_roadmap()
    elif screen == "S7":
        _render_progress()


if __name__ == "__main__":
    main()
