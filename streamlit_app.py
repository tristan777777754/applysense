import json
from pathlib import Path
from uuid import uuid4

import streamlit as st
from fastapi.testclient import TestClient

from app.main import app
from app.parsing import export_report_text, fetch_job_text_from_url, parse_job_text, parse_resume_text, parse_resume_upload
from app.storage import delete_saved_analysis, load_saved_analyses, save_analysis_record

client = TestClient(app)
BASE_DIR = Path(__file__).resolve().parent
SAMPLE_RESUME_PATH = BASE_DIR / "data" / "sample_resumes" / "sample_resume.json"
SAMPLE_JOB_PATH = BASE_DIR / "data" / "sample_jobs" / "grad_data_analyst.txt"


def load_sample_job_text() -> str:
    return SAMPLE_JOB_PATH.read_text()


def load_sample_resume_text() -> str:
    return SAMPLE_RESUME_PATH.read_text()


def render_bullets(items: list[str], empty_text: str = "None"):
    if not items:
        st.markdown(f"<div class='as-muted'>{empty_text}</div>", unsafe_allow_html=True)
        return
    for item in items:
        st.markdown(
            f"<div class='as-bullet-row'><span class='as-bullet-dot'></span><span>{item}</span></div>",
            unsafe_allow_html=True,
        )


def render_key_value(label: str, value: str):
    st.markdown(
        f"<div class='as-key-row'><div class='as-key-label'>{label}</div><div class='as-key-value'>{value}</div></div>",
        unsafe_allow_html=True,
    )


def fit_tone(score: float) -> tuple[str, str]:
    if score >= 80:
        return "Strong fit", "Strong alignment across core role requirements"
    if score >= 65:
        return "Promising fit", "Good alignment with a small number of addressable gaps"
    if score >= 45:
        return "Partial fit", "Partial alignment; stronger evidence is needed in key areas"
    return "Stretch fit", "Current evidence is limited against this role"


def fit_recommendation(score: float) -> str:
    if score >= 80:
        return "Apply now"
    if score >= 65:
        return "Apply with minor revisions"
    if score >= 45:
        return "Apply only after targeted revisions"
    return "Lower priority target"


def role_entry_preview(text: str) -> str:
    compact = " ".join(text.split())
    return compact[:150] + ("..." if len(compact) > 150 else "")


def set_candidate(parsed_resume, source_text: str, source_label: str):
    st.session_state.parsed_resume = parsed_resume.model_dump()
    st.session_state.workspace_candidate_text = source_text
    st.session_state.candidate_source_label = source_label
    st.session_state.sync_candidate_editor = True


def set_role(parsed_job, source_text: str, source_label: str):
    st.session_state.parsed_job = parsed_job.model_dump()
    st.session_state.job_text_input = source_text
    st.session_state.role_source_label = source_label
    st.session_state.sync_role_editor = True


def clear_loaded_context_message():
    st.session_state.loaded_context_message = None


def load_report_into_workspace(result: dict, candidate_context: dict | None = None, role_context: dict | None = None, message: str | None = None):
    st.session_state.last_result = result
    if candidate_context:
        candidate_text = candidate_context.get("source_text", "")
        st.session_state.parsed_resume = candidate_context.get("parsed_resume")
        st.session_state.workspace_candidate_text = candidate_text
        st.session_state.candidate_source_label = candidate_context.get("source_label")
        st.session_state.sync_candidate_editor = True
    if role_context:
        role_text = role_context.get("source_text", "")
        st.session_state.parsed_job = role_context.get("parsed_job")
        st.session_state.job_text_input = role_text
        st.session_state.role_source_label = role_context.get("source_label")
        st.session_state.sync_role_editor = True
    st.session_state.loaded_context_message = message
    st.session_state.workspace_stage = "results"


st.set_page_config(page_title="ApplySense", page_icon="✨", layout="wide")

st.markdown(
    """
    <style>
    :root {
        --as-panel: #ffffff;
        --as-border: rgba(24, 39, 75, 0.10);
        --as-text: #13233f;
        --as-muted: #5f7191;
        --as-primary: #4f6ef7;
    }
    .stApp { background: linear-gradient(180deg, #f8fafc 0%, #eef3f8 100%); }
    [data-testid="stHeader"] { background: transparent !important; }
    #MainMenu, footer { visibility: hidden; }
    .block-container { max-width: 1180px; padding-top: 1.1rem; padding-bottom: 2rem; }
    section[data-testid="stSidebar"] { background: #13274c; border-right: 1px solid rgba(255,255,255,0.08); }
    section[data-testid="stSidebar"] * { color: #ecf2ff !important; }
    .as-topbar { display: flex; justify-content: space-between; align-items: center; gap: 1rem; margin-bottom: 1rem; }
    .as-brand { display: flex; align-items: center; gap: 0.8rem; }
    .as-brand-mark { width: 42px; height: 42px; border-radius: 12px; background: linear-gradient(135deg, var(--as-primary), #7ea0ff); box-shadow: 0 8px 18px rgba(79,110,247,0.16); }
    .as-brand-title { color: var(--as-text); font-size: 1.05rem; font-weight: 800; line-height: 1.1; }
    .as-brand-subtitle { color: var(--as-muted); font-size: 0.92rem; margin-top: 0.12rem; }
    .as-card, .as-metric, .as-saved, .as-banner, .as-stage { background: var(--as-panel); border: 1px solid var(--as-border); border-radius: 16px; box-shadow: 0 8px 20px rgba(18,35,63,0.05); }
    .as-card, .as-stage { padding: 1.05rem; margin-top: 0.85rem; }
    .as-stage { margin-bottom: 0.95rem; }
    .as-stage-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.8rem; margin-top: 0.6rem; }
    .as-stage-step { border: 1px solid rgba(24,39,75,0.10); border-radius: 12px; padding: 0.75rem; background: #f8fafc; }
    .as-stage-step.active { border-color: rgba(79,110,247,0.30); background: rgba(79,110,247,0.06); }
    .as-stage-num { font-size: 0.76rem; color: var(--as-primary); font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; }
    .as-stage-name { color: var(--as-text); font-weight: 760; margin-top: 0.2rem; }
    .as-stage-copy { color: var(--as-muted); font-size: 0.88rem; margin-top: 0.2rem; line-height: 1.45; }
    .as-section-title, .as-card h3, .as-card h4 { color: var(--as-text) !important; }
    .as-section-title { font-size: 1.02rem; font-weight: 760; margin-top: 1rem; margin-bottom: 0.2rem; }
    .as-eyebrow { color: var(--as-primary); font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.12em; font-weight: 800; margin-bottom: 0.35rem; }
    .as-muted, .as-subtle { color: var(--as-muted); line-height: 1.62; font-size: 0.96rem; }
    .as-bullet-row { display: flex; gap: 0.65rem; align-items: flex-start; margin-bottom: 0.68rem; color: var(--as-text); line-height: 1.55; }
    .as-bullet-dot { width: 8px; height: 8px; margin-top: 0.46rem; border-radius: 999px; background: var(--as-primary); flex-shrink: 0; }
    .as-metric { padding: 0.95rem; min-height: 112px; }
    .as-metric-label { color: var(--as-muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 0.35rem; }
    .as-metric-value { color: var(--as-text); font-size: 1.8rem; font-weight: 800; line-height: 1; }
    .as-metric-help { color: var(--as-muted); font-size: 0.9rem; margin-top: 0.48rem; }
    .as-banner { padding: 1rem 1.1rem; margin-bottom: 0.8rem; border-left: 4px solid var(--as-primary); }
    .as-banner-title { color: var(--as-text); font-size: 1.06rem; font-weight: 800; }
    .as-banner-copy { color: var(--as-muted); margin-top: 0.35rem; line-height: 1.6; }
    .as-saved { padding: 1rem; min-height: 150px; }
    .as-key-row { padding: 0.72rem 0; border-bottom: 1px solid rgba(24,39,75,0.08); }
    .as-key-row:last-child { border-bottom: none; padding-bottom: 0; }
    .as-key-label { color: var(--as-muted); font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 0.28rem; font-weight: 700; }
    .as-key-value { color: var(--as-text); font-size: 0.96rem; line-height: 1.55; }
    .as-saved-meta { color: var(--as-muted); font-size: 0.92rem; margin: 0.45rem 0 0.7rem; }
    .as-saved-role { color: var(--as-text); font-size: 1.02rem; font-weight: 760; margin-bottom: 0.35rem; }
    div[data-testid="stTextArea"] textarea, div[data-testid="stTextInput"] input, div[data-testid="stFileUploaderDropzone"] { background: #ffffff !important; color: #13233f !important; border-radius: 12px !important; border: 1px solid rgba(24,39,75,0.12) !important; }
    div[data-testid="stJson"], div[data-testid="stCodeBlock"] pre, div[data-testid="stCode"] pre { background: #ffffff !important; color: #13233f !important; border-radius: 12px !important; border: 1px solid rgba(24,39,75,0.10) !important; }
    div.stButton > button, div[data-testid="stDownloadButton"] button { background: var(--as-primary) !important; color: white !important; border: none !important; border-radius: 12px !important; font-weight: 700 !important; padding: 0.8rem 1rem !important; box-shadow: none !important; }
    @media (max-width: 980px) { .as-topbar { flex-direction: column; align-items: flex-start; } .as-stage-grid { grid-template-columns: 1fr 1fr; } }
    </style>
    """,
    unsafe_allow_html=True,
)

if "saved_analyses" not in st.session_state:
    st.session_state.saved_analyses = load_saved_analyses()
if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "comparison_results" not in st.session_state:
    st.session_state.comparison_results = []
if "job_text_input" not in st.session_state:
    st.session_state.job_text_input = ""
if "job_text_editor" not in st.session_state:
    st.session_state.job_text_editor = st.session_state.job_text_input
if "workspace_candidate_text" not in st.session_state:
    st.session_state.workspace_candidate_text = ""
if "workspace_candidate_editor" not in st.session_state:
    st.session_state.workspace_candidate_editor = st.session_state.workspace_candidate_text
if "workspace_stage" not in st.session_state:
    st.session_state.workspace_stage = "candidate"
if "show_debug" not in st.session_state:
    st.session_state.show_debug = False
if "compare_role_entries" not in st.session_state:
    st.session_state.compare_role_entries = []
if "compare_new_role_text" not in st.session_state:
    st.session_state.compare_new_role_text = ""
if "compare_new_role_title" not in st.session_state:
    st.session_state.compare_new_role_title = ""
if "editing_role_index" not in st.session_state:
    st.session_state.editing_role_index = None
if "pending_delete_id" not in st.session_state:
    st.session_state.pending_delete_id = None
if "sync_candidate_editor" not in st.session_state:
    st.session_state.sync_candidate_editor = False
if "sync_role_editor" not in st.session_state:
    st.session_state.sync_role_editor = False
if "parsed_resume" not in st.session_state:
    st.session_state.parsed_resume = None
if "parsed_job" not in st.session_state:
    st.session_state.parsed_job = None
if "candidate_source_label" not in st.session_state:
    st.session_state.candidate_source_label = None
if "role_source_label" not in st.session_state:
    st.session_state.role_source_label = None
if "loaded_context_message" not in st.session_state:
    st.session_state.loaded_context_message = None

st.markdown(
    """
    <div class="as-topbar">
      <div class="as-brand">
        <div class="as-brand-mark"></div>
        <div>
          <div class="as-brand-title">ApplySense</div>
          <div class="as-brand-subtitle">Candidate-role fit analysis workspace</div>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("## How to use")
    st.markdown("1. Add a candidate resume")
    st.markdown("2. Add a job description")
    st.markdown("3. Review parsed summaries")
    st.markdown("4. Generate a fit report")
    st.markdown("---")
    st.markdown("## Notes")
    st.markdown("- Full job descriptions produce better results")
    st.markdown("- Imported job pages may need cleanup before analysis")
    st.markdown("- Saved reports are stored locally in this workspace")
    st.markdown("---")
    st.session_state.show_debug = st.checkbox("Show debug data", value=st.session_state.show_debug)

if st.session_state.sync_candidate_editor:
    st.session_state.workspace_candidate_editor = st.session_state.workspace_candidate_text
    st.session_state.sync_candidate_editor = False
if st.session_state.sync_role_editor:
    st.session_state.job_text_editor = st.session_state.job_text_input
    st.session_state.sync_role_editor = False

workspace_tab, compare_tab, saved_tab = st.tabs(["Workspace", "Compare roles", "Saved analyses"])

with workspace_tab:
    st.markdown("## Analyze candidate fit")
    st.markdown("<div class='as-subtle'>Move through the workflow in order: candidate, role, review, then fit analysis.</div>", unsafe_allow_html=True)

    if st.session_state.loaded_context_message:
        st.markdown(
            f"<div class='as-banner'><div class='as-banner-title'>Loaded context</div><div class='as-banner-copy'>{st.session_state.loaded_context_message}</div></div>",
            unsafe_allow_html=True,
        )
        if st.button("Clear loaded context note", use_container_width=True):
            clear_loaded_context_message()
            st.rerun()

    current_stage = st.session_state.workspace_stage
    st.markdown(
        f"""
        <div class='as-stage'>
          <div class='as-eyebrow'>Workflow</div>
          <div class='as-stage-grid'>
            <div class='as-stage-step {'active' if current_stage == 'candidate' else ''}'><div class='as-stage-num'>Step 1</div><div class='as-stage-name'>Candidate</div><div class='as-stage-copy'>Add or load a resume.</div></div>
            <div class='as-stage-step {'active' if current_stage == 'role' else ''}'><div class='as-stage-num'>Step 2</div><div class='as-stage-name'>Role</div><div class='as-stage-copy'>Paste or import the target role.</div></div>
            <div class='as-stage-step {'active' if current_stage == 'review' else ''}'><div class='as-stage-num'>Step 3</div><div class='as-stage-name'>Review</div><div class='as-stage-copy'>Check the parsed candidate and role.</div></div>
            <div class='as-stage-step {'active' if current_stage == 'results' else ''}'><div class='as-stage-num'>Step 4</div><div class='as-stage-name'>Analysis</div><div class='as-stage-copy'>Inspect fit, gaps, and next actions.</div></div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    parsed_resume = st.session_state.parsed_resume
    parsed_job = st.session_state.parsed_job

    if current_stage == "candidate":
        st.markdown("<div class='as-card'><div class='as-eyebrow'>Step 1</div><h3>Candidate input</h3><div class='as-subtle'>Upload a resume or paste resume text. We’ll parse it into a structured candidate profile for review before analysis.</div>", unsafe_allow_html=True)
        resume_file = st.file_uploader("Upload resume", type=["pdf", "txt", "json"])
        resume_paste = st.text_area("Paste resume text", key="workspace_candidate_editor", height=220, placeholder="Paste resume text here...")
        helper_cols = st.columns(2)
        if helper_cols[0].button("Load example resume", use_container_width=True):
            sample_text = load_sample_resume_text()
            parsed = parse_resume_text(sample_text)
            set_candidate(parsed, sample_text, "Example resume")
            st.rerun()
        helper_cols[1].caption("Use example data only when testing the workflow.")

        if resume_file is not None:
            file_bytes = resume_file.read()
            parsed = parse_resume_upload(resume_file.name, file_bytes)
            source_text = resume_file.getvalue().decode("utf-8", errors="ignore") if resume_file.name.lower().endswith((".txt", ".json")) else ""
            set_candidate(parsed, source_text, f"Uploaded file: {resume_file.name}")
            parsed_resume = st.session_state.parsed_resume
        elif resume_paste.strip():
            parsed = parse_resume_text(resume_paste)
            set_candidate(parsed, resume_paste, "Pasted resume text")
            parsed_resume = st.session_state.parsed_resume

        if parsed_resume:
            st.success("Candidate input is parsed and ready for review.")
            render_key_value("Current source", st.session_state.candidate_source_label or "Candidate available")
            render_key_value("Top skills", ", ".join(parsed_resume.get("skills", [])[:6]) or "No skills detected yet")
            if st.button("Continue to role", type="primary", use_container_width=True):
                st.session_state.workspace_stage = "role"
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    if current_stage == "role":
        st.markdown("<div class='as-card'><div class='as-eyebrow'>Step 2</div><h3>Target role</h3><div class='as-subtle'>Paste a job description or import it from a public URL. Review the extracted role details before running analysis.</div>", unsafe_allow_html=True)
        job_url = st.text_input("Job URL", value="", placeholder="https://company.com/careers/job-posting")
        fetch_url = st.button("Import from URL", use_container_width=True)
        if fetch_url and job_url.strip():
            try:
                imported_text = fetch_job_text_from_url(job_url.strip())
                parsed = parse_job_text(imported_text)
                set_role(parsed, imported_text, f"Imported from URL: {job_url.strip()}")
                st.success("Job description imported. Review the text before analysis.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not fetch that job URL: {exc}")
        job_text = st.text_area("Paste job ad", key="job_text_editor", height=300)
        helper_cols = st.columns(2)
        if helper_cols[0].button("Load example job", use_container_width=True):
            sample_job = load_sample_job_text()
            parsed = parse_job_text(sample_job)
            set_role(parsed, sample_job, "Example job")
            st.rerun()
        helper_cols[1].caption("Imported pages may need a quick cleanup.")
        if job_text.strip():
            parsed = parse_job_text(job_text)
            set_role(parsed, job_text, "Pasted job description")
            parsed_job = st.session_state.parsed_job

        nav_left, nav_right = st.columns(2)
        if nav_left.button("Back to candidate", use_container_width=True):
            st.session_state.workspace_stage = "candidate"
            st.rerun()
        if parsed_job and nav_right.button("Continue to review", type="primary", use_container_width=True):
            st.session_state.workspace_stage = "review"
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    if current_stage == "review":
        st.markdown("<div class='as-section-title'>Step 3. Review parsed inputs</div>", unsafe_allow_html=True)
        preview_left, preview_right = st.columns(2)
        with preview_left:
            st.markdown("<div class='as-card'><div class='as-eyebrow'>Candidate review</div><h3>Parsed candidate profile</h3><div class='as-subtle'>Check whether the extracted summary, skills, and education match the resume you entered.</div>", unsafe_allow_html=True)
            if parsed_resume:
                render_key_value("Source", st.session_state.candidate_source_label or "Candidate available")
                render_key_value("Summary", parsed_resume.get("summary") or "No summary detected yet")
                render_key_value("Top skills", ", ".join(parsed_resume.get("skills", [])[:8]) or "No skills detected yet")
                render_key_value("Experience extracted", "; ".join(parsed_resume.get("experience", [])[:2]) or "No experience lines extracted")
                render_key_value("Education", "; ".join(parsed_resume.get("education", [])[:2]) or "No education details detected")
                if st.session_state.show_debug:
                    with st.expander("Parsed data (debug)"):
                        st.json(parsed_resume)
            else:
                st.markdown("<div class='as-muted'>No candidate input is available yet.</div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
        with preview_right:
            st.markdown("<div class='as-card'><div class='as-eyebrow'>Role review</div><h3>Parsed role profile</h3><div class='as-subtle'>Check whether title, skills, and responsibilities were extracted correctly from the job description.</div>", unsafe_allow_html=True)
            if parsed_job:
                render_key_value("Source", st.session_state.role_source_label or "Role available")
                render_key_value("Role title", parsed_job.get("title") or "Unknown role")
                render_key_value("Company", parsed_job.get("company") or "Not detected")
                render_key_value("Required skills", ", ".join(parsed_job.get("required_skills", [])[:8]) or "No required skills detected")
                render_key_value("Responsibilities extracted", "; ".join(parsed_job.get("responsibilities", [])[:2]) or "No responsibilities detected")
                if st.session_state.show_debug:
                    with st.expander("Parsed data (debug)"):
                        st.json(parsed_job)
            else:
                st.markdown("<div class='as-muted'>No job description is available yet.</div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

        action_cols = st.columns(3)
        if action_cols[0].button("Edit candidate", use_container_width=True):
            st.session_state.workspace_stage = "candidate"
            st.rerun()
        if action_cols[1].button("Edit role", use_container_width=True):
            st.session_state.workspace_stage = "role"
            st.rerun()
        if parsed_resume and parsed_job and action_cols[2].button("Generate fit report", type="primary", use_container_width=True):
            payload = {"resume": parsed_resume, "job": parsed_job}
            response = client.post("/analyze", json=payload)
            response.raise_for_status()
            result = response.json()
            st.session_state.last_result = result
            st.session_state.saved_analyses = save_analysis_record(
                result,
                parsed_job.get("title", "Target Role"),
                parsed_job.get("company"),
                candidate_context={
                    "parsed_resume": parsed_resume,
                    "source_text": st.session_state.workspace_candidate_text,
                    "source_label": st.session_state.candidate_source_label,
                },
                role_context={
                    "parsed_job": parsed_job,
                    "source_text": st.session_state.job_text_input,
                    "source_label": st.session_state.role_source_label,
                },
            )
            clear_loaded_context_message()
            st.session_state.workspace_stage = "results"
            st.rerun()

    if current_stage == "results" and st.session_state.last_result:
        result = st.session_state.last_result
        match = result["match"]
        tailoring = result["tailoring"]
        tone_label, tone_sub = fit_tone(match["overall_score"])
        recommendation = fit_recommendation(match["overall_score"])

        st.markdown("## Fit analysis")
        st.markdown(
            f"<div class='as-banner'><div class='as-banner-title'>{recommendation}</div><div class='as-banner-copy'><strong>{tone_label}</strong> — {tone_sub}. {match['reasoning']}</div></div>",
            unsafe_allow_html=True,
        )

        generation_mode = tailoring.get("generation_mode", "fallback")
        generation_note = tailoring.get("generation_note")
        generation_label = "OpenAI-assisted tailoring" if generation_mode == "openai" else "Local fallback tailoring"

        decision_cols = st.columns(2)
        with decision_cols[0]:
            st.markdown("<div class='as-card'><div class='as-eyebrow'>Decision summary</div><h3>Should you apply?</h3><div class='as-subtle'>This is the fastest read of the current opportunity.</div>", unsafe_allow_html=True)
            render_key_value("Recommendation", recommendation)
            render_key_value("Overall fit score", str(match["overall_score"]))
            render_key_value("Why", match["reasoning"])
            render_key_value("Before applying", "; ".join(match["gaps"][:3]) or "No major gaps detected")
            st.markdown("</div>", unsafe_allow_html=True)
        with decision_cols[1]:
            note_html = f"<div class='as-subtle' style='margin-top:0.55rem;'><strong>Generation note:</strong> {generation_note}</div>" if generation_note else ""
            st.markdown(f"<div class='as-card'><div class='as-eyebrow'>Scoring notes</div><h3>What the numbers mean</h3><div class='as-subtle'>These scores combine explicit skill overlap, keyword coverage, and text similarity. Trust them most when the parsed inputs look accurate and the role description is complete.</div><div class='as-subtle' style='margin-top:0.8rem;'><strong>Tailoring source:</strong> {generation_label}. Fit score and role ranking remain deterministic and do not depend on the LLM.</div>{note_html}</div>", unsafe_allow_html=True)

        m1, m2, m3, m4 = st.columns(4)
        metrics = [
            ("Overall fit", match["overall_score"], match["fit_band"]),
            ("Skill overlap", match["skill_overlap_score"], "Role skills explicitly matched"),
            ("Keyword coverage", match["keyword_coverage_score"], "Resume language coverage"),
            ("Missing skills", len(match["gaps"]), "Highest-priority gaps"),
        ]
        for col, (label, value, help_text) in zip([m1, m2, m3, m4], metrics):
            with col:
                st.markdown(
                    f"<div class='as-metric'><div class='as-metric-label'>{label}</div><div class='as-metric-value'>{value}</div><div class='as-metric-help'>{help_text}</div></div>",
                    unsafe_allow_html=True,
                )

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("<div class='as-card'><div class='as-eyebrow'>Why this role fits</div><h3>Strengths and gaps</h3><div class='as-subtle'>Use these points to judge whether this role is realistic and where the evidence is strongest or weakest.</div>", unsafe_allow_html=True)
            st.markdown("#### Strengths")
            render_bullets(match["strengths"], "No clear strengths detected yet.")
            st.markdown("#### Biggest gaps")
            render_bullets(match["gaps"][:5], "No major gaps detected.")
            st.markdown("#### Extracted role keywords")
            render_bullets(match["extracted_job_keywords"])
            st.markdown("</div>", unsafe_allow_html=True)

        with col2:
            st.markdown("<div class='as-card'><div class='as-eyebrow'>What to change next</div><h3>Tailoring suggestions</h3><div class='as-subtle'>Focus on the smallest changes most likely to improve application quality before applying.</div>", unsafe_allow_html=True)
            st.markdown("#### Recommended summary update")
            st.write(tailoring["resume_summary"])
            st.markdown("#### Top keywords to add")
            render_bullets(tailoring["missing_keywords"][:5])
            st.markdown("#### Best resume bullet rewrites")
            render_bullets(tailoring["rewritten_bullets"][:3])
            st.markdown("</div>", unsafe_allow_html=True)

        nav_cols = st.columns(3)
        if nav_cols[0].button("Edit candidate", use_container_width=True):
            st.session_state.workspace_stage = "candidate"
            st.rerun()
        if nav_cols[1].button("Edit role", use_container_width=True):
            st.session_state.workspace_stage = "role"
            st.rerun()
        if nav_cols[2].button("Back to review", use_container_width=True):
            st.session_state.workspace_stage = "review"
            st.rerun()

        st.markdown("## Export")
        export_cols = st.columns(2)
        report_text = export_report_text(result)
        export_cols[0].download_button("Download text report", report_text, file_name="applysense-report.txt", use_container_width=True)
        export_cols[1].download_button("Download JSON payload", json.dumps(result, indent=2), file_name="applysense-report.json", use_container_width=True)

with compare_tab:
    st.markdown("## Compare roles")
    st.markdown("<div class='as-card'><div class='as-eyebrow'>Overview</div><h3>Compare target roles</h3><div class='as-subtle'>Use the same candidate profile to score multiple roles and identify where to focus application effort first.</div></div>", unsafe_allow_html=True)

    parsed_compare_resume = st.session_state.parsed_resume

    compare_left, compare_right = st.columns(2)
    with compare_left:
        st.markdown("<div class='as-card'><div class='as-eyebrow'>Candidate</div><h3>Candidate for comparison</h3><div class='as-subtle'>This tab reuses the candidate already entered in Workspace.</div>", unsafe_allow_html=True)
        if parsed_compare_resume:
            render_key_value("Source", st.session_state.candidate_source_label or "Workspace candidate")
            render_key_value("Summary", parsed_compare_resume.get("summary") or "Parsed candidate available")
            render_key_value("Top skills", ", ".join(parsed_compare_resume.get("skills", [])[:6]) or "No skills detected yet")
            render_key_value("Experience extracted", str(len(parsed_compare_resume.get("experience", []))) + " items")
        else:
            st.markdown("<div class='as-muted'>Add a candidate in Workspace first. Compare roles reuses that parsed candidate.</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with compare_right:
        builder_mode = "Edit role" if st.session_state.editing_role_index is not None else "Add roles one at a time"
        st.markdown(f"<div class='as-card'><div class='as-eyebrow'>Role builder</div><h3>{builder_mode}</h3><div class='as-subtle'>Build a role list, then rank the full set against the active candidate.</div>", unsafe_allow_html=True)
        st.text_input("Optional role label", key="compare_new_role_title", placeholder="Graduate Data Analyst")
        st.text_area("Role description", key="compare_new_role_text", height=180, placeholder="Paste one full job description here...")
        add_cols = st.columns(3)
        if add_cols[0].button("Save role" if st.session_state.editing_role_index is not None else "Add role", type="primary", use_container_width=True):
            role_text = st.session_state.compare_new_role_text.strip()
            if role_text:
                parsed_role = parse_job_text(role_text)
                role_title = st.session_state.compare_new_role_title.strip() or parsed_role.title
                entry_id = st.session_state.compare_role_entries[st.session_state.editing_role_index]["id"] if st.session_state.editing_role_index is not None else str(uuid4())
                parsed_payload = parsed_role.model_dump()
                parsed_payload["source_id"] = entry_id
                payload = {"id": entry_id, "title": role_title, "text": role_text, "parsed": parsed_payload}
                if st.session_state.editing_role_index is not None:
                    st.session_state.compare_role_entries[st.session_state.editing_role_index] = payload
                    st.session_state.editing_role_index = None
                else:
                    st.session_state.compare_role_entries.append(payload)
                st.session_state.compare_new_role_text = ""
                st.session_state.compare_new_role_title = ""
                st.rerun()
        if add_cols[1].button("Add example role", use_container_width=True):
            sample_role = load_sample_job_text()
            parsed_role = parse_job_text(sample_role)
            entry_id = str(uuid4())
            parsed_payload = parsed_role.model_dump()
            parsed_payload["source_id"] = entry_id
            st.session_state.compare_role_entries.append({"id": entry_id, "title": parsed_role.title, "text": sample_role, "parsed": parsed_payload})
            st.rerun()
        if add_cols[2].button("Cancel edit", use_container_width=True, disabled=st.session_state.editing_role_index is None):
            st.session_state.editing_role_index = None
            st.session_state.compare_new_role_text = ""
            st.session_state.compare_new_role_title = ""
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='as-section-title'>Role list</div>", unsafe_allow_html=True)
    if not st.session_state.compare_role_entries:
        st.markdown("<div class='as-card'><div class='as-muted'>No roles added yet. Add job descriptions one at a time, then rank them.</div></div>", unsafe_allow_html=True)
    else:
        for idx, entry in enumerate(st.session_state.compare_role_entries):
            left, right = st.columns([4, 1])
            parsed_role = entry["parsed"]
            with left:
                st.markdown(
                    f"<div class='as-saved'><div class='as-saved-role'>{entry['title']}</div><div class='as-saved-meta'>{parsed_role.get('company') or 'Unknown company'}</div><div class='as-subtle'>{role_entry_preview(entry['text'])}</div></div>",
                    unsafe_allow_html=True,
                )
            with right:
                if st.button("Edit", key=f"edit_role_{idx}", use_container_width=True):
                    st.session_state.editing_role_index = idx
                    st.session_state.compare_new_role_title = entry["title"]
                    st.session_state.compare_new_role_text = entry["text"]
                    st.rerun()
                if st.button("Remove", key=f"remove_role_{idx}", use_container_width=True):
                    st.session_state.compare_role_entries.pop(idx)
                    if st.session_state.editing_role_index == idx:
                        st.session_state.editing_role_index = None
                        st.session_state.compare_new_role_title = ""
                        st.session_state.compare_new_role_text = ""
                    st.rerun()

    compare_jobs = [entry["parsed"] for entry in st.session_state.compare_role_entries]

    c1, c2, c3 = st.columns(3)
    c1.markdown(
        f"<div class='as-metric'><div class='as-metric-label'>Candidate ready</div><div class='as-metric-value'>{'Yes' if parsed_compare_resume else 'No'}</div><div class='as-metric-help'>Workspace candidate available for ranking</div></div>",
        unsafe_allow_html=True,
    )
    c2.markdown(
        f"<div class='as-metric'><div class='as-metric-label'>Roles added</div><div class='as-metric-value'>{len(compare_jobs)}</div><div class='as-metric-help'>Role list ready for comparison</div></div>",
        unsafe_allow_html=True,
    )
    c3.markdown(
        "<div class='as-metric'><div class='as-metric-label'>Output</div><div class='as-metric-value'>Ranked</div><div class='as-metric-help'>Roles ranked by current fit score</div></div>",
        unsafe_allow_html=True,
    )

    if st.button("Rank roles", type="primary", use_container_width=True) and parsed_compare_resume and compare_jobs:
        payload = {"resume": parsed_compare_resume, "jobs": compare_jobs}
        response = client.post("/compare", json=payload)
        response.raise_for_status()
        st.session_state.comparison_results = response.json()["comparisons"]

    if st.session_state.comparison_results:
        top = st.session_state.comparison_results[0]
        st.markdown(
            f"<div class='as-banner'><div class='as-banner-title'>Highest-ranked role: #{top['rank']} • {top['title']}</div><div class='as-banner-copy'>{top['company'] or 'Unknown company'} • Score {top['overall_score']} • {top['fit_band']}. Review this role first if you want the strongest current target.</div></div>",
            unsafe_allow_html=True,
        )
        for item in st.session_state.comparison_results:
            left, right = st.columns([3, 1])
            with left:
                st.markdown(
                    f"<div class='as-saved'><div class='as-saved-role'>#{item['rank']} • {item['title']}</div><div class='as-saved-meta'>{item['company'] or 'Unknown company'} • {item['fit_band']}</div><div class='as-metric-value' style='font-size:1.45rem;margin-top:.45rem'>{item['overall_score']}</div><div class='as-subtle'>{item['reasoning']}</div></div>",
                    unsafe_allow_html=True,
                )
            with right:
                if st.button("Load report", key=f"cmp_{item['rank']}", use_container_width=True):
                    matching_entry = next((entry for entry in st.session_state.compare_role_entries if entry["id"] == item.get("source_id")), None)
                    load_report_into_workspace(
                        item["analysis"],
                        candidate_context={
                            "parsed_resume": st.session_state.parsed_resume,
                            "source_text": st.session_state.workspace_candidate_text,
                            "source_label": st.session_state.candidate_source_label,
                        },
                        role_context={
                            "parsed_job": matching_entry["parsed"] if matching_entry else None,
                            "source_text": matching_entry["text"] if matching_entry else st.session_state.job_text_input,
                            "source_label": f"Loaded from Compare roles: {item['title']}" if matching_entry else st.session_state.role_source_label,
                        },
                        message=f"Loaded analysis from Compare roles for {item['title']}.",
                    )
                    st.rerun()

with saved_tab:
    st.markdown("## Saved analyses")
    saved_sorted = sorted(st.session_state.saved_analyses, key=lambda item: item.get("saved_at", ""), reverse=True)
    search_query = st.text_input("Search saved reports", value="", placeholder="Search by role or company")
    filtered_saved = [
        item for item in saved_sorted
        if not search_query.strip() or search_query.lower() in f"{item.get('role', '')} {item.get('company', '')}".lower()
    ]
    latest_date = saved_sorted[0]["saved_at"] if saved_sorted else "—"
    meta1, meta2 = st.columns(2)
    meta1.markdown(
        f"<div class='as-metric'><div class='as-metric-label'>Saved reports</div><div class='as-metric-value'>{len(saved_sorted)}</div><div class='as-metric-help'>Reports stored locally in this workspace</div></div>",
        unsafe_allow_html=True,
    )
    meta2.markdown(
        f"<div class='as-metric'><div class='as-metric-label'>Latest saved</div><div class='as-metric-value' style='font-size:1.1rem'>{latest_date}</div><div class='as-metric-help'>Most recent saved analysis timestamp</div></div>",
        unsafe_allow_html=True,
    )

    if not filtered_saved:
        st.markdown("<div class='as-card'><div class='as-muted'>No saved reports match this view. Generate or search again to continue.</div></div>", unsafe_allow_html=True)
    else:
        for item in filtered_saved:
            left, right = st.columns([3, 1])
            reasoning_preview = item.get("result", {}).get("match", {}).get("reasoning", "")
            with left:
                st.markdown(
                    f"<div class='as-saved'><div class='as-saved-role'>{item['role']}</div><div class='as-saved-meta'>{item['saved_at']} • {item['company']} • {item['fit_band']}</div><div class='as-metric-value' style='font-size:1.45rem;margin-top:.45rem'>{item['score']}</div><div class='as-subtle'>{reasoning_preview}</div></div>",
                    unsafe_allow_html=True,
                )
            with right:
                if st.button("Open report", key=f"open_{item['id']}", use_container_width=True):
                    load_report_into_workspace(
                        item["result"],
                        candidate_context=item.get("candidate_context"),
                        role_context=item.get("role_context"),
                        message=f"Loaded saved report for {item['role']} at {item['company']}.",
                    )
                    st.rerun()
                if st.session_state.pending_delete_id == item["id"]:
                    st.warning("Delete this saved report?")
                    confirm_cols = st.columns(2)
                    if confirm_cols[0].button("Confirm delete", key=f"confirm_delete_{item['id']}", use_container_width=True):
                        st.session_state.saved_analyses = delete_saved_analysis(item["id"])
                        st.session_state.pending_delete_id = None
                        st.rerun()
                    if confirm_cols[1].button("Cancel", key=f"cancel_delete_{item['id']}", use_container_width=True):
                        st.session_state.pending_delete_id = None
                        st.rerun()
                else:
                    if st.button("Delete", key=f"delete_{item['id']}", use_container_width=True):
                        st.session_state.pending_delete_id = item["id"]
                        st.rerun()
