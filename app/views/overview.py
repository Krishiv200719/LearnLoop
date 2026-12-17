import altair as alt
import pandas as pd
import streamlit as st

import data
from data import core

db = data.get_db()
m = data.metrics(db)
df = data.students_df(db)

data.page_header(
    "LearnLoop",
    "Is every student working at the right difficulty, and can we show why? **LearnLoop** adapts question "
    "difficulty from level 1 to 8: **3 correct in a row** moves a student up, **2 incorrect in a row** moves them "
    "down, and a skipped question counts as neither. Every change is recorded and explained to teachers and "
    "parents.")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Students", m["students"], border=True, help="4 schools × 2 classes × 30 students (fictional sample).")
c2.metric("Answers recorded", f"{m['attempts']:,}", border=True)
c3.metric("Average level", m["avg_level"], border=True, help="Current level, averaged over all students.")
c4.metric("Decision records", f"{m['records']:,}", border=True,
          help="One per level change or bound hit (SRS TR-1). Each has a teacher and a parent explanation.")
st.markdown(f'<p class="ll-note">{m["rises"]} moves up, {m["falls"]} moves down, {m["bounds"]} times a student '
            f'was already at level 1 or 8. Every student\'s levels can be recomputed by hand from their answer '
            f'list (TR-3).</p>', unsafe_allow_html=True)

left, right = st.columns([1.05, 1], gap="large")
with left:
    st.subheader("Where students are now")
    st.caption("Current difficulty level across all students. Starting level was 4 for everyone; the spread shows "
               "the system adapting to each student.")
    by = df.groupby(["Level", "Class"]).size().reset_index(name="Students")
    chart = alt.Chart(by).mark_bar().encode(
        x=alt.X("Level:O", title="Difficulty level", scale=alt.Scale(domain=list(range(1, 9))),
                axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Students:Q", title="Students"),
        color=alt.Color("Class:N", scale=alt.Scale(range=[data.BLUE, "#8FB1D1"]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=["Level", "Class", "Students"]).properties(height=300)
    st.altair_chart(chart)

with right:
    st.subheader("Why levels changed")
    st.caption("All decision records by the rule that triggered them.")
    rules = pd.DataFrame([{"Rule": d.rule} for s in db["students"].values() for d in s["session"].decisions])
    cnt = rules.value_counts("Rule").reset_index(name="Records")
    bars = alt.Chart(cnt).mark_bar().encode(
        y=alt.Y("Rule:N", sort="-x", title=None),
        x=alt.X("Records:Q", title="Decision records"),
        color=alt.Color("Rule:N", scale=alt.Scale(domain=list(data.RULE_COLORS), range=list(data.RULE_COLORS.values())),
                        legend=None),
        tooltip=["Rule", "Records"])
    labels = bars.mark_text(align="left", dx=4).encode(text="Records:Q")
    st.altair_chart((bars + labels).properties(height=300))

st.subheader("Students who moved most recently")
recent = df[df["Last change"] != "—"].sort_values("Attempts", ascending=False)
st.dataframe(recent[["Student", "School", "Class", "Level", "Last change", "Last rule", "Accuracy %"]].head(10),
             hide_index=True, width="stretch",
             column_config={"Level": st.column_config.ProgressColumn("Level", min_value=1, max_value=8, format="%d"),
                            "Accuracy %": st.column_config.NumberColumn(format="%.1f%%")})
a, b = st.columns(2)
a.page_link("views/practice.py", label="Try a student session yourself", icon=":material/arrow_forward:")
b.page_link("views/teacher.py", label="Inspect a student as a teacher", icon=":material/arrow_forward:")
