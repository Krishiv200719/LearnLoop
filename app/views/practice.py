import random

import streamlit as st

import data
from data import core

db = data.get_db()
data.page_header(
    "Student session",
    "Answer questions and watch the progression rules work. Type an answer, or leave it blank and press **Skip**. "
    "The **scorer** marks it, the **progression** decides the level, the **explainer** says why, and the **item "
    "selector** picks the next question at the new level. Scoring never sees the level; selection never sees "
    "your answer.")

if "practice" not in st.session_state:
    st.session_state.practice = None

with st.container(border=True):
    c1, c2, c3 = st.columns([1.3, 1, 1])
    name = c1.text_input("Student name", value="Asha")
    start = c2.selectbox("Starting level (set by teacher)", list(range(1, 9)), index=3,
                         help="FR-7: only 1 to 8 is allowed.")
    c3.markdown("&nbsp;")
    if c3.button("Start new session", type="primary", icon=":material/play_arrow:", width="stretch") \
            or st.session_state.practice is None:
        sel = core.ItemSelector(db["items"], random.Random())
        st.session_state.practice = {"session": core.StudentSession(name or "Student", start), "sel": sel,
                                     "seen": set(), "item": sel.next_item(start), "log": [], "last": None}

P = st.session_state.practice
sess = P["session"]


def submit(answer):
    item = P["item"]
    outcome = core.score(answer, item.answer)
    t = sess.answer(item.id, outcome)
    rec = sess.decisions[-1] if sess.decisions and sess.decisions[-1].attempt_number == len(sess.attempts) else None
    P["last"] = (item, answer, outcome, t, rec)
    P["seen"].add(item.id)
    try:
        P["item"] = P["sel"].next_item(sess.level, P["seen"])
    except LookupError:
        P["seen"] = set()
        P["item"] = P["sel"].next_item(sess.level, P["seen"])


left, right = st.columns([1.1, 1], gap="large")
with left:
    st.markdown(f"**Level {sess.level} · {data.LEVEL_TOPICS[sess.level]}**")
    st.markdown(data.ladder(sess.level), unsafe_allow_html=True)
    with st.form("answer", clear_on_submit=True, border=True):
        st.markdown(f"#### {P['item'].text}")
        ans = st.text_input("Your answer", placeholder="Type a number")
        b1, b2 = st.columns(2)
        go = b1.form_submit_button("Submit", type="primary", width="stretch")
        skip = b2.form_submit_button("Skip", width="stretch")
    if go:
        submit(ans if ans.strip() else None)
        st.rerun()
    if skip:
        submit(None)
        st.rerun()
    st.caption("Shortcut: mark the next answer without typing, to test the rules quickly.")
    q1, q2, q3 = st.columns(3)
    if q1.button("✓ Correct", width="stretch"):
        submit(P["item"].answer); st.rerun()
    if q2.button("✗ Incorrect", width="stretch"):
        submit("wrong"); st.rerun()
    if q3.button("Skip", key="skipq", width="stretch"):
        submit(None); st.rerun()

with right:
    k1, k2, k3 = st.columns(3)
    k1.metric("Level", sess.level, border=True)
    k2.metric("✓ in a row", sess.progression.streak.correct, border=True, help="3 moves you up (R1).")
    k3.metric("✗ in a row", sess.progression.streak.incorrect, border=True, help="2 moves you down (R2).")
    if P["last"]:
        item, answer, outcome, t, rec = P["last"]
        col = {core.Outcome.CORRECT: data.GREEN, core.Outcome.INCORRECT: data.RED,
               core.Outcome.SKIPPED: data.MUTED}[outcome]
        st.markdown(f"Last question **{item.text}** · your answer **{answer if answer is not None else '—'}** · "
                    f"{data.pill(outcome.value.title(), col)}", unsafe_allow_html=True)
        st.markdown("**What a parent sees**")
        st.markdown(f'<div class="ll-explain">{core.explain_parent(sess.name, t)}</div>', unsafe_allow_html=True)
        st.markdown("**What the teacher sees**")
        st.markdown(f'<div class="ll-explain" style="border-color:{data.INK}">'
                    f'{core.explain_teacher(t, rec.trigger_attempts if rec else ())}</div>', unsafe_allow_html=True)
    else:
        st.info("Answer the first question to see the explanation.", icon=":material/lightbulb:")

if sess.attempts:
    st.subheader("This session")
    item_lookup = {i.id: i for i in db["items"]}
    adf = data.attempts_df(db, item_lookup, sess)
    st.line_chart(adf.set_index("#")["Level after"], height=180, y_label="Level", x_label="Answer #")
    st.dataframe(adf.iloc[::-1], hide_index=True, width="stretch")
