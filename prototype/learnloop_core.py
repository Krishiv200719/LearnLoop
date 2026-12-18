"""LearnLoop core: the progression rules, scoring, item selection, explanations,
and the project calculations (quality metrics, test pyramid, velocity forecast).

Every number in the report and every action in the app goes through this module,
and test_learnloop.py covers it.

Progression rules (given in Case Study 40):
  R1  3 correct in a row raises difficulty one level.
  R2  2 incorrect in a row lowers difficulty one level.
  R3  A level change resets the streak.
  R4  Difficulty is bounded 1..8.
  R5  A skipped question counts as neither correct nor incorrect.
Assumption A1: at a bound (3 correct at level 8, 2 incorrect at level 1) the level
stays where it is but the streak still resets, so the student does not trigger
a "promotion" again on every following answer.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from enum import Enum

MIN_LEVEL = 1
MAX_LEVEL = 8
CORRECT_TO_RISE = 3
INCORRECT_TO_FALL = 2


# ============================================================ progression
class Outcome(Enum):
    CORRECT = "correct"
    INCORRECT = "incorrect"
    SKIPPED = "skipped"


class StreakCounter:
    """Counts consecutive correct / incorrect answers. Knows nothing about levels."""

    def __init__(self):
        self.correct = 0
        self.incorrect = 0

    def record(self, outcome: Outcome) -> None:
        if outcome is Outcome.CORRECT:
            self.correct += 1
            self.incorrect = 0
        elif outcome is Outcome.INCORRECT:
            self.incorrect += 1
            self.correct = 0
        # SKIPPED: neither streak changes (R5)

    def reset(self) -> None:
        self.correct = 0
        self.incorrect = 0


# Rule codes stored on every transition (used by the teacher view and the audit trail)
RULE_RISE, RULE_FALL, RULE_TOP, RULE_BOTTOM, RULE_SKIP, RULE_NONE = (
    "R1 rise", "R2 fall", "R4 top bound", "R4 bottom bound", "R5 skip", "no change")


@dataclass(frozen=True)
class Transition:
    """Result of one answer. The explanation reads this object, never re-derives it (TR-7)."""
    outcome: Outcome
    level_before: int
    level_after: int
    rule: str

    @property
    def changed(self) -> bool:
        return self.level_before != self.level_after


class DifficultyProgression:
    def __init__(self, start_level: int = MIN_LEVEL):
        if not isinstance(start_level, int) or not MIN_LEVEL <= start_level <= MAX_LEVEL:
            raise ValueError(f"level must be {MIN_LEVEL}-{MAX_LEVEL}, got {start_level!r}")
        self.level = start_level
        self.streak = StreakCounter()

    def record(self, outcome: Outcome) -> Transition:
        before = self.level
        self.streak.record(outcome)
        if self.streak.correct == CORRECT_TO_RISE:
            self.level = min(self.level + 1, MAX_LEVEL)
            self.streak.reset()
            rule = RULE_RISE if self.level != before else RULE_TOP
        elif self.streak.incorrect == INCORRECT_TO_FALL:
            self.level = max(self.level - 1, MIN_LEVEL)
            self.streak.reset()
            rule = RULE_FALL if self.level != before else RULE_BOTTOM
        elif outcome is Outcome.SKIPPED:
            rule = RULE_SKIP
        else:
            rule = RULE_NONE
        return Transition(outcome, before, self.level, rule)


# ============================================================ scoring (separate from selection)
def score(answer, correct_answer) -> Outcome:
    """Decides correct / incorrect / skipped. Knows nothing about levels or the item bank."""
    if answer is None or str(answer).strip() == "":
        return Outcome.SKIPPED
    same = str(answer).strip().lower() == str(correct_answer).strip().lower()
    return Outcome.CORRECT if same else Outcome.INCORRECT


# ============================================================ item selection (separate from scoring)
@dataclass(frozen=True)
class Item:
    id: str
    level: int
    text: str = ""
    answer: str = ""


class ItemSelector:
    """Picks the next unseen item at a level. Knows nothing about scoring or why the level is what it is."""

    def __init__(self, items, rng: random.Random | None = None):
        self.items = list(items)
        self.rng = rng or random.Random()

    def next_item(self, level: int, seen_ids=()) -> Item:
        seen = set(seen_ids)
        pool = [i for i in self.items if i.level == level and i.id not in seen]
        if not pool:
            raise LookupError(f"no unseen items at level {level}")
        return self.rng.choice(pool)


# ============================================================ session, audit trail, replay
@dataclass(frozen=True)
class Attempt:
    number: int
    item_id: str
    outcome: Outcome
    level: int          # level the item was answered at


@dataclass(frozen=True)
class DecisionRecord:
    """TR-1: stored for every level change and every bound hit."""
    attempt_number: int
    level_before: int
    level_after: int
    rule: str
    trigger_attempts: tuple


@dataclass
class StudentSession:
    name: str
    start_level: int = 4
    attempts: list = field(default_factory=list)
    decisions: list = field(default_factory=list)

    def __post_init__(self):
        self.progression = DifficultyProgression(self.start_level)

    @property
    def level(self) -> int:
        return self.progression.level

    def answer(self, item_id: str, outcome: Outcome) -> Transition:
        n = len(self.attempts) + 1
        self.attempts.append(Attempt(n, item_id, outcome, self.progression.level))
        t = self.progression.record(outcome)
        if t.rule in (RULE_RISE, RULE_FALL, RULE_TOP, RULE_BOTTOM):
            need = CORRECT_TO_RISE if t.rule in (RULE_RISE, RULE_TOP) else INCORRECT_TO_FALL
            counted = [a.number for a in self.attempts if a.outcome is not Outcome.SKIPPED][-need:]
            self.decisions.append(DecisionRecord(n, t.level_before, t.level_after, t.rule, tuple(counted)))
        return t


def replay(start_level: int, outcomes) -> list:
    """TR-3: recompute the level after every attempt from the outcomes alone."""
    p = DifficultyProgression(start_level)
    return [p.record(o).level_after for o in outcomes]


# ============================================================ explanations (TR-4 .. TR-7)
JARGON = ("algorithm", "streak", "threshold", "transition", "state machine")


def explain_parent(name: str, t: Transition) -> str:
    if t.rule == RULE_RISE:
        return (f"{name} answered 3 questions correctly in a row, so difficulty went up "
                f"from level {t.level_before} to level {t.level_after}.")
    if t.rule == RULE_FALL:
        return (f"{name} answered 2 questions incorrectly in a row, so difficulty went down "
                f"from level {t.level_before} to level {t.level_after} to rebuild confidence.")
    if t.rule == RULE_TOP:
        return f"{name} answered 3 questions correctly in a row and is already at the highest level (8)."
    if t.rule == RULE_BOTTOM:
        return (f"{name} answered 2 questions incorrectly in a row and is already at the lowest level (1), "
                f"so the questions stay at the easiest level.")
    if t.rule == RULE_SKIP:
        return f"{name} skipped a question. Skipped questions don't count either way."
    return f"{name} stays at level {t.level_after}."


def explain_teacher(t: Transition, trigger_attempts=()) -> str:
    ids = ", ".join(f"#{a}" for a in trigger_attempts)
    if t.rule in (RULE_RISE, RULE_FALL):
        return f"Level {t.level_before} → {t.level_after} ({t.rule}). Triggered by attempts {ids}."
    if t.rule in (RULE_TOP, RULE_BOTTOM):
        return f"Level stays at {t.level_after} ({t.rule}). Triggered by attempts {ids}."
    if t.rule == RULE_SKIP:
        return "Skipped: not counted (R5)."
    return f"Level {t.level_after}, no change."


def has_jargon(text: str) -> bool:
    low = text.lower()
    return any(w in low for w in JARGON)


# ============================================================ quality metrics (given data)
DEFECTS_PRE, DEFECTS_POST, KLOC = 47, 3, 24


def defect_density(defects: int, kloc: float) -> float:
    if kloc <= 0:
        raise ValueError("KLOC must be positive")
    return defects / kloc


def dre(pre: int, post: int) -> float:
    total = pre + post
    if total == 0:
        raise ValueError("no defects recorded")
    return pre / total


def quality_metrics() -> dict:
    return {
        "pre_density": round(defect_density(DEFECTS_PRE, KLOC), 2),
        "post_density": round(defect_density(DEFECTS_POST, KLOC), 3),
        "total_density": round(defect_density(DEFECTS_PRE + DEFECTS_POST, KLOC), 2),
        "dre": round(dre(DEFECTS_PRE, DEFECTS_POST) * 100, 1),
    }


# ============================================================ test pyramid
PYRAMID = [("Unit", 70), ("Integration / contract", 20), ("BDD acceptance", 8), ("End-to-end UI", 2)]
PYRAMID_TOTAL = 400   # assumed number of automated tests at release


def pyramid_counts(total: int = PYRAMID_TOTAL) -> list:
    if sum(p for _, p in PYRAMID) != 100:
        raise ValueError("pyramid shares must add to 100")
    return [(layer, pct, round(total * pct / 100)) for layer, pct in PYRAMID]


# ============================================================ agile
BACKLOG = [
    # id, role, want, so that, story points, priority, sprint
    ("US-01", "student", "my answers marked correct, incorrect or skipped", "my progress is measured fairly", 3, "Must", 1),
    ("US-02", "student", "difficulty to rise after 3 correct answers in a row", "I am not bored", 5, "Must", 1),
    ("US-03", "struggling student", "difficulty to drop after 2 wrong answers in a row", "I am not overwhelmed", 5, "Must", 1),
    ("US-04", "student", "a skipped question not to count for or against me", "skipping is never punished", 2, "Must", 1),
    ("US-05", "education trust", "difficulty kept within levels 1-8", "an item always exists at the student's level", 3, "Must", 1),
    ("US-06", "student", "the next question picked at my level and never repeated", "practice stays fresh", 5, "Must", 2),
    ("US-07", "teacher", "every level change recorded with the attempts that caused it", "I can audit any decision", 5, "Must", 2),
    ("US-14", "DevOps engineer", "release blocked when any progression test fails", "a broken rule never reaches schools", 5, "Must", 2),
    ("US-18", "teacher", "to set a student's starting level from 1 to 8", "new students start at a sensible level", 3, "Should", 2),
    ("US-08", "teacher", "a student's attempt history that I can recompute by hand", "I can trust the system", 8, "Must", 3),
    ("US-09", "parent", "a plain-language reason when my child's difficulty changes", "I understand easier questions", 5, "Must", 3),
    ("US-17", "student", "to resume a test with my level and progress kept", "a lost connection costs nothing", 5, "Should", 3),
    ("US-11", "school admin", "to upload an item bank tagged by level", "teachers can add content", 8, "Must", 4),
    ("US-13", "education trust", "role-based access to student data", "only a child's own teachers and parents see it", 8, "Must", 4),
    ("US-10", "parent", "the explanation in Hindi", "I can read it comfortably", 3, "Should", 4),
    ("US-15", "education trust", "the platform to handle 60,000 concurrent students", "200 schools can test at once", 13, "Should", 5),
    ("US-16", "teacher", "to export a student's decision records as PDF", "I can bring them to parent meetings", 5, "Could", 5),
    ("US-12", "teacher", "a class dashboard of current levels", "I see who needs help at a glance", 8, "Should", 6),
]
TEAM = {"developers": 5, "qa": 1, "product_owner": 1, "sprint_weeks": 2, "working_days": 10}
VELOCITIES = [18, 17, 19]          # S1 actual; S2, S3 projected (assumption)
BURNDOWN_ACTUAL = [18, 18, 15, 15, 13, 10, 10, 5, 3, 3, 0]   # Sprint 1, days 0..10

# Proposed 12-week schedule (assumption: the case study gives no dates).
# (task, phase, first week, last week); phases: Plan, Build, Test.
GANTT = [
    ("Requirements and SRS", "Plan", 1, 2),
    ("UML design pack", "Plan", 1, 4),
    ("Product backlog and estimation", "Plan", 1, 1),
    ("CI pipeline setup", "Build", 2, 3),
    ("Streak counter (TDD)", "Build", 3, 4),
    ("Level progression 1-8 (TDD)", "Build", 3, 6),
    ("Scoring and item selection", "Build", 5, 6),
    ("Teacher and parent explanations", "Build", 5, 8),
    ("Teacher and parent dashboards", "Build", 7, 10),
    ("BDD acceptance scenarios", "Test", 7, 9),
    ("Quality metrics and regression", "Test", 9, 11),
    ("Pilot in schools (beta / UAT)", "Test", 11, 12),
]
RELEASE_WEEK = 12


def backlog_total() -> int:
    return sum(s[4] for s in BACKLOG)


def sprint_points() -> dict:
    out = {}
    for s in BACKLOG:
        out[s[6]] = out.get(s[6], 0) + s[4]
    return dict(sorted(out.items()))


def ideal_burndown(points: int, days: int) -> list:
    return [round(points - points * d / days, 1) for d in range(days + 1)]


def velocity_forecast(total: int | None = None, velocities=None) -> dict:
    total = backlog_total() if total is None else total
    velocities = list(VELOCITIES if velocities is None else velocities)
    if not velocities or min(velocities) <= 0:
        raise ValueError("need positive velocities")
    done = sum(velocities)
    avg = done / len(velocities)
    remaining = total - done
    return {
        "average": round(avg, 1),
        "done": done,
        "remaining": remaining,
        "sprints_left": math.ceil(remaining / avg),
        "sprints_left_worst": math.ceil(remaining / min(velocities)),
        "sprints_left_best": math.ceil(remaining / max(velocities)),
        "total_sprints": len(velocities) + math.ceil(remaining / avg),
    }
