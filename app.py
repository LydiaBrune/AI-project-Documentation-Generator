"""Streamlit app for generating AI-powered project documentation."""

from __future__ import annotations

import json
from pathlib import Path
import time
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components

from docx_generator import generate_documentation_docx
from file_utils import (
    ensure_generated_docs_dir,
    infer_details_from_text,
    read_uploaded_text,
    sanitize_filename,
    save_markdown_sections,
)
from gemini_client import DEFAULT_MODEL, GeminiClient, GeminiConfigurationError, GeminiGenerationError
from pdf_generator import generate_documentation_pdf
from prompts import DOCUMENTATION_SECTIONS, build_project_context, build_section_prompt


SECTION_LABELS = {section.key: section.title for section in DOCUMENTATION_SECTIONS}
SECTION_FILENAMES = {section.key: section.filename for section in DOCUMENTATION_SECTIONS}


def main() -> None:
    st.set_page_config(
        page_title="AI Project Documentation Generator",
        page_icon="DOC",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    apply_theme()
    initialize_state()

    render_sidebar()
    render_header()
    render_input_panel()
    render_generated_output()


def initialize_state() -> None:
    defaults = {
        "project_name": "",
        "project_description": "",
        "features": "",
        "tech_stack": "",
        "uploaded_context": "",
        "generated_sections": {},
        "last_saved_paths": [],
        "last_pdf_bytes": b"",
        "last_docx_bytes": b"",
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def apply_theme() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background: #f7f9fc;
            color: #182230;
        }
        .main .block-container {
            padding-top: 2rem;
            max-width: 1220px;
        }
        [data-testid="stSidebar"] {
            background: #102030;
        }
        [data-testid="stSidebar"] * {
            color: #f5f7fa;
        }
        .app-title {
            display: flex;
            align-items: center;
            gap: 0.85rem;
            margin-bottom: 0.4rem;
        }
        .logo-box {
            width: 46px;
            height: 46px;
            border-radius: 8px;
            background: linear-gradient(135deg, #1f4e79 0%, #2da44e 100%);
            color: white;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            letter-spacing: 0;
        }
        .subtitle {
            color: #52616f;
            font-size: 1rem;
            margin-bottom: 1.5rem;
        }
        .status-pill {
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            padding: 0.3rem 0.7rem;
            background: #e9f5ee;
            color: #176b36;
            font-size: 0.85rem;
            font-weight: 600;
            margin-bottom: 1rem;
        }
        .section-card {
            border: 1px solid #d9e2ec;
            background: #ffffff;
            border-radius: 8px;
            padding: 1rem;
            margin-bottom: 1rem;
        }
        .small-muted {
            color: #697586;
            font-size: 0.9rem;
        }
        div.stButton > button,
        div.stFormSubmitButton > button,
        div.stDownloadButton > button {
            border-radius: 7px;
            font-weight: 650;
        }
        div[data-baseweb="input"] > div,
        div[data-baseweb="textarea"] > div,
        input,
        textarea {
            background-color: #eaf6ff !important;
            border-color: #b8daf2 !important;
            color: #102030 !important;
        }
        div[data-baseweb="input"]:focus-within > div,
        div[data-baseweb="textarea"]:focus-within > div {
            border-color: #7cbde8 !important;
            box-shadow: 0 0 0 2px rgba(124, 189, 232, 0.25) !important;
        }
        input::placeholder,
        textarea::placeholder {
            color: #5e7890 !important;
            opacity: 1 !important;
        }
        [data-testid="stAppViewContainer"] label,
        [data-testid="stAppViewContainer"] label p,
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"],
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] p {
            color: #102030 !important;
            font-weight: 650 !important;
        }
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] label p,
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"],
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
            color: #f5f7fa !important;
            font-weight: 650 !important;
        }
        input,
        textarea {
            caret-color: #102030 !important;
        }
        div.stButton > button,
        div.stFormSubmitButton > button {
            position: relative;
            overflow: hidden;
            background: #d9efff !important;
            border: 1px solid #9fd0f3 !important;
            color: #102030 !important;
            box-shadow: 0 1px 2px rgba(16, 32, 48, 0.08);
            transition: background 140ms ease, border-color 140ms ease, box-shadow 140ms ease,
                transform 140ms ease;
        }
        div.stButton > button::after,
        div.stFormSubmitButton > button::after {
            content: "";
            position: absolute;
            inset: -45% auto auto -35%;
            width: 70%;
            height: 190%;
            transform: rotate(24deg) translateX(-120%);
            background: linear-gradient(
                90deg,
                rgba(255, 255, 255, 0),
                rgba(255, 255, 255, 0.72),
                rgba(255, 255, 255, 0)
            );
            transition: transform 420ms ease;
        }
        div.stButton > button:hover,
        div.stFormSubmitButton > button:hover {
            background: #c8e8ff !important;
            border-color: #79bee9 !important;
            box-shadow: 0 6px 14px rgba(85, 155, 202, 0.22);
        }
        div.stButton > button:hover::after,
        div.stFormSubmitButton > button:hover::after {
            transform: rotate(24deg) translateX(230%);
        }
        div.stButton > button:active,
        div.stFormSubmitButton > button:active {
            background: #8dcdf6 !important;
            border-color: #4fa9df !important;
            transform: translateY(1px);
            box-shadow: 0 2px 6px rgba(45, 126, 180, 0.2);
        }
        textarea {
            font-family: "Source Code Pro", Consolas, monospace;
            font-size: 0.92rem !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown("### AI Project Docs")
        st.markdown('<div class="logo-box">DOC</div>', unsafe_allow_html=True)
        st.write("")
        model_name = st.text_input(
            "Gemini model",
            value=st.session_state.get("model_name", DEFAULT_MODEL),
            placeholder=f"Example: {DEFAULT_MODEL}",
            help="Use a Gemini text-generation model available to your API key.",
        )
        st.session_state["model_name"] = model_name.strip() or DEFAULT_MODEL
        st.caption(
            "If the selected model is busy, the app automatically tries Gemini Flash fallback models."
        )

        st.divider()
        uploaded_file = st.file_uploader(
            "Upload project notes",
            type=["txt", "md"],
            help="Upload a .txt or .md file to enrich the generated documentation.",
        )

        if uploaded_file:
            try:
                uploaded_text = read_uploaded_text(uploaded_file)
                st.session_state["uploaded_context"] = uploaded_text
                st.success(f"Loaded {uploaded_file.name}")
                with st.expander("Preview uploaded content"):
                    st.text(uploaded_text[:2500])
                if st.button("Extract details from file", use_container_width=True):
                    extracted = infer_details_from_text(uploaded_text)
                    for state_key, value in extracted.items():
                        if value:
                            st.session_state[state_key] = value
                    st.success("Project fields updated from uploaded file.")
            except Exception as exc:
                st.error(f"Unable to read upload: {exc}")
        else:
            st.session_state["uploaded_context"] = ""

        st.divider()
        st.caption("Generated Markdown, PDF, and DOCX files are saved in `generated_docs/`.")


def render_header() -> None:
    st.markdown(
        """
        <div class="app-title">
          <div class="logo-box">AI</div>
          <div>
            <h1 style="margin: 0;">AI Project Documentation Generator</h1>
          </div>
        </div>
        <div class="subtitle">
          Generate polished README, user guide, test cases, deployment, and architecture documentation with Gemini.
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state["generated_sections"]:
        st.markdown('<div class="status-pill">Documentation ready for review and export</div>', unsafe_allow_html=True)


def render_input_panel() -> None:
    left, right = st.columns([0.95, 1.05], gap="large")

    with left:
        st.subheader("Project Details")
        with st.form("project_details_form"):
            project_name = st.text_input(
                "Project Name",
                key="project_name",
                max_chars=120,
                placeholder="Example: Customer Support Ticket Analyzer",
            )
            project_description = st.text_area(
                "Project Description",
                key="project_description",
                height=140,
                placeholder=(
                    "Describe the problem the project solves, target users, main workflows, "
                    "and business or technical goals."
                ),
            )
            features = st.text_area(
                "Features",
                key="features",
                height=150,
                placeholder=(
                    "Example:\n"
                    "- User authentication\n"
                    "- Ticket categorization\n"
                    "- Analytics dashboard\n"
                    "- Admin reporting"
                ),
                help="List one feature per line for best results.",
            )
            tech_stack = st.text_input(
                "Tech Stack",
                key="tech_stack",
                placeholder="Example: Python, Streamlit, PostgreSQL, Docker, Gemini API",
                help="Example: Python, Streamlit, PostgreSQL, Docker",
            )
            submitted = st.form_submit_button("Generate Documentation", use_container_width=True)

        if submitted:
            generate_documentation(project_name, project_description, features, tech_stack)

    with right:
        st.subheader("Generation Scope")
        st.markdown(
            """
            <div class="section-card">
              <strong>Output package</strong>
              <p class="small-muted">
                README, User Guide, Test Cases, Deployment Guide, and Architecture Overview are generated as editable Markdown sections and combined into a formatted PDF.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.info(
            "A valid `GEMINI_API_KEY` in `.env` is required for generation. Uploaded text is included as project context."
        )
        if st.session_state["last_saved_paths"]:
            with st.expander("Last saved files"):
                for path in st.session_state["last_saved_paths"]:
                    st.code(str(path), language="text")


def generate_documentation(
    project_name: str,
    project_description: str,
    features: str,
    tech_stack: str,
) -> None:
    validation_errors = validate_inputs(project_name, project_description, features, tech_stack)
    if validation_errors:
        for error in validation_errors:
            st.error(error)
        return

    try:
        client = GeminiClient(model_name=st.session_state["model_name"])
    except GeminiConfigurationError as exc:
        st.error(str(exc))
        return

    project_context = build_project_context(
        project_name=project_name,
        project_description=project_description,
        features=features,
        tech_stack=tech_stack,
        uploaded_context=st.session_state.get("uploaded_context", ""),
    )

    progress = st.progress(0, text="Preparing Gemini requests...")
    generated: dict[str, str] = {}

    with st.status("Generating documentation", expanded=True) as status:
        for index, section in enumerate(DOCUMENTATION_SECTIONS, start=1):
            st.write(f"Generating {section.title}...")
            try:
                prompt = build_section_prompt(section.key, project_context)
                generated[section.key] = client.generate_text(prompt)
                if client.last_model_used and client.last_model_used != client.settings.model_name:
                    st.write(f"Used fallback model `{client.last_model_used}` for {section.title}.")
            except GeminiGenerationError as exc:
                status.update(label="Generation failed", state="error")
                st.error(f"{section.title} could not be generated: {exc}")
                return
            progress.progress(index / len(DOCUMENTATION_SECTIONS), text=f"Generated {section.title}")
        status.update(label="Documentation generated", state="complete")

    st.session_state["generated_sections"] = generated
    persist_outputs(project_name, generated)
    st.success("Documentation generated successfully.")


def validate_inputs(project_name: str, project_description: str, features: str, tech_stack: str) -> list[str]:
    errors: list[str] = []
    if not project_name.strip():
        errors.append("Project Name is required.")
    if len(project_description.strip()) < 20:
        errors.append("Project Description should be at least 20 characters.")
    if len(features.strip()) < 10:
        errors.append("Features should include at least one meaningful feature.")
    if len(tech_stack.strip()) < 2:
        errors.append("Tech Stack is required.")
    return errors


def persist_outputs(project_name: str, sections: dict[str, str]) -> None:
    written_paths = save_markdown_sections(project_name, sections, SECTION_FILENAMES)
    output_dir = ensure_generated_docs_dir() / sanitize_filename(project_name)
    export_paths = []

    for key, content in sections.items():
        section_name = SECTION_LABELS[key]
        section_stem = Path(SECTION_FILENAMES[key]).stem
        section_pdf_path = output_dir / f"{section_stem}.pdf"
        section_docx_path = output_dir / f"{section_stem}.docx"
        generate_documentation_pdf(project_name, {section_name: content}, section_pdf_path)
        generate_documentation_docx(project_name, {section_name: content}, section_docx_path)
        export_paths.extend([section_pdf_path, section_docx_path])

    complete_pdf_path = output_dir / "PROJECT_DOCUMENTATION.pdf"
    complete_docx_path = output_dir / "PROJECT_DOCUMENTATION.docx"
    pdf_sections = {SECTION_LABELS[key]: value for key, value in sections.items()}
    pdf_bytes = generate_documentation_pdf(project_name, pdf_sections, complete_pdf_path)
    docx_bytes = generate_documentation_docx(project_name, pdf_sections, complete_docx_path)

    st.session_state["last_saved_paths"] = [
        str(path) for path in [*written_paths, *export_paths, complete_pdf_path, complete_docx_path]
    ]
    st.session_state["last_pdf_bytes"] = pdf_bytes
    st.session_state["last_docx_bytes"] = docx_bytes


def render_generated_output() -> None:
    sections = st.session_state.get("generated_sections", {})
    if not sections:
        return

    st.divider()
    st.subheader("Review, Edit, and Export")

    tabs = st.tabs([SECTION_LABELS[section.key] for section in DOCUMENTATION_SECTIONS])
    for tab, section in zip(tabs, DOCUMENTATION_SECTIONS):
        with tab:
            state_key = f"edited_{section.key}"
            if state_key not in st.session_state:
                st.session_state[state_key] = sections.get(section.key, "")
            edited = st.text_area(
                SECTION_LABELS[section.key],
                key=state_key,
                height=420,
                placeholder="Generated Markdown will appear here for editing.",
                label_visibility="collapsed",
            )
            section_base = Path(section.filename).stem
            section_pdf = generate_documentation_pdf(project_name_for_downloads(), {section.title: edited})
            section_docx = generate_documentation_docx(project_name_for_downloads(), {section.title: edited})
            controls = st.columns([1, 1, 1, 1], gap="small")
            with controls[0]:
                copy_button(edited, f"Copy {section.title}", f"copy_{section.key}")
            with controls[1]:
                download_with_progress(
                    "Download Markdown",
                    data=edited.encode("utf-8"),
                    file_name=section.filename,
                    mime="text/markdown",
                    key=f"{section.key}_md",
                )
            with controls[2]:
                download_with_progress(
                    "Download PDF",
                    data=section_pdf,
                    file_name=f"{section_base}.pdf",
                    mime="application/pdf",
                    key=f"{section.key}_pdf",
                )
            with controls[3]:
                download_with_progress(
                    "Download DOCX",
                    data=section_docx,
                    file_name=f"{section_base}.docx",
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "wordprocessingml.document"
                    ),
                    key=f"{section.key}_docx",
                )

    edited_sections = {
        section.key: st.session_state.get(f"edited_{section.key}", sections.get(section.key, ""))
        for section in DOCUMENTATION_SECTIONS
    }

    export_pdf_col, export_docx_col, save_col = st.columns([1, 1, 1], gap="small")
    project_name = st.session_state.get("project_name", "project-documentation")
    with save_col:
        if st.button("Save Edited Files", use_container_width=True):
            persist_outputs(project_name, edited_sections)
            st.success("Edited files saved.")

    with export_pdf_col:
        pdf_sections = {SECTION_LABELS[key]: value for key, value in edited_sections.items()}
        pdf_bytes = generate_documentation_pdf(project_name, pdf_sections)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M")
        filename = f"{sanitize_filename(project_name)}-documentation-{timestamp}.pdf"
        download_with_progress(
            "Download Complete PDF",
            data=pdf_bytes,
            file_name=filename,
            mime="application/pdf",
            key="complete_pdf",
        )

    with export_docx_col:
        docx_sections = {SECTION_LABELS[key]: value for key, value in edited_sections.items()}
        docx_bytes = generate_documentation_docx(project_name, docx_sections)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M")
        filename = f"{sanitize_filename(project_name)}-documentation-{timestamp}.docx"
        download_with_progress(
            "Download Complete DOCX",
            data=docx_bytes,
            file_name=filename,
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            key="complete_docx",
        )


def project_name_for_downloads() -> str:
    """Return a safe project name for generated in-memory downloads."""

    return st.session_state.get("project_name", "").strip() or "Project Documentation"


def download_with_progress(
    label: str,
    data: bytes,
    file_name: str,
    mime: str,
    key: str,
) -> None:
    """Render a download button with an in-app completion progress indicator."""

    clicked = st.download_button(
        label,
        data=data,
        file_name=file_name,
        mime=mime,
        use_container_width=True,
        key=f"download_{key}",
    )
    if clicked:
        progress_slot = st.empty()
        message_slot = st.empty()
        for percent in range(0, 101, 10):
            progress_slot.progress(percent, text=f"Downloading {file_name}... {percent}%")
            time.sleep(0.025)
        message_slot.success("Something's cooked, check it while it's hot!")


def copy_button(text: str, label: str, key: str) -> None:
    payload = json.dumps(text)
    button_id = f"copy-button-{key}"
    components.html(
        f"""
        <button id="{button_id}" style="
            width: 100%;
            border: 1px solid #c7d1db;
            background: #ffffff;
            border-radius: 7px;
            padding: 0.45rem 0.6rem;
            font-weight: 650;
            cursor: pointer;
            color: #182230;
        ">{label}</button>
        <script>
        const button = document.getElementById("{button_id}");
        button.addEventListener("click", async () => {{
            try {{
                await navigator.clipboard.writeText({payload});
                button.innerText = "Copied";
                setTimeout(() => button.innerText = {json.dumps(label)}, 1400);
            }} catch (error) {{
                button.innerText = "Select text to copy";
                setTimeout(() => button.innerText = {json.dumps(label)}, 1800);
            }}
        }});
        </script>
        """,
        height=42,
    )


if __name__ == "__main__":
    main()
