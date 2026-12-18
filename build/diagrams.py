"""Draws every diagram for the Case Study 40 report into ../diagrams/ as PNG."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, Rectangle, Polygon, Circle, FancyArrowPatch

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "diagrams")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(HERE, "..", "prototype"))
import learnloop_core as core  # noqa: E402

INK = "#1F2D3D"
LINE = "#3B4A5A"
FILL = "#EEF3F8"
ACCENT = "#2E5E8C"
GREEN = "#3D7A4E"
GREEN_FILL = "#E7F1EA"
RED = "#B03A2E"
RED_FILL = "#FBECEA"
AMBER = "#C28A17"
AMBER_FILL = "#FBF0CC"
MUTED = "#6B7785"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK})


def canvas(w, h, xmax=100, ymax=100):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", name)


def rbox(ax, cx, cy, w, h, text, fc=FILL, ec=LINE, fs=9, bold=False, r=1.2, lw=1.2, color=INK):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, zorder=3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, zorder=4, color=color,
            fontweight="bold" if bold else "normal", linespacing=1.3)


def arrow(ax, p1, p2, color=LINE, lw=1.1, dashed=False, label=None, lpos=None, lfs=8, rad=0.0, lcolor=None):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=11, color=color, lw=lw,
                                 linestyle=(0, (4, 3)) if dashed else "-", zorder=2, shrinkA=0, shrinkB=0,
                                 connectionstyle=f"arc3,rad={rad}"))
    if label:
        lx, ly = lpos if lpos else ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
        ax.text(lx, ly, label, fontsize=lfs, ha="center", va="center", color=lcolor or MUTED, zorder=5,
                bbox=dict(fc="white", ec="none", pad=1), linespacing=1.2)


def title(ax, text, y=97):
    ax.text(50, y, text, ha="center", va="center", fontsize=11, fontweight="bold")


# ===================================================================== USE CASE
def stick(ax, x, y, name):
    ax.add_patch(Circle((x, y + 4.2), 1.3, fc="white", ec=INK, lw=1.2, zorder=3))
    ax.plot([x, x], [y + 2.9, y - 0.6], color=INK, lw=1.2)
    ax.plot([x - 2.2, x + 2.2], [y + 1.8, y + 1.8], color=INK, lw=1.2)
    ax.plot([x, x - 1.8], [y - 0.6, y - 3.4], color=INK, lw=1.2)
    ax.plot([x, x + 1.8], [y - 0.6, y - 3.4], color=INK, lw=1.2)
    ax.text(x, y - 5.2, name, ha="center", va="top", fontsize=9, fontweight="bold")


def usecase():
    fig, ax = canvas(11, 9)
    ax.add_patch(Rectangle((22, 5), 56, 88, fc="#FAFCFE", ec=INK, lw=1.4))
    ax.text(50, 90, "LearnLoop Adaptive Assessment Platform", ha="center", fontsize=10.5, fontweight="bold")
    W, H = 22, 6.5
    U = {"UC01": (36, 82, "UC01 Take adaptive\nassessment"), "UC02": (36, 70, "UC02 Answer / skip\nquestion"),
         "UC03": (36, 58, "UC03 Adjust\ndifficulty level"), "UC04": (36, 46, "UC04 Generate\nexplanation"),
         "UC05": (36, 30, "UC05 View child's\nexplanation"), "UC06": (64, 82, "UC06 View attempt\nhistory"),
         "UC07": (64, 71, "UC07 Inspect decision\nrecord"), "UC08": (64, 60, "UC08 Replay level\nchanges by hand"),
         "UC09": (64, 49, "UC09 Set starting\nlevel"), "UC12": (64, 38, "UC12 Class level\ndashboard"),
         "UC10": (64, 24, "UC10 Manage item\nbank"), "UC11": (64, 13, "UC11 Manage users\n& roles")}
    for k, (x, y, t) in U.items():
        ax.add_patch(Ellipse((x, y), W, H, fc=FILL, ec=LINE, lw=1.1, zorder=3))
        ax.text(x, y, t, ha="center", va="center", fontsize=7.6, zorder=4)
    stick(ax, 9, 74, "Student")
    stick(ax, 9, 30, "Parent")
    stick(ax, 91, 58, "Teacher")
    stick(ax, 91, 17, "School admin")

    def link(a, uc):
        x, y, _ = U[uc]
        ex = x - W / 2 if a[0] < 50 else x + W / 2
        ax.plot([a[0], ex], [a[1], y], color=LINE, lw=0.9, zorder=1)
    for uc in ("UC01", "UC02"):
        link((11.5, 75.5), uc)
    link((11.5, 31.5), "UC05")
    for uc in ("UC06", "UC07", "UC08", "UC09", "UC12"):
        link((88.5, 59.5), uc)
    for uc in ("UC10", "UC11"):
        link((88.5, 18.5), uc)

    def dep(a, b, label):
        x1, y1, _ = U[a]
        x2, y2, _ = U[b]
        arrow(ax, (x1, y1 - H / 2), (x2, y2 + H / 2), dashed=True, lw=0.9, label=label, lfs=7)
    dep("UC02", "UC03", "«include»")
    dep("UC03", "UC04", "«include»")
    arrow(ax, (36, 30 + H / 2), (36, 46 - H / 2), dashed=True, lw=0.9, label="«extend»", lfs=7)
    arrow(ax, (64, 60 + H / 2), (64, 71 - H / 2), dashed=True, lw=0.9, label="«extend»", lfs=7)
    save(fig, "uml_usecase.png")


# ===================================================================== CLASS
def cls(ax, x, y, w, name, attrs, ops, stereo=None, fc=FILL):
    lh = 2.6
    head = 4.6 + (2.2 if stereo else 0)
    h = head + lh * len(attrs) + lh * len(ops) + 2.4
    ax.add_patch(Rectangle((x, y - h), w, h, fc="white", ec=INK, lw=1.2, zorder=3))
    ax.add_patch(Rectangle((x, y - head), w, head, fc=fc, ec=INK, lw=1.2, zorder=3))
    if stereo:
        ax.text(x + w / 2, y - 1.8, f"«{stereo}»", ha="center", va="center", fontsize=7, color=MUTED, zorder=4)
    ax.text(x + w / 2, y - head + 2.1, name, ha="center", va="center", fontsize=8.8, fontweight="bold", zorder=4)
    yy = y - head - 1.6
    for a in attrs:
        ax.text(x + 1, yy, a, fontsize=7.2, va="center", zorder=4)
        yy -= lh
    sep = yy + lh / 2 - 0.2
    ax.plot([x, x + w], [sep, sep], color=INK, lw=0.9, zorder=4)
    yy -= 0.6
    for o in ops:
        ax.text(x + 1, yy, o, fontsize=7.2, va="center", zorder=4)
        yy -= lh
    return (x, y - h, w, h)


def class_diagram():
    fig, ax = canvas(12.5, 10)
    title(ax, "Class diagram: LearnLoop domain (scoring kept separate from item selection)", 98.5)
    # domain row
    st = cls(ax, 2, 92, 20, "Student", ["- id: str", "- name: str", "- schoolId: str"],
             ["+ answer(item, response)", "+ currentLevel(): Level"])
    at = cls(ax, 29, 92, 21, "Attempt", ["- number: int", "- response: str", "- outcome: Outcome",
                                         "- levelAtAttempt: Level", "- timestamp"], [])
    it = cls(ax, 57, 92, 18, "Item", ["- id: str", "- level: Level", "- text: str", "- correctAnswer: str"], [])
    lv = cls(ax, 81, 92, 17, "Level", ["- value: int {1..8}", "+ MIN = 1", "+ MAX = 8"],
             ["+ up(): Level", "+ down(): Level"], stereo="value object")
    # logic row
    sc = cls(ax, 2, 56, 22, "Scorer", [], ["+ score(response, item)", "    : Outcome"], stereo="scoring", fc=GREEN_FILL)
    oc = cls(ax, 2, 33, 18, "Outcome", ["CORRECT", "INCORRECT", "SKIPPED"], [], stereo="enumeration")
    dp = cls(ax, 30, 56, 24, "DifficultyProgression", ["- level: Level"], ["+ record(Outcome): Transition"],
             stereo="progression", fc=AMBER_FILL)
    sk = cls(ax, 30, 33, 20, "StreakCounter", ["- correct: int", "- incorrect: int"],
             ["+ record(Outcome)", "+ reset()"])
    sel = cls(ax, 60, 56, 21, "ItemSelector", ["- itemBank: Item[*]"], ["+ nextItem(level, seen)", "    : Item"],
              stereo="selection", fc="#E6EEF6")
    tr = cls(ax, 58, 30, 19, "Transition", ["- levelBefore: int", "- levelAfter: int", "- rule: str"],
             ["+ changed(): bool"])
    ex = cls(ax, 82, 56, 16, "Explainer", [], ["+ forParent(t)", "+ forTeacher(t)"])
    dr = cls(ax, 80, 30, 18, "DecisionRecord", ["- attemptNo: int", "- triggerAttempts", "- transition"], [])

    def assoc(p1, p2, m1="", m2="", label="", diamond=False, dashed=False, head=False):
        if head or dashed:
            arrow(ax, p1, p2, dashed=dashed, lw=1.0)
        else:
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=LINE, lw=1.0, zorder=2)
        if diamond:
            x, y = p1
            ax.add_patch(Polygon([(x, y + 1.2), (x + 1.5, y), (x, y - 1.2), (x - 1.5, y)], closed=True,
                                 fc=INK, ec=INK, zorder=4))
        if m1:
            ax.text(p1[0] + 0.6, p1[1] - 2.2, m1, fontsize=7, color=MUTED)
        if m2:
            ax.text(p2[0] - 1.6, p2[1] - 2.2, m2, fontsize=7, color=MUTED)
        if label:
            ax.text((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2 + 1.5, label, fontsize=7, color=MUTED, ha="center",
                    style="italic")

    assoc((22, 85), (29, 85), "1", "*", "makes")
    assoc((50, 85), (57, 85), "*", "1", "answers")
    assoc((75, 85), (81, 85), "*", "1", "at")
    assoc((12, st[1]), (12, 56), dashed=True)
    ax.text(13, 62, "uses", fontsize=7, color=MUTED, style="italic")
    assoc((42, at[1]), (42, 56), dashed=True)
    ax.text(43, 62, "outcome fed to", fontsize=7, color=MUTED, style="italic")
    assoc((70, it[1]), (70, 56), "", "", dashed=False)
    ax.text(71, 62, "item bank", fontsize=7, color=MUTED, style="italic")
    assoc((11, sc[1]), (11, 33), dashed=True)
    ax.text(12, 40, "produces", fontsize=7, color=MUTED, style="italic")
    assoc((40, dp[1]), (40, 33), "1", "1", diamond=True)
    assoc((54, 50), (58, 30 - 4), dashed=True)
    ax.text(52.5, 38, "creates", fontsize=7, color=MUTED, style="italic")
    assoc((77, 24), (80, 24), dashed=True)
    ax.text(77, 26, "stored in", fontsize=7, color=MUTED, style="italic")
    assoc((90, ex[1]), (77, 28), dashed=True)
    ax.text(84, 41, "reads", fontsize=7, color=MUTED, style="italic")
    arrow(ax, (54, 52), (60, 52), dashed=True, lw=1.0, label="level", lfs=7)

    ax.add_patch(Rectangle((1, 3), 98, 6.5, fc="#FAFAF7", ec="#C9C3B5", lw=0.8))
    ax.text(50, 6.2, "Separation: Scorer never sees levels or the item bank. ItemSelector never sees answers or "
                     "outcomes.\nOnly the Outcome value crosses from scoring to progression, and only the Level "
                     "crosses from progression to selection.", ha="center", va="center", fontsize=7.6)
    save(fig, "uml_class.png")


# ===================================================================== STATE: difficulty levels
def state_difficulty():
    fig, ax = canvas(13, 5.2)
    title(ax, "State diagram SD-1: difficulty level 1 to 8", 96)
    xs = [7 + i * 12.3 for i in range(8)]
    y = 52
    ax.add_patch(Circle((1.6, y), 1.1, fc=INK, ec=INK, zorder=4))
    arrow(ax, (2.7, y), (xs[0] - 4.2, y))
    ax.text(1.0, y + 12, "start level\n(set by teacher)", fontsize=7, color=MUTED, ha="left")
    for i, x in enumerate(xs):
        lvl = i + 1
        fc = RED_FILL if lvl == 1 else (GREEN_FILL if lvl == 8 else FILL)
        rbox(ax, x, y, 8.4, 13, f"Level {lvl}", fc=fc, bold=True, r=2.5, fs=9)
    for i in range(7):
        a, b = xs[i], xs[i + 1]
        arrow(ax, (a + 4.2, y + 3.5), (b - 4.2, y + 3.5), color=GREEN, rad=-0.35)
        arrow(ax, (b - 4.2, y - 3.5), (a + 4.2, y - 3.5), color=RED, rad=-0.35)
    ax.text(50, 80, "3 correct in a row  /  reset streak", color=GREEN, ha="center", fontsize=8.5, fontweight="bold")
    ax.text(50, 22, "2 incorrect in a row  /  reset streak", color=RED, ha="center", fontsize=8.5, fontweight="bold")
    # self loops at bounds
    for x, lbl, col, up in ((xs[0], "2 incorrect / stay at 1,\nreset streak", RED, False),
                            (xs[-1], "3 correct / stay at 8,\nreset streak", GREEN, True)):
        yy = y + 6.5 if up else y - 6.5
        ax.add_patch(FancyArrowPatch((x - 2.5, yy), (x + 2.5, yy), arrowstyle="-|>", mutation_scale=10,
                                     color=col, lw=1.1, connectionstyle=f"arc3,rad={-1.8 if up else 1.8}", zorder=2))
        ax.text(x, yy + (17 if up else -17), lbl, ha="center", va="center", fontsize=7.4, color=col)
    ax.text(50, 4, "Any level: skipped question / no change (streak kept).   Guards checked after every answer; "
                   "bounds clamp the level at 1 and 8 (R4, assumption A1).", ha="center", fontsize=7.6, color=MUTED)
    save(fig, "uml_state_difficulty.png")


# ===================================================================== STATE: streak inside a level
def state_streak():
    fig, ax = canvas(11, 7.5)
    title(ax, "State diagram SD-2: streak states inside one level (composite state)", 97)
    ax.add_patch(FancyBboxPatch((4, 10), 72, 78, boxstyle="round,pad=0,rounding_size=3", fc="#FAFCFE", ec=INK, lw=1.4))
    ax.text(8, 84, "Level k", fontsize=10, fontweight="bold")
    P = {"N": (40, 62), "C1": (22, 40), "C2": (22, 18), "I1": (60, 40)}
    names = {"N": "Neutral\n(0, 0)", "C1": "C1\n1 correct", "C2": "C2\n2 correct", "I1": "I1\n1 incorrect"}
    for k, (x, y) in P.items():
        rbox(ax, x, y, 15, 9, names[k], fc=FILL, r=2.5, fs=8.5)
    ax.add_patch(Circle((40, 80), 1.1, fc=INK, zorder=4))
    arrow(ax, (40, 79), (40, 66.5))
    arrow(ax, (33, 57.5), (25, 44.5), label="correct", lpos=(25.5, 53))
    arrow(ax, (22, 35.5), (22, 22.5), label="correct", lpos=(17, 29))
    arrow(ax, (47, 57.5), (56, 44.5), label="incorrect", lpos=(56, 53))
    arrow(ax, (29.5, 40), (52.5, 40), label="incorrect", lpos=(41, 42.5))
    arrow(ax, (52.5, 37), (29.5, 37), label="correct", lpos=(41, 34.5))
    arrow(ax, (29.5, 19), (57, 35.5), label="incorrect", lpos=(46, 25))
    # exits
    arrow(ax, (22, 13.5), (22, 3), color=GREEN)
    ax.text(23, 6, "correct  →  Level k+1, back to Neutral  (at k = 8: stay, back to Neutral)", fontsize=7.8,
            color=GREEN, fontweight="bold")
    arrow(ax, (67.5, 40), (86, 40), color=RED)
    ax.text(87, 40, "incorrect\n→ Level k−1,\nback to Neutral\n(at k = 1: stay,\nback to Neutral)",
            fontsize=7.8, color=RED, fontweight="bold", va="center")
    ax.text(40, 92 - 2, "", fontsize=1)
    ax.text(62, 72, "skip: every state loops\nto itself (R5)", fontsize=7.8, color=MUTED, ha="center",
            bbox=dict(fc="white", ec="#C9C3B5", pad=3))
    save(fig, "uml_state_streak.png")


# ===================================================================== SEQUENCE
def sequence():
    fig, ax = canvas(12.5, 8.5)
    title(ax, "Sequence diagram: one answer, from response to explanation", 98)
    parts = ["Student", "UI", "Scorer", "DifficultyProgression", "DecisionRecord", "Explainer", "ItemSelector"]
    xs = [7 + i * 14.3 for i in range(len(parts))]
    top, bottom = 90, 6
    for x, p in zip(xs, parts):
        rbox(ax, x, top, 13, 5, p, fc=FILL, fs=6.9 if len(p) > 14 else 7.6, bold=True, r=0.6)
        ax.plot([x, x], [top - 2.5, bottom], color=MUTED, lw=0.8, ls=(0, (4, 3)), zorder=1)
    msgs = [
        (0, 1, "submit(response)", False), (1, 2, "score(response, item)", False), (2, 1, "Outcome", True),
        (1, 3, "record(Outcome)", False), (3, 3, "update streak;\ncheck 3-correct / 2-incorrect;\nclamp 1..8", False),
        (3, 1, "Transition", True), (1, 4, "[changed or bound hit] save(Transition, attempts)", False),
        (1, 5, "forParent / forTeacher(Transition)", False), (5, 1, "explanation text", True),
        (1, 6, "nextItem(level, seen)", False), (6, 1, "Item", True), (1, 0, "next question + explanation", True)]
    y = 82
    for a, b, label, ret in msgs:
        if a == b:
            x = xs[a]
            ax.plot([x, x + 4, x + 4], [y, y, y - 4], color=LINE, lw=1.0)
            arrow(ax, (x + 4, y - 4), (x + 0.3, y - 4))
            ax.text(x + 5, y - 2, label, fontsize=7, va="center")
            y -= 9
            continue
        arrow(ax, (xs[a], y), (xs[b], y), dashed=ret, lw=1.0)
        ax.text((xs[a] + xs[b]) / 2, y + 1.5, label, fontsize=7, ha="center", color=INK)
        y -= 6.2
    ax.add_patch(Rectangle((xs[2] - 6.5, 6.5), 13, 3.5, fc=GREEN_FILL, ec="none"))
    ax.text(xs[2], 8.2, "never sees level", fontsize=6.8, ha="center", color=GREEN)
    ax.add_patch(Rectangle((xs[6] - 6.5, 6.5), 13, 3.5, fc="#E6EEF6", ec="none"))
    ax.text(xs[6], 8.2, "never sees answers", fontsize=6.8, ha="center", color=ACCENT)
    save(fig, "uml_sequence_answer.png")


# ===================================================================== ACTIVITY
def activity():
    fig, ax = canvas(8.5, 10.5)
    title(ax, "Activity diagram: handling one answer", 98)
    x = 40
    ax.add_patch(Circle((x, 92), 1.3, fc=INK, zorder=4))

    def act(y, t, w=30, fc=FILL):
        rbox(ax, x, y, w, 5.4, t, fc=fc, fs=8, r=1.8)

    def dia(xx, y, t):
        ax.add_patch(Polygon([(xx, y + 4), (xx + 9, y), (xx, y - 4), (xx - 9, y)], closed=True, fc="white",
                             ec=LINE, lw=1.1, zorder=3))
        ax.text(xx, y, t, fontsize=7, ha="center", va="center", zorder=4)
    arrow(ax, (x, 90.7), (x, 87.7))
    act(85, "Show item at current level")
    arrow(ax, (x, 82.3), (x, 79.7))
    act(77, "Student answers or skips")
    arrow(ax, (x, 74.3), (x, 71.7))
    act(69, "Scorer → Outcome", fc=GREEN_FILL)
    arrow(ax, (x, 66.3), (x, 63))
    dia(x, 59, "Outcome?")
    arrow(ax, (x - 9, 59), (12, 59), label="skipped", lpos=(18, 61))
    rbox(ax, 12, 52, 18, 6, "Streak unchanged", fc=FILL, fs=7.5, r=1.5)
    arrow(ax, (12, 59), (12, 55))
    arrow(ax, (x, 55), (x, 50.7), label="correct / incorrect", lpos=(52, 53))
    act(48, "Update streak (other streak → 0)", w=34, fc=AMBER_FILL)
    arrow(ax, (x, 45.3), (x, 42))
    dia(x, 38, "3 correct or\n2 incorrect?")
    arrow(ax, (x + 9, 38), (75, 38), label="yes", lpos=(66, 40))
    rbox(ax, 75, 31, 26, 9, "Move level ±1,\nclamped to 1..8;\nreset streak", fc=AMBER_FILL, fs=7.5, r=1.5)
    arrow(ax, (75, 38), (75, 35.5))
    arrow(ax, (75, 26.5), (75, 22.3))
    rbox(ax, 75, 19.5, 26, 5.4, "Save DecisionRecord", fc=FILL, fs=7.5, r=1.5)
    arrow(ax, (x, 34), (x, 22.3), label="no", lpos=(37, 29))
    act(19.5, "Build explanation", w=24)
    arrow(ax, (75 - 13, 19.5), (x + 12, 19.5))
    ax.plot([12, 12], [49, 19.5], color=LINE, lw=1.1)
    arrow(ax, (12, 19.5), (x - 12, 19.5))
    arrow(ax, (x, 16.8), (x, 13.7))
    act(11, "ItemSelector picks next unseen item", w=36, fc="#E6EEF6")
    arrow(ax, (x, 8.3), (x, 5))
    ax.add_patch(Circle((x, 3.6), 1.4, fc="white", ec=INK, lw=1.2, zorder=4))
    ax.add_patch(Circle((x, 3.6), 0.8, fc=INK, zorder=5))
    save(fig, "uml_activity_answer.png")


# ===================================================================== TDD CYCLE
def tdd_cycle():
    fig, ax = canvas(8, 6)
    title(ax, "Red → Green → Refactor (applied three times to the progression logic)", 97)
    P = [(50, 74, "RED\nWrite a failing test", RED_FILL, RED), (76, 30, "GREEN\nSimplest code to pass", GREEN_FILL, GREEN),
         (24, 30, "REFACTOR\nClean up,\ntests stay green", "#E6EEF6", ACCENT)]
    for x, y, t, fc, ec in P:
        ax.add_patch(Circle((x, y), 15, fc=fc, ec=ec, lw=2, zorder=3))
        ax.text(x, y, t, ha="center", va="center", fontsize=9, fontweight="bold", color=ec, zorder=4)
    arrow(ax, (64, 70), (82, 44), color=INK, lw=1.6, rad=-0.25)
    arrow(ax, (62, 22), (38, 22), color=INK, lw=1.6, rad=-0.25)
    arrow(ax, (18, 44), (36, 70), color=INK, lw=1.6, rad=-0.25)
    ax.text(50, 5, "Cycle 1: streak counter (TC-01..05)   Cycle 2: level changes (TC-06..19)   "
                   "Cycle 3: bounds (TC-20..32)", ha="center", fontsize=7.6, color=MUTED)
    save(fig, "tdd_cycle.png")


# ===================================================================== TEST PYRAMID
def test_pyramid():
    fig, ax = canvas(9, 6.2)
    title(ax, f"Proposed test pyramid for LearnLoop ({core.PYRAMID_TOTAL} automated tests)", 97)
    rows = core.pyramid_counts()
    cols = [ACCENT, "#5A86B0", AMBER, RED]
    base_y, h = 8, 20
    widths = [80, 58, 38, 18]
    for i, ((layer, pct, n), w, c) in enumerate(zip(rows, widths, cols)):
        y = base_y + i * h
        wt = widths[i + 1] if i + 1 < len(widths) else 4
        ax.add_patch(Polygon([(50 - w / 2, y), (50 + w / 2, y), (50 + wt / 2, y + h), (50 - wt / 2, y + h)],
                             closed=True, fc=c, ec="white", lw=2))
        if i < 3:
            ax.text(50, y + h / 2, f"{layer}\n{pct}%  ·  ~{n} tests", ha="center", va="center", fontsize=8.5,
                    color="white", fontweight="bold")
        else:
            ax.text(50, y + h / 2 - 2, f"{pct}%", ha="center", va="center", fontsize=8, color="white",
                    fontweight="bold")
    notes = ["Pure progression logic: fast, 32 states", "Scorer → progression → record seams; replay",
             "Teacher/parent explanations, readable", "2 critical journeys only"]
    notes[3] = "End-to-end UI · 2% · ~8 tests\n" + notes[3]
    for i, t in enumerate(notes):
        mid = (widths[i] + (widths[i + 1] if i + 1 < len(widths) else 4)) / 4
        ax.text(50 + mid + 4, base_y + i * h + h / 2, t, fontsize=7.4, va="center", color=MUTED, ha="left")
    save(fig, "test_pyramid.png")


# ===================================================================== QUALITY
def quality():
    q = core.quality_metrics()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw={"width_ratios": [1.3, 1]})
    bars = a1.bar(["Found before release", "Found after release"], [core.DEFECTS_PRE, core.DEFECTS_POST],
                  color=[ACCENT, RED], width=0.55)
    for b in bars:
        a1.text(b.get_x() + b.get_width() / 2, b.get_height() + 1, int(b.get_height()), ha="center", fontsize=10,
                fontweight="bold")
    a1.set_ylim(0, 55)
    a1.set_ylabel("Defects")
    a1.set_title(f"Defects in {core.KLOC} KLOC (comparable build)", fontsize=10, fontweight="bold")
    for s in ("top", "right"):
        a1.spines[s].set_visible(False)
    a2.pie([core.DEFECTS_PRE, core.DEFECTS_POST], colors=[ACCENT, RED], startangle=90, counterclock=False,
           wedgeprops=dict(width=0.32, edgecolor="white"))
    a2.text(0, 0.08, f"{q['dre']:.0f}%", ha="center", va="center", fontsize=20, fontweight="bold", color=INK)
    a2.text(0, -0.22, "DRE", ha="center", va="center", fontsize=9, color=MUTED)
    a2.set_title("Defect Removal Efficiency = 47 / 50", fontsize=10, fontweight="bold")
    fig.tight_layout()
    save(fig, "quality_defects.png")


# ===================================================================== AGILE
def burndown():
    days = list(range(11))
    ideal = core.ideal_burndown(18, 10)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(days, ideal, color=MUTED, ls="--", lw=1.4, label="Ideal")
    ax.plot(days, core.BURNDOWN_ACTUAL, color=ACCENT, marker="o", lw=2, label="Actual")
    ax.axvspan(0, 1, color=RED_FILL)
    ax.text(0.5, 3, "TDD red\nphase", ha="center", fontsize=7.5, color=RED)
    ax.set_xticks(days)
    ax.set_xlabel("Sprint day")
    ax.set_ylabel("Story points remaining")
    ax.set_ylim(0, 20)
    ax.set_title("Sprint 1 burndown (18 SP, 10 working days)", fontsize=10, fontweight="bold")
    ax.legend(frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    save(fig, "agile_burndown.png")


def velocity():
    f = core.velocity_forecast()
    pts = core.sprint_points()
    fig, ax = plt.subplots(figsize=(8, 3.8))
    labels = [f"S{s}" for s in pts]
    vals = list(core.VELOCITIES) + [None] * (len(pts) - len(core.VELOCITIES))
    planned = list(pts.values())
    ax.bar([i - 0.2 for i in range(len(pts))], planned, width=0.4, color="#C9D6E3", label="Planned SP")
    done = [v if v else 0 for v in vals]
    ax.bar([i + 0.2 for i in range(len(core.VELOCITIES))], done[:len(core.VELOCITIES)], width=0.4, color=ACCENT,
           label="Completed (S1 actual, S2–S3 projected)")
    ax.axhline(f["average"], color=AMBER, ls="--", lw=1.4)
    ax.text(len(pts) - 0.5, f["average"] + 0.6, f"average velocity {f['average']:.0f} SP", ha="right", fontsize=8,
            color=AMBER)
    ax.set_xticks(range(len(pts)))
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 27)
    ax.set_ylabel("Story points")
    ax.set_title(f"Velocity forecast: {f['remaining']} SP left ÷ {f['average']:.0f} = {f['sprints_left']} more "
                 f"sprints → done after S{f['total_sprints']}", fontsize=10, fontweight="bold")
    ax.legend(frameon=False, fontsize=8, loc="upper left", ncol=2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    save(fig, "agile_velocity.png")


def gantt():
    colours = {"Plan": ("#E4E1F7", "#3C3489"), "Build": (GREEN_FILL, GREEN), "Test": (RED_FILL, RED)}
    rows = core.GANTT
    n = len(rows)
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for s in range(1, 7):
        if s % 2 == 0:
            ax.axvspan(2 * s - 2, 2 * s, color="#F5F7FA", zorder=0)
    for i, (task, phase, a, b) in enumerate(rows):
        fc, ec = colours[phase]
        ax.barh(i, b - a + 1, left=a - 1, height=0.6, color=fc, edgecolor=ec, lw=1.1, zorder=2)
        ax.text(a - 1 + 0.12, i, f"wk {a}-{b}", va="center", fontsize=7.5, color=ec, zorder=3)
    ax.plot(core.RELEASE_WEEK - 0.5, n, marker="D", ms=10, color=RED, zorder=3)
    ax.set_yticks(range(n + 1))
    ax.set_yticklabels([r[0] for r in rows] + ["Production release (milestone)"])
    ax.invert_yaxis()
    ax.set_xlim(0, 12)
    ax.set_xticks([x + 0.5 for x in range(12)])
    ax.set_xticklabels([f"W{x + 1}" for x in range(12)])
    for s in range(1, 7):
        ax.text(2 * s - 1, -1.1, f"Sprint {s}", ha="center", fontsize=8.5, fontweight="bold", color=ACCENT)
    ax.set_ylim(n + 0.7, -1.5)
    ax.grid(axis="x", color="#E3E8EE", lw=0.8, zorder=1)
    ax.tick_params(axis="y", length=0)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(fc=colours[k][0], ec=colours[k][1], label=l) for k, l in
                       (("Plan", "Planning and design"), ("Build", "Development"), ("Test", "Testing and release"))],
              frameon=False, fontsize=8, loc="lower left", ncol=3, bbox_to_anchor=(0, -0.16))
    ax.set_title("Gantt chart: proposed 12-week plan (6 two-week sprints)", fontsize=10, fontweight="bold", pad=14)
    fig.tight_layout()
    save(fig, "agile_gantt.png")


# ===================================================================== PIPELINE
def pipeline():
    fig, ax = canvas(13, 4.2)
    title(ax, "CI/CD pipeline: a failing progression test blocks release", 95)
    steps = [("Commit /\npull request", FILL, INK), ("GATE 1\nTC-01..TC-50\n+ 100% branch cov.", AMBER_FILL, AMBER),
             ("GATE 2\nBDD scenarios\n(behave)", AMBER_FILL, AMBER), ("Staging\n+ E2E smoke", FILL, INK),
             ("Product Owner\napproval", FILL, INK), ("Release to\n200 schools", GREEN_FILL, GREEN)]
    xs = [8 + i * 16.8 for i in range(len(steps))]
    y = 60
    for x, (t, fc, ec) in zip(xs, steps):
        rbox(ax, x, y, 14, 22, t, fc=fc, ec=ec, fs=8, bold=True, r=1.5, color=ec, lw=1.5)
    for i in range(len(xs) - 1):
        arrow(ax, (xs[i] + 7, y), (xs[i + 1] - 7, y), label="pass" if i in (1, 2) else None, lfs=7.5,
              lpos=((xs[i] + xs[i + 1]) / 2, y + 4), lcolor=GREEN)
    rbox(ax, (xs[1] + xs[2]) / 2, 14, 34, 11, "BLOCKED: no merge, no deploy, no release", fc=RED_FILL, ec=RED,
         fs=8.5, bold=True, color=RED, r=1.5)
    for x in (xs[1], xs[2]):
        arrow(ax, (x, y - 11), (x, 19.5), color=RED, label="fail", lfs=7.5, lpos=(x + 2.8, 38), lcolor=RED)
    save(fig, "ci_pipeline.png")


if __name__ == "__main__":
    usecase()
    class_diagram()
    state_difficulty()
    state_streak()
    sequence()
    activity()
    tdd_cycle()
    test_pyramid()
    quality()
    burndown()
    velocity()
    gantt()
    pipeline()
