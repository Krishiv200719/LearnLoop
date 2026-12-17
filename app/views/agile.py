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
