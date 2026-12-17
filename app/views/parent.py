import streamlit as st

import data
from data import core

db = data.get_db()
data.page_header(
    "Parent view",
    "Why did my child get easier questions? Each change in difficulty is explained in plain words: what happened, "
    "how many answers in a row caused it, and the old and new level. No technical terms (SRS TR-4).")

df = data.students_df(db).sort_values("Student")
sid = st.selectbox("Your child", df["ID"], format_func=lambda i: f"{df.set_index('ID').loc[i, 'Student']} · "
                   f"{df.set_index('ID').loc[i, 'School']}, class {df.set_index('ID').loc[i, 'Class']}")
s = db["students"][sid]
sess = s["session"]
first = s["name"].split()[0]

c1, c2 = st.columns([1, 2], gap="large")
with c1:
    st.markdown("**Working at level**")
    st.markdown(f'<div class="ll-level">{sess.level}</div>', unsafe_allow_html=True)
    st.markdown(f"{data.LEVEL_TOPICS[sess.level]}")
    st.markdown(data.ladder(sess.level), unsafe_allow_html=True)
    st.caption("Level 1 is the easiest and level 8 the hardest.")
with c2:
    st.markdown("**What changed, most recent first**")
    shown = 0
    for d in reversed(sess.decisions):
        t = core.Transition(core.Outcome.CORRECT, d.level_before, d.level_after, d.rule)
        text = core.explain_parent(first, t)
        assert not core.has_jargon(text)
        st.markdown(f'<div class="ll-explain" style="border-color:{data.RULE_COLORS[d.rule]}">{text}</div>',
                    unsafe_allow_html=True)
        shown += 1
        if shown == 8:
            break
    if not shown:
        st.info(f"{first}'s difficulty has not changed yet.")
    skipped = sum(1 for a in sess.attempts if a.outcome is core.Outcome.SKIPPED)
    if skipped:
        st.caption(f"{first} skipped {skipped} question{'s' if skipped != 1 else ''}. Skipped questions don't count "
                   "either way.")
