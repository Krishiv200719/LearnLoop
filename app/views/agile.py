import altair as alt
import pandas as pd
import streamlit as st

import data
from data import core

data.page_header(
    "Sprint plan",
    "Scrum with 2-week sprints and a team of 5 developers, 1 QA and 1 Product Owner (assumptions; the case study "
    "gives no team data). The Definition of Done requires tests first and 100% branch coverage of the progression "
    "code.")

f = core.velocity_forecast()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Backlog", f"{core.backlog_total()} SP", border=True, help="18 user stories in INVEST form.")
c2.metric("Average velocity", f"{f['average']:.0f} SP", border=True, help="(18 + 17 + 19) ÷ 3")
c3.metric("Remaining", f"{f['remaining']} SP", border=True)
c4.metric("Forecast finish", f"Sprint {f['total_sprints']}", border=True,
          help=f"{f['remaining']} ÷ {f['average']:.0f} = {f['remaining'] / f['average']:.2f} → "
               f"{f['sprints_left']} more sprints.")

st.subheader("Product backlog")
bl = pd.DataFrame([{"ID": s[0], "Story": f"As a {s[1]}, I want {s[2]}, so that {s[3]}.", "SP": s[4],
                    "Priority": s[5], "Sprint": f"S{s[6]}"} for s in sorted(core.BACKLOG, key=lambda x: (x[6], x[0]))])
sprint = st.segmented_control("Sprint", ["All"] + [f"S{i}" for i in range(1, 7)], default="All")
view = bl if sprint in (None, "All") else bl[bl["Sprint"] == sprint]
st.dataframe(view, hide_index=True, width="stretch")

left, right = st.columns(2, gap="large")
with left:
    st.subheader("Sprint 1 burndown")
    bd = pd.DataFrame({"Day": list(range(11)) * 2,
                       "SP remaining": core.ideal_burndown(18, 10) + core.BURNDOWN_ACTUAL,
                       "Line": ["Ideal"] * 11 + ["Actual"] * 11})
    st.altair_chart(alt.Chart(bd).mark_line(point=True).encode(
        x=alt.X("Day:Q", axis=alt.Axis(tickCount=11)), y="SP remaining:Q",
        color=alt.Color("Line:N", scale=alt.Scale(domain=["Ideal", "Actual"], range=[data.MUTED, data.BLUE]),
                        legend=alt.Legend(orient="top", title=None)),
        strokeDash=alt.StrokeDash("Line:N", legend=None, scale=alt.Scale(domain=["Ideal", "Actual"],
                                                                         range=[[5, 4], [1, 0]]))
    ).properties(height=280))
    st.caption("Flat on days 0–1: the TDD red phase, when tests are written before any story can be done.")
with right:
    st.subheader("Planned vs completed")
    sp = core.sprint_points()
    rows = [{"Sprint": f"S{k}", "Kind": "Planned", "SP": v} for k, v in sp.items()]
    rows += [{"Sprint": f"S{i + 1}", "Kind": "Completed", "SP": v} for i, v in enumerate(core.VELOCITIES)]
    vdf = pd.DataFrame(rows)
    bars = alt.Chart(vdf).mark_bar().encode(
        x=alt.X("Sprint:N", axis=alt.Axis(labelAngle=0)), xOffset="Kind:N", y="SP:Q",
        color=alt.Color("Kind:N", scale=alt.Scale(domain=["Planned", "Completed"], range=["#C9D6E3", data.BLUE]),
                        legend=alt.Legend(orient="top", title=None)))
    rule = alt.Chart(pd.DataFrame({"y": [f["average"]]})).mark_rule(strokeDash=[4, 3], color=data.AMBER).encode(y="y")
    st.altair_chart((bars + rule).properties(height=280))
    st.caption("S1 actual; S2–S3 projected. The dashed line is the average velocity.")

st.subheader("Gantt chart")
gt = pd.DataFrame([{"Task": t, "Phase": {"Plan": "Planning and design", "Build": "Development",
                                         "Test": "Testing and release"}[p],
                    "Start": a - 1, "End": b, "Weeks": f"wk {a}–{b}", "Sprints": f"S{(a + 1) // 2}–S{(b + 1) // 2}"}
                   for t, p, a, b in core.GANTT])
order = list(gt["Task"]) + ["Production release"]
phase_scale = alt.Scale(domain=["Planning and design", "Development", "Testing and release"],
                        range=["#7F77DD", data.BLUE, data.AMBER])
y = alt.Y("Task:N", sort=order, title=None, axis=alt.Axis(labelLimit=260))
sprints = alt.Chart(pd.DataFrame({"s": [2, 6, 10], "e": [4, 8, 12]})).mark_rect(color="#F2F5F9").encode(x="s:Q", x2="e:Q")
bars = alt.Chart(gt).mark_bar(cornerRadius=3, height=16).encode(
    x=alt.X("Start:Q", title="Week", scale=alt.Scale(domain=[0, 12]),
            axis=alt.Axis(values=list(range(13)), labelExpr="datum.value == 0 ? '' : 'W' + datum.value")),
    x2="End:Q", y=y, color=alt.Color("Phase:N", scale=phase_scale, legend=alt.Legend(orient="top", title=None, labelLimit=200, columnPadding=24)),
    tooltip=["Task", "Phase", "Weeks", "Sprints"])
ms = alt.Chart(pd.DataFrame({"Task": ["Production release"], "x": [core.RELEASE_WEEK - 0.5],
                             "Week": [f"end of week {core.RELEASE_WEEK}"]})).mark_point(
    shape="diamond", size=180, filled=True, color="#B03A2E").encode(x="x:Q", y=y, tooltip=["Task", "Week"])
st.altair_chart((sprints + bars + ms).properties(height=420))
st.caption("Proposed plan (assumption: the case study gives no dates). Shaded bands are sprints 2, 4 and 6. "
           "Critical path: SRS → streak counter → level progression → explanations → dashboards → pilot → release.")
