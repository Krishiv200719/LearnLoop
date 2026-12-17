"""LearnLoop: Adaptive Assessment Platform (Case Study 40).

Run from the project folder:  streamlit run app/streamlit_app.py
"""
import streamlit as st

import data

st.set_page_config(page_title="LearnLoop · Adaptive Assessment", page_icon=":material/school:", layout="wide")
data.style()
db = data.get_db()

pages = {
    "": [
        st.Page("views/overview.py", title="Overview", icon=":material/dashboard:", default=True),
    ],
    "Use it": [
        st.Page("views/practice.py", title="Student session", icon=":material/edit_note:"),
        st.Page("views/teacher.py", title="Teacher view", icon=":material/fact_check:"),
        st.Page("views/parent.py", title="Parent view", icon=":material/family_restroom:"),
    ],
    "Engineering": [
        st.Page("views/quality.py", title="Tests & quality", icon=":material/verified:"),
        st.Page("views/agile.py", title="Sprint plan", icon=":material/timeline:"),
    ],
    "Project": [
        st.Page("views/about.py", title="About", icon=":material/info:"),
    ],
}
nav = st.navigation(pages)

with st.sidebar:
    st.markdown("**LearnLoop** · Case Study 40")
    st.divider()
    m = data.metrics(db)
    st.caption(f"Sample data: {m['students']} fictional students in 4 schools, {m['attempts']:,} answers.\n\n"
               "Every level change runs through `prototype/learnloop_core.py`, the rule engine covered by "
               "50 automated tests and 10 BDD scenarios.")
    if st.button("Reset sample data", icon=":material/restart_alt:", width="stretch"):
        data.reset_db()
        st.rerun()

nav.run()
