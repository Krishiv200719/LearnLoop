"""Sample data and shared helpers for the LearnLoop Streamlit frontend.

Every level change in the app goes through prototype/learnloop_core.py, the same
module the automated tests cover, so the UI cannot bypass the progression rules.
"""
from __future__ import annotations

import math
import os
import random
import sys

import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "prototype"))
import learnloop_core as core  # noqa: E402

DIAGRAMS = os.path.join(ROOT, "diagrams")
SEED = 40

# Fictional schools and names only.
SCHOOLS = ["Riverside Public School", "Hilltop Vidyalaya", "Lakeview Academy", "Sunrise Convent School"]
CLASSES = ["7A", "7B"]
FIRST = ["Aarav", "Diya", "Kabir", "Ananya", "Rohan", "Isha", "Arjun", "Meera", "Vihaan", "Saanvi", "Aditya",
         "Kavya", "Reyansh", "Tara", "Ishaan", "Riya", "Vivaan", "Nisha", "Krish", "Pooja", "Aryan", "Sneha",
         "Dev", "Aditi", "Neel", "Priya", "Yash", "Shruti", "Om", "Zara", "Asha", "Laksh"]
LAST = ["Sharma", "Patel", "Iyer", "Deshmukh", "Nair", "Reddy", "Kulkarni", "Gupta", "Joshi", "Menon", "Rao",
        "Shah", "Pillai", "Verma", "Bose", "Kapoor", "Mehta", "Naidu"]
TEACHERS = {"7A": "Ms. Rao", "7B": "Mr. Fernandes"}

LEVEL_TOPICS = {1: "Single-digit addition", 2: "Single-digit subtraction", 3: "Two-digit addition",
                4: "Times tables", 5: "Two-digit × one-digit", 6: "Division", 7: "Percentages",
                8: "Solve for x"}
GREEN, RED, AMBER, BLUE, INK, MUTED = "#2F7A55", "#B5473A", "#C28A17", "#2E5E8C", "#1B2430", "#8A93A0"
RULE_COLORS = {core.RULE_RISE: GREEN, core.RULE_FALL: RED, core.RULE_TOP: BLUE, core.RULE_BOTTOM: AMBER}


# ============================================================ item bank
def build_items(rng: random.Random, per_level: int = 40) -> list:
    items = []
    for lvl in range(1, 9):
        for n in range(per_level):
            if lvl == 1:
                a, b = rng.randint(1, 9), rng.randint(1, 9)
                q, ans = f"{a} + {b}", a + b
            elif lvl == 2:
                a = rng.randint(5, 18)
                b = rng.randint(1, min(9, a))
                q, ans = f"{a} − {b}", a - b
            elif lvl == 3:
                a, b = rng.randint(11, 69), rng.randint(11, 29)
                q, ans = f"{a} + {b}", a + b
            elif lvl == 4:
                a, b = rng.randint(3, 12), rng.randint(3, 12)
                q, ans = f"{a} × {b}", a * b
            elif lvl == 5:
                a, b = rng.randint(12, 49), rng.randint(3, 9)
                q, ans = f"{a} × {b}", a * b
            elif lvl == 6:
                b, c = rng.randint(3, 12), rng.randint(4, 15)
                q, ans = f"{b * c} ÷ {b}", c
            elif lvl == 7:
                p = rng.choice([10, 20, 25, 50, 75])
                base = rng.choice([40, 60, 80, 120, 200, 240, 400])
                q, ans = f"{p}% of {base}", p * base // 100
            else:
                a, x = rng.randint(2, 9), rng.randint(2, 12)
                b = rng.randint(1, 20)
                q, ans = f"{a}x + {b} = {a * x + b}.  x = ?", x
            items.append(core.Item(f"L{lvl}-{n + 1:02d}", lvl, q, str(ans)))
    return items


# ============================================================ sample students
def _p_correct(ability: float, level: int) -> float:
    return 1 / (1 + math.exp(-(ability - level) * 1.25))


def simulate(session: core.StudentSession, ability: float, n: int, rng: random.Random, selector, skip=0.06):
    seen = set()
    for _ in range(n):
        try:
            item = selector.next_item(session.level, seen)
        except LookupError:
            seen = set()
            item = selector.next_item(session.level, seen)
        seen.add(item.id)
        if rng.random() < skip:
            outcome = core.Outcome.SKIPPED
        else:
            outcome = core.Outcome.CORRECT if rng.random() < _p_correct(ability, session.level) \
                else core.Outcome.INCORRECT
        session.answer(item.id, outcome)


def build_db() -> dict:
    rng = random.Random(SEED)
    items = build_items(rng)
    selector = core.ItemSelector(items, random.Random(SEED + 1))
    students = {}
    used = set()
    for s_i, school in enumerate(SCHOOLS):
        for cls in CLASSES:
            for k in range(30):
                while True:
                    name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
                    if name not in used:
                        used.add(name)
                        break
                sid = f"S{s_i + 1}{cls}{k + 1:02d}"
                ability = max(0.8, min(8.6, rng.gauss(4.6, 1.7)))
                start = 4
                sess = core.StudentSession(name.split()[0], start)
                simulate(sess, ability, rng.randint(24, 70), rng, selector)
                students[sid] = {"id": sid, "name": name, "school": school, "class": cls,
                                 "teacher": TEACHERS[cls], "ability": ability, "session": sess}
    return {"items": items, "selector": selector, "students": students}


def get_db() -> dict:
    if "db" not in st.session_state:
        st.session_state.db = build_db()
    return st.session_state.db


def reset_db() -> None:
    st.session_state.pop("db", None)
    st.session_state.pop("practice", None)


# ============================================================ frames
def students_df(db) -> pd.DataFrame:
    rows = []
    for s in db["students"].values():
        sess = s["session"]
        changes = [d for d in sess.decisions if d.level_before != d.level_after]
        answered = [a for a in sess.attempts if a.outcome is not core.Outcome.SKIPPED]
        correct = sum(1 for a in answered if a.outcome is core.Outcome.CORRECT)
        last = changes[-1] if changes else None
        rows.append({"ID": s["id"], "Student": s["name"], "School": s["school"], "Class": s["class"],
                     "Teacher": s["teacher"], "Level": sess.level, "Attempts": len(sess.attempts),
                     "Accuracy %": round(100 * correct / len(answered), 1) if answered else 0.0,
                     "Level changes": len(changes),
                     "Last change": (f"{last.level_before} → {last.level_after}" if last else "—"),
                     "Last rule": (last.rule if last else "—")})
    return pd.DataFrame(rows)


def attempts_df(db, item_lookup, sess: core.StudentSession) -> pd.DataFrame:
    levels_after = core.replay(sess.start_level, [a.outcome for a in sess.attempts])
    dec = {d.attempt_number: d for d in sess.decisions}
    rows = []
    for a, after in zip(sess.attempts, levels_after):
        it = item_lookup.get(a.item_id)
        d = dec.get(a.number)
        rows.append({"#": a.number, "Item": a.item_id, "Question": it.text if it else "",
                     "Answered at level": a.level, "Outcome": a.outcome.value.title(),
                     "Level after": after, "Rule": d.rule if d else ""})
    return pd.DataFrame(rows)


def metrics(db) -> dict:
    df = students_df(db)
    all_dec = [d for s in db["students"].values() for d in s["session"].decisions]
    return {"students": len(df), "attempts": int(df["Attempts"].sum()), "avg_level": round(df["Level"].mean(), 2),
            "rises": sum(1 for d in all_dec if d.rule == core.RULE_RISE),
            "falls": sum(1 for d in all_dec if d.rule == core.RULE_FALL),
            "bounds": sum(1 for d in all_dec if d.rule in (core.RULE_TOP, core.RULE_BOTTOM)),
            "records": len(all_dec)}


def replay_ok(sess: core.StudentSession) -> bool:
    shown = [a.level for a in sess.attempts][1:] + [sess.level]
    return core.replay(sess.start_level, [a.outcome for a in sess.attempts]) == shown


# ============================================================ look
def page_header(title: str, intro: str) -> None:
    st.title(title)
    st.markdown(intro)


def style() -> None:
    st.markdown("""
<style>
[data-testid="stMetricValue"] { font-family: 'Archivo Narrow', sans-serif; font-weight: 700; font-size: 2.3rem; }
[data-testid="stSidebarNav"] a span { font-size: 0.92rem; }
[data-testid="stSidebar"] hr { border-color: currentColor; opacity: .3; }
.block-container { padding-top: 2.6rem; max-width: 1180px; }
.ll-note { opacity: .72; font-size: .88rem; }
.pill { display:inline-block; padding: 1px 9px; border-radius: 999px; font-size: .78rem; font-weight: 600; color: white; }
.ll-level { font-family: 'Archivo Narrow', sans-serif; font-weight: 700; font-size: 4.2rem; line-height: 1; }
.ll-ladder { display:flex; gap:6px; margin: .4rem 0 .2rem; }
.ll-ladder div { flex:1; text-align:center; padding: 8px 0; border-radius: 6px; font-weight: 600; font-size: .9rem;
                 background: #E4EAF0; color: #5B6673; }
.ll-ladder div.on { background: #1B2430; color: #FFFFFF; }
.ll-explain { border-left: 4px solid #2E5E8C; background: #FFFFFF; padding: .7rem 1rem; border-radius: 4px;
              margin: .4rem 0 .8rem; }
</style>""", unsafe_allow_html=True)


def pill(text: str, color: str) -> str:
    return f'<span class="pill" style="background:{color}">{text}</span>'


def ladder(level: int) -> str:
    return '<div class="ll-ladder">' + "".join(
        f'<div class="{"on" if i == level else ""}">L{i}</div>' for i in range(1, 9)) + "</div>"
