import os

import streamlit as st

import data

data.page_header(
    "About",
    "LearnLoop is the frontend for **Case Study 40: Adaptive Assessment Platform for 200 Schools** (Software "
    "Engineering & Project Management, B.Tech CSE, Semester III).")

st.subheader("How it is built")
st.markdown(
    "- **Rules:** `prototype/learnloop_core.py` implements the progression rules R1–R5, scoring, item selection, "
    "decision records, explanations and the project calculations. `prototype/test_learnloop.py` covers it with 50 "
    "automated tests (100% branch coverage) and `prototype/features/` holds 10 BDD scenarios.\n"
    "- **Data:** 240 fictional students in 4 fictional schools, each simulated through the real rule engine. "
    "Changes last for your browser session; *Reset sample data* restores the sample.\n"
    "- **Stack:** Python, Streamlit, Altair, pandas.")

st.subheader("Progression rules enforced")
st.dataframe([
    {"Rule": "R1", "Description": "3 correct in a row raises difficulty one level", "Tests": "TC-06..08, TC-15"},
    {"Rule": "R2", "Description": "2 incorrect in a row lowers it one level", "Tests": "TC-09..10, TC-16"},
    {"Rule": "R3", "Description": "A level change resets the streak", "Tests": "TC-13, TC-14"},
    {"Rule": "R4", "Description": "Difficulty is bounded 1–8 (at a bound the streak still resets)", "Tests": "TC-20..32"},
    {"Rule": "R5", "Description": "A skipped question counts as neither", "Tests": "TC-04, TC-17..19"},
], hide_index=True, width="stretch")

st.subheader("Project deliverables")
st.markdown("The report holds all six deliverables: the TDD evidence pack, SRS, design pack, quality metrics, agile "
            "artefacts, and BDD scenarios with the pipeline design. The study guide explains the project in plain "
            "language.")
downloads = [("Download the project report", "LearnLoop Project Report.pdf"),
             ("Download the study guide", "LearnLoop Study Guide.pdf")]
cols = st.columns(len(downloads))
for col, (label, name) in zip(cols, downloads):
    path = os.path.join(data.ROOT, name)
    if os.path.exists(path):
        with open(path, "rb") as f:
            col.download_button(label, f, file_name=name, mime="application/pdf", icon=":material/download:")

st.subheader("Diagrams")
diag = {"State: levels": "uml_state_difficulty.png", "State: streak": "uml_state_streak.png",
        "Class": "uml_class.png", "Use case": "uml_usecase.png", "Sequence": "uml_sequence_answer.png",
        "Activity": "uml_activity_answer.png", "Pipeline": "ci_pipeline.png",
        "Gantt": "agile_gantt.png"}
pick = st.segmented_control("Diagram", list(diag), default="State: levels")
st.image(os.path.join(data.DIAGRAMS, diag[pick or "State: levels"]))

st.caption("Run locally: `pip install -r requirements.txt` then `streamlit run app/streamlit_app.py`.")
