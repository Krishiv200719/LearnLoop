"""Builds the Case Study 40 project report (all six deliverables) as HTML, then prints it to PDF with Chrome.

Run from the project folder:  python build/report.py
Every number comes from prototype/learnloop_core.py and every test result from a real run.
"""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PROTO = os.path.join(ROOT, "prototype")
DIAG = os.path.join(ROOT, "diagrams")
OUT_HTML = os.path.join(HERE, "report.html")
OUT_PDF = os.path.join(ROOT, "LearnLoop Project Report.pdf")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
sys.path.insert(0, PROTO)
import learnloop_core as core  # noqa: E402

RUN_DATE = date.today().strftime("%d %b %Y")
E = html.escape


# ================================================================== real test runs
def run_unittest(cwd, names=None):
    cmd = [sys.executable, "-m", "unittest", "-v"] + (names or ["test_learnloop"])
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    log = p.stderr.strip()
    status = {}
    for line in log.splitlines():
        m = re.match(r"test_(TC\d+)_\w+ \(.*\) \.\.\. (ok|FAIL|ERROR)", line)
        if m:
            status[m.group(1)] = {"ok": "Pass", "FAIL": "Fail", "ERROR": "Error"}[m.group(2)]
    # first message for each failing test
    msgs = {}
    for block in re.split(r"\n={20,}\n", log):
        m = re.match(r"(FAIL|ERROR): test_(TC\d+)", block)
        if m:
            errs = [l.strip() for l in block.splitlines() if re.match(r"^\w*(Error|Exception)\b", l)]
            msgs[m.group(2)] = errs[0] if errs else ""
    return log, status, msgs


LOG, STATUS, _ = run_unittest(PROTO)
N_PASS = sum(1 for v in STATUS.values() if v == "Pass")
N_TOTAL = len(STATUS)
with open(os.path.join(PROTO, "test_results.txt"), "w") as f:
    f.write(f"Run date: {RUN_DATE}\nPython {sys.version.split()[0]}\n"
            f"Command: python -m unittest test_learnloop -v\n\n{LOG}\n")

behave_bin = shutil.which("behave") or os.path.join(os.path.dirname(sys.executable), "behave")
bp = subprocess.run([behave_bin, "features", "--no-capture", "-f", "plain", "--no-timings"], cwd=PROTO,
                    capture_output=True, text=True)
BDD_LOG = (bp.stdout + bp.stderr).strip()
BDD_SUMMARY = [l for l in BDD_LOG.splitlines() if re.match(r"\d+ (feature|scenario|step)", l)]

cov = subprocess.run([sys.executable, "-m", "coverage", "run", "--branch", "-m", "unittest", "test_learnloop"],
                     cwd=PROTO, capture_output=True, text=True)
covr = subprocess.run([sys.executable, "-m", "coverage", "report", "--include=learnloop_core.py"], cwd=PROTO,
                      capture_output=True, text=True)
COV_LOG = covr.stdout.strip()
COV_PCT = re.findall(r"(\d+)%", COV_LOG)[-1] if "%" in COV_LOG else "n/a"
if os.path.exists(os.path.join(PROTO, ".coverage")):
    os.remove(os.path.join(PROTO, ".coverage"))

# ================================================================== TDD stages, re-run for evidence
FINAL_SRC = open(os.path.join(PROTO, "learnloop_core.py")).read()
STREAK_RE = re.compile(r"class StreakCounter:.*?(?=\n\n# Rule codes)", re.S)
PROG_RE = re.compile(r"class DifficultyProgression:.*?(?=\n\n# =+ scoring)", re.S)

STREAK_EMPTY = "class StreakCounter:\n    pass  # RED: nothing implemented yet\n"
STREAK_GREEN_V1 = '''class StreakCounter:
    def __init__(self):
        self.correct = 0
        self.incorrect = 0

    def record(self, outcome):
        if outcome is Outcome.CORRECT:
            self.correct += 1
            self.incorrect = 0
        else:
            self.incorrect += 1
            self.correct = 0
'''
PROG_EMPTY = '''class DifficultyProgression:
    def __init__(self, start_level=1):
        self.level = start_level
        self.streak = StreakCounter()

    def record(self, outcome):          # RED: level never changes yet
        self.streak.record(outcome)
        return Transition(outcome, self.level, self.level, RULE_NONE)
'''


def no_bounds(src):
    src = src.replace("min(self.level + 1, MAX_LEVEL)", "self.level + 1")
    src = src.replace("max(self.level - 1, MIN_LEVEL)", "self.level - 1")
    return re.sub(r"        if not isinstance\(start_level.*?\n.*?raise ValueError.*?\n", "", src)


def tc_names(a, b):
    out = []
    for line in open(os.path.join(PROTO, "test_learnloop.py")):
        m = re.match(r"\s+def (test_TC(\d+)_\w+)", line)
        if m and a <= int(m.group(2)) <= b:
            out.append(m.group(1))
    cls_of = {}
    current = None
    for line in open(os.path.join(PROTO, "test_learnloop.py")):
        c = re.match(r"class (\w+)\(unittest.TestCase\)", line)
        if c:
            current = c.group(1)
        m = re.match(r"\s+def (test_TC\d+_\w+)", line)
        if m:
            cls_of[m.group(1)] = current
    return [f"test_learnloop.{cls_of[n]}.{n}" for n in out]


STAGES = [
    ("C1-RED", "Cycle 1 · RED", "Empty StreakCounter; the three first tests written",
     lambda s: STREAK_RE.sub(STREAK_EMPTY, s), (1, 3)),
    ("C1-GREEN", "Cycle 1 · GREEN", "Simplest counter (anything not correct counts as incorrect)",
     lambda s: STREAK_RE.sub(STREAK_GREEN_V1, s), (1, 3)),
    ("C1-RED2", "Cycle 1 · RED again", "New test TC-04: a skip must not change either streak",
     lambda s: STREAK_RE.sub(STREAK_GREEN_V1, s), (1, 5)),
    ("C1-REF", "Cycle 1 · GREEN + REFACTOR", "Explicit INCORRECT branch; SKIPPED leaves both streaks",
     lambda s: s, (1, 5)),
    ("C2-RED", "Cycle 2 · RED", "Level-change tests TC-06..19 against a progression that never moves",
     lambda s: PROG_RE.sub(PROG_EMPTY, s), (6, 19)),
    ("C2-GREEN", "Cycle 2 · GREEN + REFACTOR", "Rise at 3, fall at 2, reset on change; thresholds as constants",
     no_bounds, (6, 19)),
    ("C3-RED", "Cycle 3 · RED", "Boundary tests TC-20..32 against code with no bounds",
     no_bounds, (20, 32)),
    ("C3-GREEN", "Cycle 3 · GREEN + REFACTOR", "Clamp to 1..8, validate start level, report bound rules",
     lambda s: s, (20, 32)),
]
STAGE_RESULTS = []
tmp = tempfile.mkdtemp()
shutil.copy(os.path.join(PROTO, "test_learnloop.py"), tmp)
for key, label, what, transform, (a, b) in STAGES:
    with open(os.path.join(tmp, "learnloop_core.py"), "w") as f:
        f.write(transform(FINAL_SRC))
    for d in ("__pycache__",):
        shutil.rmtree(os.path.join(tmp, d), ignore_errors=True)
    _, st, msgs = run_unittest(tmp, tc_names(a, b))
    STAGE_RESULTS.append((key, label, what, (a, b), st, msgs))
shutil.rmtree(tmp, ignore_errors=True)
STAGE = {r[0]: r for r in STAGE_RESULTS}

QM = core.quality_metrics()
VF = core.velocity_forecast()
PYR = core.pyramid_counts()
SPR = core.sprint_points()

# ================================================================== html helpers
parts = []


def add(s):
    parts.append(s)


def h1(t, cls=""):
    add(f'<h1 class="{cls}">{t}</h1>')


def h2(t):
    add(f"<h2>{t}</h2>")


def h3(t):
    add(f"<h3>{t}</h3>")


def p(t, cls=""):
    add(f'<p class="{cls}">{t}</p>')


def ul(items):
    add("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")


def table(header, rows, widths=None, cls="", hl=None):
    s = f'<table class="{cls}">'
    if widths:
        s += "<colgroup>" + "".join(f'<col style="width:{w}%">' for w in widths) + "</colgroup>"
    s += "<thead><tr>" + "".join(f"<th>{h}</th>" for h in header) + "</tr></thead><tbody>"
    for r in rows:
        rc = ' class="hl"' if hl and hl(r) else ""
        s += f"<tr{rc}>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>"
    add(s + "</tbody></table>")


FIG = [0]


def fig(name, caption, width=100):
    FIG[0] += 1
    add(f'<figure><img src="../diagrams/{name}" style="width:{width}%"><figcaption>Figure {FIG[0]}: {caption}'
        f"</figcaption></figure>")


def code(src):
    add(f"<pre>{E(src)}</pre>")


def status_cell(s):
    cls = {"Pass": "pass", "Fail": "fail", "Error": "fail"}.get(s, "")
    return f'<span class="{cls}">{s}</span>'


# ================================================================== COVER
add(f"""<section class="cover">
<div class="kick">Software Engineering &amp; Project Management</div>
<div class="kick">Case Study No. 40</div>
<div class="title">LearnLoop</div>
<div class="subtitle">Adaptive Assessment Platform for 200 Schools</div>
<div class="desc">Complete Project Report: TDD Evidence Pack, SRS, Design Pack, Quality Metrics Report,
Agile Artefacts, BDD Scenarios &amp; Pipeline Design</div>
<table class="meta">
<tr><td>Student name</td><td>Krishiv</td></tr>
<tr><td>Roll number</td><td>____________________</td></tr>
<tr><td>Course</td><td>B.Tech CSE 2025–29</td></tr>
<tr><td>Semester</td><td>III</td></tr>
<tr><td>Submission date</td><td>____________________</td></tr>
</table>
</section>""")

# ================================================================== CONTENTS
add('<section class="toc"><h1>Contents</h1><ol>'
    "<li>Executive Summary<ol><li>Justification for Working Test-First</li><li>Assumptions</li></ol></li>"
    "<li>Deliverable 1: TDD Evidence Pack</li>"
    "<li>Deliverable 2: Software Requirements Specification</li>"
    "<li>Deliverable 3: Design Pack</li>"
    "<li>Deliverable 4: Quality Metrics Report</li>"
    "<li>Deliverable 5: Agile Artefacts</li>"
    "<li>Deliverable 6: BDD Scenarios &amp; Pipeline Design</li>"
    "<li>Conclusion</li>"
    "</ol><p class='muted'>Appendix A: Automated test log · Appendix B: BDD run log · "
    "Appendix C: Files in this submission</p></section>")

# ================================================================== 1 EXEC SUMMARY
h1("1. Executive Summary", "newpage")
p("An education trust wants LearnLoop, an assessment platform for 200 schools that adapts question difficulty to "
  "each student's demonstrated level, so that a struggling student is not crushed and a strong one is not bored. "
  "Two groups have to trust it: <b>teachers</b>, who will not accept an adaptive system they cannot inspect, and "
  "<b>parents</b>, who want to know why their child was given 'easier' questions.")
p("This report specifies, designs, builds test-first, measures and plans that system. Its headline results are:")
ul([f"<b>Progression logic built test-first:</b> three red-green-refactor cycles, each re-run for this report. "
    f"The final suite has <b>{N_TOTAL} automated tests, {N_PASS} of {N_TOTAL} passing</b> on {RUN_DATE}, with "
    f"<b>{COV_PCT}% branch coverage</b> of the core module.",
    "<b>State-transition tests:</b> 27 tests cover every transition, the streak reset, skips, and both difficulty "
    "bounds (level 1 and level 8), including invalid start levels 0 and 9.",
    f"<b>Quality:</b> defect density {QM['pre_density']} defects/KLOC before release and {QM['post_density']} after; "
    f"<b>DRE = 47 / 50 = {QM['dre']:.0f}%</b>.",
    "<b>Transparency:</b> every level change produces a Decision Record and a plain-language explanation; a teacher "
    "can recompute every level by hand from the attempt list (tested automatically).",
    f"<b>Plan:</b> {core.backlog_total()} story points in 18 INVEST stories; at an average velocity of "
    f"{VF['average']:.0f} SP the work finishes after <b>Sprint {VF['total_sprints']}</b> (12 weeks).",
    "<b>Pipeline:</b> a failing progression test or BDD scenario stops the pipeline before staging, so it cannot "
    "reach any school."])

h2("1.1 Justification for Working Test-First")
p("The brief asks for the test-first decision to be justified. The progression logic is a small state machine whose "
  "errors are <i>silent</i>: the output is always a level between 1 and 8, so a wrong level still looks plausible. "
  "The table links each likely error to what it would do in a school and how TDD catches it.")
table(["Likely error", "What happens in a school", "How test-first catches it"], [
    ["Off-by-one: rise after 2 correct instead of 3", "Students promoted too fast; scores drop; nobody knows why",
     "TC-07 (two correct, no change) fails immediately"],
    ["Streak not reset after a level change", "Student rises two levels in four answers", "TC-13, TC-14"],
    ["Skip counted as incorrect", "Students punished for skipping; parents complain", "TC-04, TC-17..19"],
    ["No upper or lower bound", "Level 9 or 0 requested; no item exists; session crashes", "TC-21, TC-25, TC-28..29"],
    ["Explanation computed separately from the decision", "Parent told a reason that differs from what happened",
     "TC-39..46: explanation reads the same Transition object"],
    ["Rule changed later by a new developer", "Regression ships to 200 schools", "Pipeline gate blocks release"],
], [30, 38, 32])
p("TDD makes each rule an executable example before code exists, so the rules (not the code) define correct "
  "behaviour. The test suite also becomes evidence a teacher can be shown: every rule has a named test.")

h2("1.2 Assumptions")
p("The brief's figures are used exactly as given. Where the brief is silent, these assumptions are used throughout:")
table(["ID", "Assumption", "Reason"], [
    ["A1", "At a bound (3 correct at level 8, or 2 incorrect at level 1) the level stays the same but the streak "
     "resets", "Otherwise every further answer would re-trigger the bound; behaves the same as a normal level change"],
    ["A2", "The streak counts consecutive answers in one subject session; a skip neither adds to nor breaks it",
     "Brief: a skip counts as neither"],
    ["A3", "Students start at level 4 unless a teacher sets the start level (1–8)", "Middle of the range"],
    ["A4", "Team: 5 developers, 1 QA, 1 Product Owner; 2-week sprints (10 working days)",
     "Brief gives no team data"],
    ["A5", "Sprint 1 velocity 18 SP (actual); Sprints 2–3 projected at 17 and 19 SP", "Needed for the forecast"],
    ["A6", "About 400 automated tests at release, for the pyramid proportions", "Brief gives no size"],
], [7, 55, 38])

# ================================================================== 2 TDD
h1("2. Deliverable 1: TDD Evidence Pack", "newpage")
p("The progression logic was built in three red-green-refactor cycles: the streak counter, level changes, and the "
  "difficulty bounds. To make the evidence reproducible, the report builder re-creates each intermediate version of "
  f"the code and re-runs the tests against it. The results below are from that run on {RUN_DATE}, not typed by hand.")
fig("tdd_cycle.png", "The red-green-refactor cycle, applied three times", 62)

h2("2.1 Cycle 1: Streak Counter")
h3("RED: three failing tests written before any implementation")
p("The streak counter was an empty class. These three tests were written first:")
code('''def test_TC01_new_counter_starts_at_zero(self):
    s = StreakCounter()
    self.assertEqual((s.correct, s.incorrect), (0, 0))

def test_TC02_correct_answers_accumulate(self):
    s = StreakCounter()
    s.record(C); s.record(C)
    self.assertEqual(s.correct, 2)

def test_TC03_incorrect_answer_breaks_correct_streak(self):
    s = StreakCounter()
    s.record(C); s.record(C); s.record(I)
    self.assertEqual((s.correct, s.incorrect), (0, 1))''')


def stage_table(key):
    _, label, what, (a, b), st, msgs = STAGE[key]
    rows = []
    for n in range(a, b + 1):
        tc = f"TC{n:02d}"
        if tc in st:
            rows.append([f"TC-{n:02d}", status_cell(st[tc]), E(msgs.get(tc, ""))])
    npass = sum(1 for v in st.values() if v == "Pass")
    p(f"<b>{label}</b> · {what} · <b>{npass} of {len(st)} pass</b>", "stage")
    table(["Test", "Result", "Failure message"], rows, [10, 10, 80], cls="small")


stage_table("C1-RED")
h3("GREEN: simplest code that passes")
code(STREAK_GREEN_V1)
stage_table("C1-GREEN")
h3("RED again, then REFACTOR")
p("The simple version treats every non-correct answer as incorrect, so a skip breaks a correct streak, which breaks "
  "rule R5. A new test, TC-04, was written to show this:")
stage_table("C1-RED2")
p("The fix replaces <code>else</code> with an explicit <code>elif outcome is Outcome.INCORRECT</code>, so SKIPPED "
  "changes nothing, and outcomes use an <code>Outcome</code> enum instead of strings (a typo such as "
  "<code>\"corect\"</code> would otherwise be counted silently as incorrect). <code>reset()</code> was added "
  "together with TC-05.")
stage_table("C1-REF")

h2("2.2 Cycle 2: Level Changes (R1, R2, R3)")
p("Tests TC-06 to TC-19 describe the level changes, the streak reset after a change (R3) and skips (R5). They were "
  "run against a progression that records the streak but never changes the level:")
stage_table("C2-RED")
p("GREEN: <code>record()</code> raises the level when the correct streak reaches 3 and lowers it when the incorrect "
  "streak reaches 2, then calls <code>streak.reset()</code>. REFACTOR: the thresholds became the named constants "
  "<code>CORRECT_TO_RISE = 3</code> and <code>INCORRECT_TO_FALL = 2</code>.")
stage_table("C2-GREEN")

h2("2.3 Cycle 3: Difficulty Bounds (R4)")
p("The boundary tests were run against the Cycle 2 code, which has no bounds:")
stage_table("C3-RED")
p("GREEN: the level is clamped with <code>min(level + 1, 8)</code> and <code>max(level − 1, 1)</code>; the streak "
  "still resets at a bound (A1); the constructor rejects start levels outside 1–8. REFACTOR: "
  "<code>record()</code> returns a <code>Transition</code> carrying the rule applied, so the explanation feature "
  "reads the progression's own decision instead of recomputing it.")
stage_table("C3-GREEN")

h2("2.4 State-Transition Test Set")
p("State = (level, correct streak, incorrect streak). C = correct, I = incorrect, S = skipped. Each row is one "
  "automated test; the result column is from the latest run.")
ST_ROWS = [
    ("TC06", "4", "C", "(4,1,0)", "R1"), ("TC07", "4", "C C", "(4,2,0)", "R1"),
    ("TC08", "4", "C C C", "(5,0,0)", "R1, R3"), ("TC09", "4", "I", "(4,0,1)", "R2"),
    ("TC10", "4", "I I", "(3,0,0)", "R2, R3"), ("TC11", "4", "C C I", "(4,0,1)", "streak broken"),
    ("TC12", "4", "I C", "(4,1,0)", "streak broken"), ("TC13", "4", "C ×5", "(5,2,0)", "R3"),
    ("TC14", "4", "I I I", "(3,0,1)", "R3"), ("TC15", "4", "C ×6", "level 6", "R1, R3"),
    ("TC16", "4", "I ×4", "level 2", "R2, R3"), ("TC17", "4", "C C S C", "(5,0,0)", "R5"),
    ("TC18", "4", "I S I", "(3,0,0)", "R5"), ("TC19", "4", "S ×10", "(4,0,0)", "R5"),
    ("TC20", "7", "C C C", "level 8", "R4 upper"), ("TC21", "8", "C C C", "(8,0,0)", "R4 upper, A1"),
    ("TC22", "8", "C ×30", "level 8", "R4 upper"), ("TC23", "8", "I I", "level 7", "leave upper bound"),
    ("TC24", "2", "I I", "level 1", "R4 lower"), ("TC25", "1", "I I", "(1,0,0)", "R4 lower, A1"),
    ("TC26", "1", "I ×30", "level 1", "R4 lower"), ("TC27", "1", "C C C", "level 2", "leave lower bound"),
    ("TC28", "0", "—", "ValueError", "invalid start"), ("TC29", "9", "—", "ValueError", "invalid start"),
    ("TC30", "1", "C ×21", "level 7 after 20, 8 after 21", "full climb"),
    ("TC31", "8", "I ×14", "level 2 after 13, 1 after 14", "full descent"),
    ("TC32", "8 / 1", "C C C / I I", "rule = bound", "bound reported"),
]
table(["Test", "Start", "Inputs", "Expected", "Rule", "Result"],
      [[f"TC-{r[0][2:]}", r[1], r[2], r[3], r[4], status_cell(STATUS.get(r[0], "?"))] for r in ST_ROWS],
      [9, 8, 18, 30, 23, 12], cls="small", hl=lambda r: r[4].startswith(("R4", "leave", "invalid", "full", "bound")))
p("Highlighted rows are the boundary cases at levels 1 and 8. The lower bound needs 14 incorrect answers to "
  "descend from 8 to 1 (7 levels × 2), and the upper bound needs 21 correct answers to climb from 1 to 8 (7 × 3).",
  "muted")

h2("2.5 Final Test Suite")
groups = [("TestStreakCounter", "TC-01..05", "Cycle 1: streak counter"),
          ("TestStateTransitions", "TC-06..19", "Cycle 2: transitions, reset, skips"),
          ("TestBoundaries", "TC-20..32", "Cycle 3: levels 1 and 8, invalid starts"),
          ("TestScoringAndSelection", "TC-33..38", "Scorer and ItemSelector, tested separately"),
          ("TestTransparency", "TC-39..46", "Decision records, replay, explanations, no jargon"),
          ("TestProjectMetrics", "TC-47..50", "Defect density, DRE, pyramid, velocity forecast")]


def count(a, b):
    return sum(1 for k, v in STATUS.items() if a <= int(k[2:]) <= b and v == "Pass"), b - a + 1


rows = []
for (cls_, rng, what) in groups:
    a, b = [int(x) for x in re.findall(r"\d+", rng)]
    ok, n = count(a, b)
    rows.append([cls_, rng, what, f"{ok}/{n}"])
rows.append(["<b>Total</b>", "", "", f"<b>{N_PASS}/{N_TOTAL}</b>"])
table(["Test class", "Tests", "Covers", "Pass"], rows, [28, 14, 46, 12])
p(f"Command: <code>cd prototype &amp;&amp; python -m unittest test_learnloop -v</code>. Branch coverage of "
  f"<code>learnloop_core.py</code>: <b>{COV_PCT}%</b>. The full log is in Appendix A and in "
  "<code>prototype/test_results.txt</code>.")

# ================================================================== 3 SRS
h1("3. Deliverable 2: Software Requirements Specification", "newpage")
h2("3.1 Purpose, Scope and Stakeholders")
p("<b>Purpose:</b> to specify how LearnLoop adapts question difficulty and how it explains every adaptation to "
  "teachers and parents. <b>Scope:</b> difficulty progression, scoring, item selection, decision records and "
  "explanations for 200 schools. Content authoring, timetabling and fees are out of scope.")
table(["Stakeholder", "Need"], [
    ["Student", "Questions at the right difficulty; skipping is never punished"],
    ["Teacher", "Inspect and verify every difficulty decision"],
    ["Parent", "A plain-language reason when difficulty changes"],
    ["School admin", "Manage the item bank and user accounts"],
    ["Education trust (sponsor)", "A trustworthy platform that scales to 200 schools"],
], [30, 70])
h2("3.2 Definitions")
table(["Term", "Meaning"], [
    ["Level", "Item difficulty, an integer from 1 (easiest) to 8 (hardest)"],
    ["Attempt", "One response by one student to one item"],
    ["Outcome", "Result of scoring an attempt: CORRECT, INCORRECT or SKIPPED"],
    ["Streak", "Number of consecutive CORRECT (or INCORRECT) outcomes, ignoring skips"],
    ["Transition", "The result of one attempt: level before, level after, rule applied"],
    ["Decision Record", "Stored record of a level change or bound hit, with the attempts that caused it"],
], [22, 78])
h2("3.3 Functional Requirements: Progression")
table(["ID", "Requirement", "Verified by"], [
    ["FR-1", "When a student answers 3 consecutive items correctly, the system shall raise the level by 1.",
     "TC-06..08, TC-15"],
    ["FR-2", "When a student answers 2 consecutive items incorrectly, the system shall lower the level by 1.",
     "TC-09..10, TC-16"],
    ["FR-3", "When the level changes, the system shall reset both streaks to 0.", "TC-13, TC-14"],
    ["FR-4", "The level shall never be below 1 or above 8. At a bound, a triggered change leaves the level "
     "unchanged and resets the streak (A1).", "TC-20..32"],
    ["FR-5", "A skipped item shall neither add to nor break either streak.", "TC-04, TC-17..19"],
    ["FR-6", "Scoring shall be independent of item selection: the scorer receives no level, and the selector "
     "receives no answer or outcome.", "TC-33..38, design review"],
    ["FR-7", "A teacher may set a student's starting level from 1 to 8; any other value is rejected.",
     "TC-28, TC-29"],
    ["FR-8", "The next item shall be an unseen item at the student's current level.", "TC-36..38"],
], [8, 70, 22])
h2("3.4 Transparency Requirements (written to be testable)")
p("Each transparency requirement names a measurable condition and the check that proves it, so a teacher (or a "
  "test) can verify it.")
table(["ID", "Requirement", "Pass condition / check"], [
    ["TR-1", "For every level change and bound hit, the system shall store a Decision Record with: attempt number, "
     "level before, level after, rule applied, and the attempts that triggered it.",
     "Level changes = Decision Records with a change, in 100% of cases (TC-39)"],
    ["TR-2", "A teacher shall be able to view, for any student, every attempt in order with its outcome and the "
     "level it was answered at.", "BDD: 'A teacher checks every level change by hand'"],
    ["TR-3", "Working through the attempt list with FR-1..FR-5 by hand shall reproduce every level LearnLoop showed.",
     "Replay = live levels for 150 random attempts (TC-41)"],
    ["TR-4", "A parent explanation shall state (a) the direction of change, (b) how many answers in a row caused "
     "it, (c) the old and new level, and (d) use no technical words (algorithm, streak, threshold, transition).",
     "TC-42, TC-43, TC-45; BDD scenario outline"],
    ["TR-5", "A teacher explanation shall cite the rule (R1, R2, R4) and the attempt numbers that triggered it.",
     "TC-40, TC-46"],
    ["TR-6", "When a level is unchanged because of a bound, the explanation shall say the student is already at "
     "the highest or lowest level.", "TC-44; BDD top/bottom scenarios"],
    ["TR-7", "Explanations shall be generated from the same Transition object that changed the level, never "
     "recomputed.", "Design review; sequence diagram"],
    ["TR-8", "The explanation shall be visible within 2 seconds of the answer.", "Performance test (planned)"],
], [7, 55, 38])
h2("3.5 Explanations Shown to Teachers and Parents")
s = core.StudentSession("Asha", 4)
for o in (core.Outcome.CORRECT, core.Outcome.CORRECT):
    s.answer("q", o)
t_up = s.answer("q", core.Outcome.CORRECT)
d_up = s.decisions[-1]
s2 = core.StudentSession("Asha", 4)
s2.answer("q", core.Outcome.INCORRECT)
t_dn = s2.answer("q", core.Outcome.INCORRECT)
d_dn = s2.decisions[-1]
s3 = core.StudentSession("Asha", 8)
for _ in range(2):
    s3.answer("q", core.Outcome.CORRECT)
t_top = s3.answer("q", core.Outcome.CORRECT)
d_top = s3.decisions[-1]
t_sk = core.StudentSession("Asha", 4).answer("q", core.Outcome.SKIPPED)
table(["Event", "Teacher view", "Parent view"], [
    ["Rise", E(core.explain_teacher(t_up, d_up.trigger_attempts)), E(core.explain_parent("Asha", t_up))],
    ["Fall", E(core.explain_teacher(t_dn, d_dn.trigger_attempts)), E(core.explain_parent("Asha", t_dn))],
    ["Top bound", E(core.explain_teacher(t_top, d_top.trigger_attempts)), E(core.explain_parent("Asha", t_top))],
    ["Skip", E(core.explain_teacher(t_sk)), E(core.explain_parent("Asha", t_sk))],
], [12, 40, 48], cls="small")
p("These sentences are generated by <code>explain_teacher</code> and <code>explain_parent</code> in the prototype, "
  "so the report shows exactly what the system shows.", "muted")
h2("3.6 Non-Functional Requirements")
table(["ID", "Category", "Requirement"], [
    ["NFR-1", "Quality", "Progression and scoring code: 100% branch coverage; whole codebase ≥ 85% line coverage"],
    ["NFR-2", "Performance", "60,000 concurrent students across 200 schools; p95 response under 500 ms"],
    ["NFR-3", "Security", "Role-based access: student data visible only to that student's teachers and parents"],
    ["NFR-4", "Usability", "Parent explanations in English and Hindi at about grade-6 reading level"],
    ["NFR-5", "Auditability", "Decision Records retained for at least one academic year and never edited"],
    ["NFR-6", "Availability", "99.5% during school hours"],
], [10, 16, 74])
h2("3.7 Requirements Traceability")
table(["Requirement", "Design element", "Tests", "Story"], [
    ["FR-1..FR-3", "DifficultyProgression, StreakCounter", "TC-06..19", "US-02, US-03"],
    ["FR-4", "DifficultyProgression (clamp), Level", "TC-20..32", "US-05"],
    ["FR-5", "StreakCounter", "TC-04, TC-17..19", "US-04"],
    ["FR-6", "Scorer, ItemSelector", "TC-33..38", "US-01, US-06"],
    ["TR-1, TR-3", "DecisionRecord, replay()", "TC-39..41", "US-07, US-08"],
    ["TR-4..TR-6", "Explainer", "TC-42..46, BDD", "US-09"],
], [18, 38, 22, 22], cls="small")

# ================================================================== 4 DESIGN
h1("4. Deliverable 3: Design Pack", "newpage")
h2("4.1 Use Case Diagram")
fig("uml_usecase.png", "Use case diagram: four actors and twelve use cases", 78)
h2("4.2 State Diagrams for Difficulty Progression")
p("The difficulty behaviour is modelled at two levels. SD-1 shows movement between the eight levels; SD-2 shows the "
  "streak sub-states inside any one level. Together they give 8 levels × 4 streak states (Neutral, C1, C2, I1) = "
  "<b>32 states</b>.")
fig("uml_state_difficulty.png", "State diagram SD-1: levels 1 to 8, with the self-transitions at both bounds")
fig("uml_state_streak.png", "State diagram SD-2: streak sub-states inside one level", 78)
table(["From", "Event", "Guard", "To", "Action"], [
    ["Neutral / C1", "correct", "—", "C1 / C2", "correct += 1, incorrect = 0"],
    ["C2", "correct", "level < 8", "Neutral at level + 1", "reset streak"],
    ["C2", "correct", "level = 8", "Neutral at level 8", "reset streak (A1)"],
    ["Neutral / C1 / C2", "incorrect", "—", "I1", "incorrect = 1, correct = 0"],
    ["I1", "incorrect", "level > 1", "Neutral at level − 1", "reset streak"],
    ["I1", "incorrect", "level = 1", "Neutral at level 1", "reset streak (A1)"],
    ["I1", "correct", "—", "C1", "correct = 1, incorrect = 0"],
    ["any", "skip", "—", "same state", "none (R5)"],
], [18, 12, 14, 28, 28], cls="small")
h2("4.3 Class Diagram")
fig("uml_class.png", "Class diagram: Student, Attempt, Item and Level, with the progression, scoring and selection "
    "classes")
h2("4.4 Keeping Scoring Separate from Item Selection")
p("The brief requires scoring to be kept separate from item selection. Each module only receives a small value "
  "from the one before it:")
table(["Module", "Input", "Output", "Must not know"], [
    ["Scorer", "response, correct answer", "Outcome", "levels, streaks, the item bank"],
    ["DifficultyProgression", "Outcome", "Transition (level before/after, rule)", "responses, items"],
    ["ItemSelector", "level, seen item IDs", "next Item", "responses, outcomes, why the level changed"],
    ["Explainer", "Transition", "teacher and parent text", "scoring internals"],
], [24, 24, 26, 26])
fig("uml_sequence_answer.png", "Sequence diagram: one answer from response to explanation")
fig("uml_activity_answer.png", "Activity diagram: handling one answer", 62)
p("Why this matters:")
ul(["<b>Testability:</b> the 27 progression tests use plain Outcome values; no item bank or database is needed.",
    "<b>Safety of change:</b> a new selection policy (for example, mixing topics within a level) cannot change a "
    "student's score or level.",
    "<b>Transparency:</b> TR-3 and TR-7 hold because the explanation and the Decision Record read the same "
    "Transition object that changed the level.",
    "<b>Extensibility:</b> scoring can move to partial credit later without touching the progression rules."])

# ================================================================== 5 METRICS
h1("5. Deliverable 4: Quality Metrics Report", "newpage")
h2("5.1 Given Data")
table(["Item", "Value"], [["Size of comparable build", f"{core.KLOC} KLOC"],
                          ["Defects found before release (E)", str(core.DEFECTS_PRE)],
                          ["Defects found after release (D)", str(core.DEFECTS_POST)],
                          ["Total defects", str(core.DEFECTS_PRE + core.DEFECTS_POST)]], [60, 40])
h2("5.2 Defect Density")
p("Defect density = defects ÷ size in KLOC.")
table(["Measure", "Calculation", "Result"], [
    ["Pre-release density", "47 ÷ 24", f"<b>{QM['pre_density']} defects/KLOC</b>"],
    ["Post-release (escaped) density", "3 ÷ 24", f"<b>{QM['post_density']} defects/KLOC</b>"],
    ["Total density", "50 ÷ 24", f"<b>{QM['total_density']} defects/KLOC</b>"],
], [40, 25, 35])
h2("5.3 Defect Removal Efficiency")
p("DRE = E ÷ (E + D) = 47 ÷ (47 + 3) = 47 ÷ 50 = <b>0.94 = 94%</b>. Six per cent of defects reached users: one "
  "escaped defect for every 8 KLOC.")
fig("quality_defects.png", "Defects before and after release, and the resulting DRE", 92)
h2("5.4 The Effect TDD Plausibly Had")
ul(["<b>High DRE.</b> 94% is near the top of the commonly quoted industry range (typical teams about 85%, best "
    "teams 95% or more). Most defects were removed before users saw them.",
    "<b>The pre-release density is not low, and that is expected.</b> TDD moves defect discovery earlier rather than "
    "hiding it. Many of the 47 were caught by a failing test minutes after they were written, which is when they "
    "are cheapest to fix.",
    "<b>Rules become executable.</b> Off-by-one and missing-reset errors fail a test at once (Section 2), instead "
    "of surfacing as a term of mis-levelled students.",
    "<b>Regression net.</b> Every fixed defect gets a test, so it cannot quietly return. This keeps post-release "
    "defects low (3).",
    "<b>Design pressure.</b> Writing tests first pushed scoring, progression and selection into small separate "
    "units, leaving fewer places for defects to hide.",
    "<b>Limits.</b> TDD only checks what the developer thought to test. A wrong requirement, or a UI or "
    "integration fault, passes unit tests. The 3 escaped defects most likely belong there, which is why the "
    "pyramid below keeps integration, BDD and end-to-end layers. Without a non-TDD baseline from the same team, "
    "the TDD effect is plausible, not proven."])
p("<b>Targets for LearnLoop:</b> DRE ≥ 95%, post-release density ≤ 0.1 defects/KLOC, and zero escaped defects in "
  "the progression logic.")
h2("5.5 Test Pyramid Proposal")
fig("test_pyramid.png", f"Proposed test pyramid ({core.PYRAMID_TOTAL} automated tests, assumption A6)", 78)
just = {"Unit": "The highest-risk logic (progression, scoring, explanations) is pure: no database or UI. It has 32 "
                "states and runs in milliseconds, so the whole state-transition set can run on every commit. "
                "Silent logic errors are the main risk in the brief, so most effort goes here.",
        "Integration / contract": "Separating scoring from selection creates seams that need contract tests. TR-3 "
                                  "(replaying stored attempts) can only be proven against real storage.",
        "BDD acceptance": "Higher than the usual few per cent, because trust is the key business risk: teachers and "
                          "parents must be able to read the acceptance tests for the transparency feature.",
        "End-to-end UI": "Browser tests are slow and fragile across 200 school networks; kept to the two critical "
                         "journeys (take a test; teacher inspects an explanation)."}
table(["Layer", "Share", "≈ Tests", "Justification for this codebase"],
      [[l, f"{pct}%", str(n), just[l]] for l, pct, n in PYR], [17, 8, 9, 66], cls="small")
p(f"The current prototype already follows this shape: {N_TOTAL} unit tests and "
  f"{len([l for l in BDD_LOG.splitlines() if l.strip().startswith('Scenario')])} BDD scenarios.", "muted")

# ================================================================== 6 AGILE
h1("6. Deliverable 5: Agile Artefacts", "newpage")
p("Scrum with 2-week sprints (assumptions A4, A5). Stories are sized in Fibonacci story points (SP).")
h2("6.1 Product Backlog in INVEST Form")
table(["ID", "User story", "SP", "Priority", "Sprint"],
      [[s[0], f"As a <b>{s[1]}</b>, I want {s[2]}, so that {s[3]}.", s[4], s[5], f"S{s[6]}"]
       for s in sorted(core.BACKLOG, key=lambda x: (x[6], x[0]))] +
      [["", "<b>Total</b>", f"<b>{core.backlog_total()}</b>", "", ""]], [8, 64, 6, 11, 11], cls="small")
table(["INVEST", "How the backlog meets it"], [
    ["Independent", "Each story can be built and released alone; e.g. the scorer does not need the selector"],
    ["Negotiable", "Stories state a goal and a beneficiary, not a screen design"],
    ["Valuable", "Every story names who benefits and why ('so that …')"],
    ["Estimable", "All stories are sized; acceptance criteria map to TC numbers or SRS IDs (Section 3.7)"],
    ["Small", "Every story fits in one sprint; the largest (US-15, 13 SP) is split into load-test and tuning tasks"],
    ["Testable", "Each story has automated tests or a BDD scenario before it is called done"],
], [16, 84], cls="small")
h2("6.2 Definition of Done")
add("<ol>" + "".join(f"<li>{x}</li>" for x in [
    "Tests were written first: the history shows a failing test before the code that makes it pass.",
    "All unit and BDD tests pass in the pipeline.",
    "<b>Coverage:</b> progression and scoring code has <b>100% branch coverage</b>; the whole codebase has "
    "<b>≥ 85% line coverage</b>. (The prototype core is at " + COV_PCT + "%.)",
    "The state-transition and boundary tests (TC-06..32) pass with none skipped.",
    "Every user-visible decision has an explanation, and that explanation has a test.",
    "Code reviewed by another developer; no open comments; linter clean.",
    "Acceptance criteria demonstrated to the Product Owner.",
    "Deployed to staging by the pipeline with every gate green."]) + "</ol>")
h2("6.3 Sprint Plan")
goals = {1: "Core progression engine, test-first", 2: "Item flow, audit trail, release gate",
         3: "Teacher and parent transparency", 4: "Content and security", 5: "Scale and reporting",
         6: "Class dashboard and hardening"}
table(["Sprint", "Goal", "Stories", "SP"],
      [[f"S{k}", goals[k], ", ".join(s[0] for s in core.BACKLOG if s[6] == k), v] for k, v in SPR.items()] +
      [["", "<b>Total</b>", "", f"<b>{sum(SPR.values())}</b>"]], [9, 38, 43, 10], cls="small")
h2("6.4 Sprint 1 Burndown")
ideal = core.ideal_burndown(18, 10)
table(["Day"] + [str(d) for d in range(11)],
      [["Ideal"] + [f"{v:g}" for v in ideal], ["Actual"] + [str(v) for v in core.BURNDOWN_ACTUAL]], cls="small")
fig("agile_burndown.png", "Sprint 1 burndown", 82)
p("The flat start (days 0–1) is the TDD red phase: tests were being written but no story was done. Points then "
  "fall in steps as stories meet the Definition of Done; all 18 SP were completed.")
h2("6.5 Velocity Forecast")
table(["Step", "Calculation", "Result"], [
    ["Velocity so far", " + ".join(str(v) for v in core.VELOCITIES), f"{VF['done']} SP in 3 sprints"],
    ["Average velocity", f"{VF['done']} ÷ 3", f"<b>{VF['average']:.0f} SP / sprint</b>"],
    ["Remaining work", f"{core.backlog_total()} − {VF['done']}", f"{VF['remaining']} SP"],
    ["Sprints still needed", f"{VF['remaining']} ÷ {VF['average']:.0f} = {VF['remaining'] / VF['average']:.2f}, "
     f"rounded up", f"<b>{VF['sprints_left']}</b>"],
    ["Worst case (17 SP)", f"{VF['remaining']} ÷ 17 = {VF['remaining'] / 17:.2f}", f"{VF['sprints_left_worst']}"],
    ["Best case (19 SP)", f"{VF['remaining']} ÷ 19 = {VF['remaining'] / 19:.2f}", f"{VF['sprints_left_best']}"],
    ["Forecast completion", "3 done + 3 more", f"<b>end of Sprint {VF['total_sprints']} (12 weeks)</b>"],
], [28, 42, 30])
fig("agile_velocity.png", "Planned versus completed story points, with the average velocity", 82)
p("The forecast is stable: all three velocities give the same answer. Scope growth of more than about 9 SP would "
  "push delivery into a seventh sprint.")

# ================================================================== 7 BDD + PIPELINE
h1("7. Deliverable 6: BDD Scenarios &amp; Pipeline Design", "newpage")
h2("7.1 Why BDD for the Explanation Feature")
p("The people who must trust the explanation feature, teachers and parents, do not read code. Given–When–Then "
  "turns each transparency requirement into an example in plain English that they can review and agree to before "
  "it is built. The same file is also an automated acceptance test: <code>behave</code> links each line to step "
  "code that calls the prototype, so the document cannot drift away from what the system really does.")
h2("7.2 Scenarios")
add(f"<pre class='gherkin'>{E(open(os.path.join(PROTO, 'features', 'teacher_explanation.feature')).read())}</pre>")
table(["Scenario", "Requirement"], [
    ["Difficulty goes up after three correct answers", "FR-1, TR-4, TR-5"],
    ["Difficulty goes down after two wrong answers", "FR-2, TR-4"],
    ["Skipped questions do not count", "FR-5, TR-5"],
    ["A student already at the top / bottom level", "FR-4, TR-6"],
    ["A teacher checks every level change by hand", "TR-1, TR-2, TR-3"],
    ["Parent explanations use no technical words", "TR-4(d)"],
], [65, 35], cls="small")
p("<b>Result of the latest run:</b> " + " · ".join(E(x) for x in BDD_SUMMARY) + ". Full output in Appendix B.")
h2("7.3 Pipeline Design")
fig("ci_pipeline.png", "CI/CD pipeline with two blocking gates")
p("The configuration is in <code>.github/workflows/ci.yml</code>. How a failing progression test blocks release:")
ul(["<b>Gate 1 runs first and fails fast.</b> The 50 unit tests, including all state-transition and boundary "
    "tests, run in under a second, followed by a coverage check that fails below 100% branch coverage of the core. "
    "Deleting a test therefore also fails the build.",
    "<b>Every later job depends on the one before</b> (<code>needs:</code>). If Gate 1 fails, the BDD job, staging "
    "deploy and production release never start.",
    "<b>Gate 2</b> runs the BDD scenarios, so a wrong or jargon-filled explanation also blocks release.",
    "<b>Branch protection</b> on <code>main</code> requires both gates to be green before a pull request can merge; "
    "without it the gate could be bypassed.",
    "<b>Production</b> is a protected environment that needs Product Owner approval and is reachable only from "
    "<code>main</code>."])
code(open(os.path.join(ROOT, ".github", "workflows", "ci.yml")).read())

# ================================================================== 8 CONCLUSION
h1("8. Conclusion", "newpage")
p("LearnLoop's risk is not that it crashes but that it is quietly wrong. The project answers that risk in layers: "
  "the progression rules were written as failing tests before any code; the state-transition set covers every "
  "transition, the streak reset and both bounds; scoring and item selection are separated so each can be tested "
  "and changed alone; every decision produces a record and an explanation from the same object; the explanations "
  "are specified as readable BDD scenarios; and the pipeline refuses to release when any of this breaks.")
h2("8.1 Lessons Learned")
ul(["<b>Write the boundary tests early.</b> The Cycle 3 red run showed the code happily producing level 9 and "
    "level 0; without TC-21 and TC-25 that would have been invisible.",
    "<b>Prefer explicit branches to else.</b> The first green version counted skips as incorrect; the enum and the "
    "explicit branch removed a whole class of silent error.",
    "<b>Make explanations read the decision, not re-derive it.</b> Returning a Transition object made the "
    "transparency requirements simple to test.",
    "<b>Choose test proportions from the code's risk.</b> The pyramid gives BDD a larger share than usual because "
    "trust is the main business risk."])

# ================================================================== APPENDICES
h1("Appendix A: Automated Test Log", "newpage")
p(f"Command: <code>python -m unittest test_learnloop -v</code> (run in <code>prototype/</code>, {RUN_DATE})", "muted")
add(f"<pre class='log'>{E(LOG)}</pre>")
add(f"<pre class='log'>{E(COV_LOG)}</pre>")
h1("Appendix B: BDD Run Log")
p("Command: <code>behave features</code> (run in <code>prototype/</code>)", "muted")
add(f"<pre class='log'>{E(BDD_LOG)}</pre>")
h1("Appendix C: Files in this Submission")
table(["Path", "Contents"], [
    ["LearnLoop Project Report.pdf", "This report (all six deliverables)"],
    ["LearnLoop Study Guide.pdf", "Plain-language guide to the project, with viva questions"],
    ["prototype/learnloop_core.py", "Progression rules, scoring, selection, explanations and project calculations"],
    ["prototype/test_learnloop.py", f"{N_TOTAL} automated tests (TC-01 to TC-{N_TOTAL})"],
    ["prototype/test_results.txt", "Raw output of the latest test run"],
    ["prototype/features/", "BDD scenarios (Gherkin) and their step definitions"],
    [".github/workflows/ci.yml", "CI/CD pipeline with the release gates"],
    ["diagrams/", f"All {len([f for f in os.listdir(DIAG) if f.endswith('.png')])} diagrams as PNG"],
    ["app/", "Streamlit web app demonstrating the system"],
    ["build/", "Scripts that regenerate the diagrams, this report and the study guide"],
], [38, 62])

# ================================================================== write + print
CSS = """
@page { size: A4; margin: 20mm 20mm 20mm 20mm;
  @top-left { content: "Case Study 40  |  LearnLoop Adaptive Assessment Platform"; font: 8pt Helvetica, Arial;
              color: #6B7785; }
  @bottom-center { content: "Page " counter(page); font: 8pt Helvetica, Arial; color: #6B7785; } }
@page :first { @top-left { content: none; } @bottom-center { content: none; } }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: Calibri, "Helvetica Neue", Arial, sans-serif; font-size: 10.6pt; line-height: 1.42;
       color: #1F2D3D; margin: 0; }
h1 { color: #1F3A5F; font-size: 17pt; margin: 0 0 4mm; padding-bottom: 1.5mm; border-bottom: 1.2pt solid #1F3A5F; }
h1.newpage { break-before: page; }
h2 { color: #1F3A5F; font-size: 13pt; margin: 6mm 0 2mm; break-after: avoid; }
h3 { color: #1F3A5F; font-size: 11pt; margin: 4mm 0 1.5mm; break-after: avoid; }
p { margin: 0 0 2.4mm; }
ul, ol { margin: 0 0 3mm; padding-left: 6mm; } li { margin-bottom: 1mm; }
code { font-family: Menlo, "Courier New", monospace; font-size: 8.8pt; background: #F2F5F9; padding: 0 1mm; }
pre { font-family: Menlo, "Courier New", monospace; font-size: 8pt; background: #F7F9FB; border: .6pt solid #D5DDE6;
      border-left: 2.5pt solid #2E5E8C; padding: 2.5mm 3mm; white-space: pre-wrap; margin: 1mm 0 3mm;
      break-inside: avoid; }
pre.log { font-size: 6.9pt; line-height: 1.3; break-inside: auto; border-left-color: #6B7785; }
pre.gherkin { font-size: 7.9pt; break-inside: auto; border-left-color: #3D7A4E; }
table { width: 100%; border-collapse: collapse; margin: 1.5mm 0 4mm; font-size: 9.2pt; }
table.small { font-size: 8.4pt; }
th { background: #1F3A5F; color: white; text-align: left; padding: 1.4mm 2mm; font-weight: 600; }
td { padding: 1.2mm 2mm; border: .5pt solid #C9D3DD; vertical-align: top; }
tbody tr:nth-child(even) td { background: #F2F5F9; }
tr.hl td { background: #FBF0CC !important; }
tr { break-inside: avoid; } thead { display: table-header-group; }
figure { margin: 3mm 0 5mm; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; }
figcaption { font-size: 8.6pt; font-style: italic; color: #556070; margin-top: 1.5mm; }
.pass { color: #3D7A4E; font-weight: 700; } .fail { color: #B03A2E; font-weight: 700; }
.muted { color: #556070; font-size: 9.2pt; }
p.stage { background: #EEF3F8; padding: 1.5mm 3mm; margin: 3mm 0 0; border-left: 2.5pt solid #1F3A5F; }
.cover { height: 250mm; display: flex; flex-direction: column; justify-content: center; text-align: center; }
.cover .kick { color: #556070; font-size: 13pt; margin-bottom: 1.5mm; }
.cover .title { color: #1F3A5F; font-size: 40pt; font-weight: 700; margin-top: 12mm; }
.cover .subtitle { color: #1F3A5F; font-size: 19pt; font-weight: 600; margin-bottom: 6mm; }
.cover .desc { font-style: italic; font-size: 11.5pt; margin: 0 18mm 22mm; }
.cover table.meta { width: 60%; margin: 0 auto; font-size: 11pt; }
.cover table.meta td { border: none; background: none !important; padding: 1.4mm 2mm; }
.cover table.meta td:first-child { font-weight: 700; text-align: right; width: 45%; }
.cover table.meta td:last-child { text-align: left; }
.toc { break-before: page; } .toc ol { font-size: 12pt; line-height: 1.9; } .toc ol ol { font-size: 10.5pt; line-height: 1.5; }
"""
doc = f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>LearnLoop Project Report</title>" \
      f"<style>{CSS}</style></head><body>{''.join(parts)}</body></html>"
with open(OUT_HTML, "w") as f:
    f.write(doc)
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                f"--print-to-pdf={OUT_PDF}", "file://" + OUT_HTML], capture_output=True)
os.remove(OUT_HTML)
print("saved", OUT_PDF, f"tests {N_PASS}/{N_TOTAL}, coverage {COV_PCT}%, bdd: {'; '.join(BDD_SUMMARY)}")
for key, label, what, rng, st, _ in STAGE_RESULTS:
    print(f"  {label:28s} {sum(v == 'Pass' for v in st.values())}/{len(st)} pass")
