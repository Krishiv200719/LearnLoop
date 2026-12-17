"""Step definitions: link each plain-English line of the feature file to learnloop_core."""
import os
import random
import sys

from behave import given, when, then

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from learnloop_core import (Outcome, StudentSession, explain_parent, explain_teacher,  # noqa: E402
                            replay)


@given("Asha is a student in Ms. Rao's class")
def step_student(ctx):
    ctx.name = "Asha"


@given("Asha is working at level {level:d}")
def step_level(ctx, level):
    ctx.session = StudentSession(ctx.name, level)
    ctx.last = None


def _answer(ctx, outcome, n):
    for _ in range(n):
        ctx.last = ctx.session.answer(f"q{len(ctx.session.attempts) + 1}", outcome)


@when("Asha answers {n:d} questions correctly in a row")
@when("Asha answers {n:d} question correctly")
def step_correct(ctx, n):
    _answer(ctx, Outcome.CORRECT, n)


@when("Asha answers {n:d} questions incorrectly in a row")
def step_incorrect(ctx, n):
    _answer(ctx, Outcome.INCORRECT, n)


@when("Asha skips a question")
def step_skip(ctx):
    _answer(ctx, Outcome.SKIPPED, 1)


@when("Asha completes a test of {n:d} mixed answers")
def step_mixed(ctx, n):
    rnd = random.Random(40)
    for _ in range(n):
        _answer(ctx, rnd.choice([Outcome.CORRECT, Outcome.CORRECT, Outcome.INCORRECT, Outcome.SKIPPED]), 1)


@then("Asha's level should be {level:d}")
def step_check_level(ctx, level):
    assert ctx.session.level == level, f"expected {level}, got {ctx.session.level}"


def _teacher_text(ctx):
    d = ctx.session.decisions[-1]
    return explain_teacher(ctx.last, d.trigger_attempts)


@then('Ms. Rao should see "{text}"')
def step_teacher_sees(ctx, text):
    msg = _teacher_text(ctx)
    assert text in msg, msg


@then('Ms. Rao should see attempts "{ids}" as the reason')
def step_teacher_attempts(ctx, ids):
    msg = _teacher_text(ctx)
    assert ids in msg, msg


@then('Asha\'s parent should read "{text}"')
def step_parent_reads(ctx, text):
    msg = explain_parent(ctx.name, ctx.last)
    assert text in msg, msg


@then('Asha\'s parent explanation should not contain the word "{word}"')
def step_no_jargon(ctx, word):
    msg = explain_parent(ctx.name, ctx.last)
    assert word not in msg.lower(), msg


@then("every level change has a decision record")
def step_records(ctx):
    changes = sum(1 for a, b in zip([ctx.session.start_level] + replay(ctx.session.start_level,
                  [x.outcome for x in ctx.session.attempts]),
                  replay(ctx.session.start_level, [x.outcome for x in ctx.session.attempts])) if a != b)
    recorded = sum(1 for d in ctx.session.decisions if d.level_before != d.level_after)
    assert changes == recorded, (changes, recorded)


@then("working through the answer list by hand gives the same levels LearnLoop showed")
def step_replay(ctx):
    shown = [a.level for a in ctx.session.attempts][1:] + [ctx.session.level]
    assert replay(ctx.session.start_level, [a.outcome for a in ctx.session.attempts]) == shown
