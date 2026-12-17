import altair as alt
import streamlit as st

import data
from data import core

db = data.get_db()
data.page_header(
    "Teacher view",
    "Teachers do not have to trust LearnLoop blindly. For any student you can see every answer in order, the "
    "level it was answered at, and every **decision record**. You can then check each level change by hand against "
    "the three rules: up after 3 correct in a row, down after 2 incorrect, skips don't count.")

df = data.students_df(db)
c1, c2, c3 = st.columns([1.3, .8, 1.6])
school = c1.selectbox("School", data.SCHOOLS)
cls = c2.selectbox("Class", data.CLASSES, format_func=lambda c: f"{c} · {data.TEACHERS[c]}")
roster = df[(df["School"] == school) & (df["Class"] == cls)].sort_values("Student")
sid = c3.selectbox("Student", roster["ID"], format_func=lambda i: roster.set_index("ID").loc[i, "Student"])
s = db["students"][sid]
sess = s["session"]
item_lookup = {i.id: i for i in db["items"]}
adf = data.attempts_df(db, item_lookup, sess)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Current level", sess.level, border=True)
k2.metric("Answers", len(sess.attempts), border=True)
k3.metric("Decision records", len(sess.decisions), border=True)
ok = data.replay_ok(sess)
k4.metric("Hand check (TR-3)", "Matches" if ok else "MISMATCH", border=True,
          help="Re-applies the rules to the answer list and compares with the levels LearnLoop showed.")

st.subheader(f"{s['name']}: level over time")
base = alt.Chart(adf).encode(x=alt.X("#:Q", title="Answer number"))
line = base.mark_line(interpolate="step-after", color=data.INK).encode(
    y=alt.Y("Level after:Q", title="Level", scale=alt.Scale(domain=[1, 8]), axis=alt.Axis(tickCount=8)))
pts = base.transform_filter(alt.datum.Rule != "").mark_point(filled=True, size=70).encode(
    y="Level after:Q", color=alt.Color("Rule:N", scale=alt.Scale(domain=list(data.RULE_COLORS),
                                                                range=list(data.RULE_COLORS.values())),
                                       legend=alt.Legend(orient="top", title=None)),
    tooltip=["#", "Rule", "Answered at level", "Level after"])
st.altair_chart((line + pts).properties(height=240))

left, right = st.columns([1.15, 1], gap="large")
with left:
    st.subheader("Every answer, in order")
    st.caption("Skipped answers are listed but do not count (R5). The Rule column marks the answer that triggered "
               "a decision.")
    st.dataframe(adf, hide_index=True, width="stretch", height=420)
with right:
    st.subheader("Decision records")
    if not sess.decisions:
        st.info("No level decisions yet for this student.")
    for d in reversed(sess.decisions):
        t = core.Transition(core.Outcome.CORRECT, d.level_before, d.level_after, d.rule)
        st.markdown(f"{data.pill(d.rule, data.RULE_COLORS[d.rule])} &nbsp; answer #{d.attempt_number}: "
                    f"{core.explain_teacher(t, d.trigger_attempts)}", unsafe_allow_html=True)
