"""Automated tests for LearnLoop (TC-01 to TC-50).

Run:  python -m unittest test_learnloop -v

TC-01..TC-03 are the three tests written first, before any implementation (red phase).
State notation in comments: (level, correct streak, incorrect streak).
"""
import random
import unittest

from learnloop_core import (
    Outcome, StreakCounter, DifficultyProgression, StudentSession, Item, ItemSelector,
    score, replay, explain_parent, explain_teacher, has_jargon,
    defect_density, dre, quality_metrics, pyramid_counts, backlog_total, sprint_points,
    ideal_burndown, velocity_forecast, MIN_LEVEL, MAX_LEVEL,
    RULE_RISE, RULE_FALL, RULE_TOP, RULE_BOTTOM,
)

C, I, S = Outcome.CORRECT, Outcome.INCORRECT, Outcome.SKIPPED


def run(start, seq):
    p = DifficultyProgression(start)
    for o in seq:
        p.record(o)
    return p


def state(p):
    return (p.level, p.streak.correct, p.streak.incorrect)


class TestStreakCounter(unittest.TestCase):
    """TDD cycle 1. TC-01..03 were written first and failed against an empty class."""

    def test_TC01_new_counter_starts_at_zero(self):
        s = StreakCounter()
        self.assertEqual((s.correct, s.incorrect), (0, 0))

    def test_TC02_correct_answers_accumulate(self):
        s = StreakCounter()
        s.record(C); s.record(C)
        self.assertEqual(s.correct, 2)

    def test_TC03_incorrect_answer_breaks_correct_streak(self):
        s = StreakCounter()
        s.record(C); s.record(C); s.record(I)
        self.assertEqual((s.correct, s.incorrect), (0, 1))

    def test_TC04_skip_changes_neither_streak(self):
        s = StreakCounter()
        s.record(C); s.record(S)
        self.assertEqual((s.correct, s.incorrect), (1, 0))

    def test_TC05_reset_clears_both(self):
        s = StreakCounter()
        s.record(I); s.reset()
        self.assertEqual((s.correct, s.incorrect), (0, 0))


class TestStateTransitions(unittest.TestCase):
    """TDD cycle 2. Normal transitions at a middle level (4)."""

    def test_TC06_one_correct(self):
        self.assertEqual(state(run(4, [C])), (4, 1, 0))

    def test_TC07_two_correct_no_change(self):
        self.assertEqual(state(run(4, [C, C])), (4, 2, 0))

    def test_TC08_three_correct_rises(self):
        self.assertEqual(state(run(4, [C, C, C])), (5, 0, 0))

    def test_TC09_one_incorrect(self):
        self.assertEqual(state(run(4, [I])), (4, 0, 1))

    def test_TC10_two_incorrect_falls(self):
        self.assertEqual(state(run(4, [I, I])), (3, 0, 0))

    def test_TC11_incorrect_breaks_correct_streak(self):
        self.assertEqual(state(run(4, [C, C, I])), (4, 0, 1))

    def test_TC12_correct_breaks_incorrect_streak(self):
        self.assertEqual(state(run(4, [I, C])), (4, 1, 0))

    def test_TC13_rise_resets_streak(self):
        self.assertEqual(state(run(4, [C] * 5)), (5, 2, 0))

    def test_TC14_fall_resets_streak(self):
        self.assertEqual(state(run(4, [I, I, I])), (3, 0, 1))

    def test_TC15_six_correct_rises_twice(self):
        self.assertEqual(run(4, [C] * 6).level, 6)

    def test_TC16_four_incorrect_falls_twice(self):
        self.assertEqual(run(4, [I] * 4).level, 2)

    def test_TC17_skip_does_not_break_correct_streak(self):
        self.assertEqual(state(run(4, [C, C, S, C])), (5, 0, 0))

    def test_TC18_skip_does_not_break_incorrect_streak(self):
        self.assertEqual(state(run(4, [I, S, I])), (3, 0, 0))

    def test_TC19_only_skips_change_nothing(self):
        self.assertEqual(state(run(4, [S] * 10)), (4, 0, 0))


class TestBoundaries(unittest.TestCase):
    """TDD cycle 3. Boundary cases at level 8 and level 1."""

    def test_TC20_rise_from_7_to_8(self):
        self.assertEqual(run(7, [C, C, C]).level, 8)

    def test_TC21_three_correct_at_8_stays_8_and_resets(self):
        self.assertEqual(state(run(8, [C, C, C])), (8, 0, 0))

    def test_TC22_thirty_correct_at_8_never_exceeds(self):
        self.assertEqual(run(8, [C] * 30).level, MAX_LEVEL)

    def test_TC23_fall_from_8_to_7(self):
        self.assertEqual(run(8, [I, I]).level, 7)

    def test_TC24_fall_from_2_to_1(self):
        self.assertEqual(run(2, [I, I]).level, 1)

    def test_TC25_two_incorrect_at_1_stays_1_and_resets(self):
        self.assertEqual(state(run(1, [I, I])), (1, 0, 0))

    def test_TC26_thirty_incorrect_at_1_never_below(self):
        self.assertEqual(run(1, [I] * 30).level, MIN_LEVEL)

    def test_TC27_rise_from_1_to_2(self):
        self.assertEqual(run(1, [C, C, C]).level, 2)

    def test_TC28_start_level_0_rejected(self):
        with self.assertRaises(ValueError):
            DifficultyProgression(0)

    def test_TC29_start_level_9_rejected(self):
        with self.assertRaises(ValueError):
            DifficultyProgression(9)

    def test_TC30_full_climb_1_to_8_takes_21_correct(self):
        p = run(1, [C] * 20)
        self.assertEqual(p.level, 7)
        p.record(C)
        self.assertEqual(p.level, 8)

    def test_TC31_full_descent_8_to_1_takes_14_incorrect(self):
        p = run(8, [I] * 13)
        self.assertEqual(p.level, 2)
        p.record(I)
        self.assertEqual(p.level, 1)

    def test_TC32_bound_rules_are_reported(self):
        self.assertEqual(run(8, [C, C]).record(C).rule, RULE_TOP)
        self.assertEqual(run(1, [I]).record(I).rule, RULE_BOTTOM)


class TestScoringAndSelection(unittest.TestCase):
    """Scoring and item selection are separate modules and are tested separately."""

    def setUp(self):
        self.items = [Item(f"L{l}-{n}", l) for l in range(1, 9) for n in range(3)]
        self.sel = ItemSelector(self.items, random.Random(40))

    def test_TC33_scoring_correct_ignores_case_and_spaces(self):
        self.assertIs(score(" B ", "b"), C)

    def test_TC34_scoring_incorrect(self):
        self.assertIs(score("a", "b"), I)

    def test_TC35_scoring_blank_is_skip(self):
        self.assertIs(score(None, "b"), S)
        self.assertIs(score("  ", "b"), S)

    def test_TC36_selected_item_matches_level(self):
        self.assertEqual(self.sel.next_item(5).level, 5)

    def test_TC37_seen_items_not_repeated(self):
        self.assertEqual(self.sel.next_item(2, seen_ids={"L2-0", "L2-1"}).id, "L2-2")

    def test_TC38_empty_pool_raises(self):
        with self.assertRaises(LookupError):
            self.sel.next_item(3, seen_ids={"L3-0", "L3-1", "L3-2"})


class TestTransparency(unittest.TestCase):
    """SRS TR-1 .. TR-7: decision records, replay and plain-language explanations."""

    def test_TC39_every_level_change_has_a_decision_record(self):
        rnd = random.Random(7)
        s = StudentSession("Asha", 4)
        changes = 0
        for n in range(200):
            t = s.answer(f"q{n}", rnd.choice([C, C, I, S]))
            changes += t.changed
        self.assertEqual(changes, sum(1 for d in s.decisions if d.level_before != d.level_after))

    def test_TC40_decision_record_names_trigger_attempts(self):
        s = StudentSession("Asha", 4)
        for o in (C, C, S, C):
            s.answer("q", o)
        self.assertEqual(s.decisions[-1].trigger_attempts, (1, 2, 4))

    def test_TC41_replay_matches_live_levels(self):
        rnd = random.Random(11)
        s = StudentSession("Asha", 3)
        live = [s.answer(f"q{n}", rnd.choice([C, I, S])).level_after for n in range(150)]
        self.assertEqual(replay(3, [a.outcome for a in s.attempts]), live)

    def test_TC42_parent_rise_explanation(self):
        t = run(4, [C, C]).record(C)
        msg = explain_parent("Asha", t)
        self.assertIn("3 questions correctly in a row", msg)
        self.assertIn("from level 4 to level 5", msg)

    def test_TC43_parent_fall_explanation(self):
        t = run(4, [I]).record(I)
        msg = explain_parent("Asha", t)
        self.assertIn("2 questions incorrectly in a row", msg)
        self.assertIn("from level 4 to level 3", msg)

    def test_TC44_parent_bound_explanations(self):
        self.assertIn("highest level (8)", explain_parent("Asha", run(8, [C, C]).record(C)))
        self.assertIn("lowest level (1)", explain_parent("Asha", run(1, [I]).record(I)))

    def test_TC45_parent_explanations_contain_no_jargon(self):
        cases = [run(4, [C, C]).record(C), run(4, [I]).record(I), run(8, [C, C]).record(C),
                 run(1, [I]).record(I), run(4, []).record(S), run(4, []).record(C)]
        for t in cases:
            self.assertFalse(has_jargon(explain_parent("Asha", t)), t)

    def test_TC46_teacher_explanation_cites_rule_and_attempts(self):
        msg = explain_teacher(run(4, [C, C]).record(C), (31, 32, 33))
        self.assertIn(RULE_RISE, msg)
        self.assertIn("#31, #32, #33", msg)
        self.assertIn(RULE_FALL, explain_teacher(run(4, [I]).record(I), (1, 2)))
        self.assertIn("Level stays at 1", explain_teacher(run(1, [I]).record(I), (1, 2)))
        self.assertIn("not counted", explain_teacher(run(4, []).record(S)))
        self.assertIn("no change", explain_teacher(run(4, []).record(C)))
        s = StudentSession("Asha", 6)
        self.assertEqual(s.level, 6)


class TestProjectMetrics(unittest.TestCase):
    """Quality metrics from the given data, test pyramid and velocity forecast."""

    def test_TC47_defect_density_and_dre(self):
        self.assertAlmostEqual(defect_density(47, 24), 1.958, places=3)
        self.assertAlmostEqual(dre(47, 3), 0.94)
        self.assertEqual(quality_metrics(), {"pre_density": 1.96, "post_density": 0.125,
                                             "total_density": 2.08, "dre": 94.0})
        with self.assertRaises(ValueError):
            defect_density(5, 0)
        with self.assertRaises(ValueError):
            dre(0, 0)

    def test_TC48_pyramid_adds_up(self):
        rows = pyramid_counts(400)
        self.assertEqual(sum(r[1] for r in rows), 100)
        self.assertEqual(sum(r[2] for r in rows), 400)
        import learnloop_core as core
        saved = core.PYRAMID
        core.PYRAMID = [("Unit", 60)]
        try:
            with self.assertRaises(ValueError):
                pyramid_counts()
        finally:
            core.PYRAMID = saved

    def test_TC49_backlog_and_sprint_plan(self):
        self.assertEqual(backlog_total(), 99)
        self.assertTrue(all(sp <= 20 for sp in sprint_points().values()))
        self.assertEqual(ideal_burndown(18, 10)[0], 18)
        self.assertEqual(ideal_burndown(18, 10)[-1], 0)

    def test_TC50_velocity_forecast(self):
        f = velocity_forecast()
        self.assertEqual((f["average"], f["remaining"], f["sprints_left"], f["total_sprints"]), (18.0, 45, 3, 6))
        self.assertEqual((f["sprints_left_worst"], f["sprints_left_best"]), (3, 3))
        with self.assertRaises(ValueError):
            velocity_forecast(velocities=[])


if __name__ == "__main__":
    unittest.main()
