"""Streamlit interface for the Resume Keyword Extractor."""
import csv
import io
import json
import logging
from pathlib import Path

import streamlit as st

from nlp.analyzer import analyze
from nlp.reader import read_file


st.set_page_config(
    page_title="Resume Keyword Extractor",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(ellipse at 85% 0%, rgba(99, 102, 241, .11), transparent 34rem),
            #f6f7fb;
    }
    [data-testid="stHeader"] { background: transparent; }
    .hero {
        padding: 1.6rem 1.8rem;
        margin: .5rem 0 1.4rem;
        border-radius: 20px;
        color: white;
        background: linear-gradient(120deg, #1e1b4b, #4338ca 62%, #6366f1);
        box-shadow: 0 12px 30px rgba(49, 46, 129, .18);
    }
    .hero h1 { margin: 0; font-size: 2rem; letter-spacing: -.03em; }
    .hero p { margin: .35rem 0 0; color: #e0e7ff; }
    div[data-testid="stMetric"] {
        padding: 1rem;
        border: 1px solid #e1e5ef;
        border-radius: 14px;
        background: white;
        box-shadow: 0 6px 18px rgba(30, 41, 89, .05);
    }
    div[data-testid="stMetricLabel"] p {
        color: #69728a;
        font-weight: 650;
    }
    div[data-testid="stMetricValue"] { color: #4f46e5; }
    div[data-testid="stForm"] {
        padding: 1rem;
        border: 1px solid #e1e5ef;
        border-radius: 16px;
        background: rgba(255, 255, 255, .9);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="hero"><h1>Resume Keyword Extractor</h1>'
    '<p>Discover your strengths and see how your resume fits a role.</p></div>',
    unsafe_allow_html=True,
)

if "resume_upload_version" not in st.session_state:
    st.session_state["resume_upload_version"] = 0

with st.sidebar:
    st.subheader("Analysis settings")
    top_n = st.slider("Number of keywords", min_value=5, max_value=40, value=20)
    st.caption("PDF, DOCX and TXT are supported. Files are processed in memory.")
    if st.button("Load sample", use_container_width=True):
        sample_dir = Path(__file__).resolve().parent / "samples"
        st.session_state["resume_upload_version"] += 1
        st.session_state["resume_text"] = (sample_dir / "sample_resume.txt").read_text(
            encoding="utf-8"
        )
        st.session_state["job_description"] = (sample_dir / "sample_job.txt").read_text(
            encoding="utf-8"
        )

if "resume_text" not in st.session_state:
    st.session_state["resume_text"] = ""
if "job_description" not in st.session_state:
    st.session_state["job_description"] = ""

with st.form("resume_analysis"):
    resume_column, job_column = st.columns(2, gap="large")
    with resume_column:
        st.subheader("Your resume")
        uploaded_file = st.file_uploader(
            "Upload a PDF, DOCX or TXT file (max 5 MB)",
            type=["pdf", "docx", "txt"],
            key=f"resume_file_{st.session_state['resume_upload_version']}",
        )
        resume_text = st.text_area(
            "Or paste your resume",
            height=230,
            placeholder="Paste resume text here",
            key="resume_text",
        )
    with job_column:
        st.subheader("Job description")
        job_description = st.text_area(
            "Optional — paste a job description to calculate job fit",
            height=306,
            placeholder="Paste job description here",
            key="job_description",
        )
    submitted = st.form_submit_button(
        "Analyze resume",
        type="primary",
        use_container_width=True,
    )

if submitted:
    try:
        if uploaded_file is not None:
            if uploaded_file.size > 5 * 1024 * 1024:
                st.error("File is larger than 5 MB.")
                st.stop()
            text = read_file(uploaded_file.name, uploaded_file.getvalue())
        else:
            text = resume_text

        if len(text.split()) < 10:
            st.error(
                "Not enough text found. Upload a resume or paste at least 10 words. "
                "Scanned (image-only) PDFs are not supported."
            )
            st.stop()
        result = analyze(text, job_description, top_n)
    except ValueError as error:
        st.error(str(error))
        st.stop()
    except Exception:
        logging.getLogger(__name__).exception("analysis failed")
        st.error("Could not read this file. It may be damaged or password protected.")
        st.stop()

    st.divider()
    st.header("Your analysis")
    skill_count = sum(len(items) for items in result["skills"].values())
    metrics = st.columns(4 if result["match"] else 3)
    metric_index = 0
    if result["match"]:
        metrics[metric_index].metric("Job match", f'{result["match"]["score"]}%')
        metric_index += 1
    metrics[metric_index].metric("Resume quality", f'{result["quality"]["score"]}/100')
    metrics[metric_index + 1].metric("Skills found", skill_count)
    metrics[metric_index + 2].metric("Words", result["stats"]["words"])

    details_column, skills_column = st.columns(2, gap="large")
    with details_column:
        with st.container(border=True):
            st.subheader("Candidate details")
            st.write(f'**Name:** {result["name"] or "Not found"}')
            st.write(f'**Email:** {result["contacts"]["email"] or "Not found"}')
            st.write(f'**Phone:** {result["contacts"]["phone"] or "Not found"}')
            st.write(f'**LinkedIn:** {result["contacts"]["linkedin"] or "Not found"}')
            st.write(f'**GitHub:** {result["contacts"]["github"] or "Not found"}')
            st.write(f'**Experience:** {result["experience_years"] or "Not found"}')
            st.write(f'**Education:** {"; ".join(result["education"]) or "Not found"}')
            st.write(f'**Sections:** {", ".join(result["sections"]) or "Not found"}')
    with skills_column:
        with st.container(border=True):
            st.subheader("Skills found")
            if skill_count:
                for category, skills in result["skills"].items():
                    if skills:
                        st.markdown(f"**{category}**")
                        st.write(" · ".join(skills))
            else:
                st.info("No skills from the dictionary were found.")

    if result["match"]:
        match = result["match"]
        with st.container(border=True):
            st.subheader("Job match")
            st.caption(
                f'Skill coverage: {match["skill_coverage"] if match["skill_coverage"] is not None else "n/a"}'
                f'%  ·  Keyword coverage: {match["keyword_coverage"]}%'
                f'  ·  Cosine similarity: {match["cosine_similarity"]}'
            )
            match_columns = st.columns(2)
            with match_columns[0]:
                st.markdown("**Matched skills**")
                st.write(", ".join(match["matched_skills"]) or "None")
                st.markdown("**Job keywords found**")
                st.write(", ".join(match["matched_keywords"]) or "None")
            with match_columns[1]:
                st.markdown("**Missing skills**")
                st.write(", ".join(match["missing_skills"]) or "None")
                st.markdown("**Job keywords not found**")
                st.write(", ".join(match["missing_keywords"]) or "None")

    with st.container(border=True):
        st.subheader("Top keywords")
        st.dataframe(result["keywords"], use_container_width=True, hide_index=True)
        csv_buffer = io.StringIO()
        writer = csv.DictWriter(
            csv_buffer,
            fieldnames=["keyword", "score", "tfidf", "textrank", "rake", "count"],
        )
        writer.writeheader()
        writer.writerows(result["keywords"])
        download_column, _ = st.columns(2)
        with download_column:
            st.download_button(
                "Download keywords CSV",
                data=csv_buffer.getvalue(),
                file_name="keywords.csv",
                mime="text/csv",
                use_container_width=True,
            )
            st.download_button(
                "Download analysis JSON",
                data=json.dumps(result, indent=2),
                file_name="analysis.json",
                mime="application/json",
                use_container_width=True,
            )

    with st.container(border=True):
        st.subheader("Resume quality checklist")
        for check in result["quality"]["checks"]:
            icon = "✅" if check["passed"] else "⚠️"
            st.write(f'{icon} {check["label"]}' + (f': {check["tip"]}' if not check["passed"] else ""))

    with st.expander("View extracted text"):
        st.text(result["text"])

st.caption("Files are processed in memory and not saved.")
