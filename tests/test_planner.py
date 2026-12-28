import unittest
from datetime import datetime, timezone

from predictive_maintenance.labels import FailureLog, HORIZON
from predictive_maintenance.planner import backtest, select

T = datetime(2026, 1, 1, tzinfo=timezone.utc)
SCORES = {"C": 5, "B": 2, "A": 2}


class PlannerTests(unittest.TestCase):
    def test_rotation_wrap_and_tie_break(self):
        self.assertEqual(select(SCORES, 2, 1), (("C", "A"), ("C", "A")))
        self.assertEqual(select(SCORES, 2, 2)[1], ("B", "C"))

    def test_invalid_input(self):
        for limit in (0, 4):
            with self.assertRaises(ValueError):
                select(SCORES, limit, 0)
        with self.assertRaises(ValueError):
            select({"C": float("nan")}, 1, 0)

    def test_same_budget_and_no_future_information(self):
        daily = {T: SCORES, T + HORIZON: SCORES}
        for machine in SCORES:
            log = FailureLog([(machine, T + HORIZON)], T + 2 * HORIZON)
            first, second = backtest(daily, log, 1)
            self.assertEqual(first.priority, ("C",))
            self.assertEqual(first.rotation, ("A",))
            self.assertEqual(first.failed, {machine})
            self.assertFalse(second.failed)

    def test_partial_day_filtered_even_with_known_failure(self):
        log = FailureLog([("C", T + HORIZON / 2)], T + HORIZON / 2)
        self.assertEqual(backtest({T: SCORES}, log, 1), [])

    def test_inconsistent_history(self):
        log = FailureLog([], T + 4 * HORIZON)
        for extra in [{T + HORIZON: {"A": 1}}, {T + 2 * HORIZON: SCORES}]:
            with self.assertRaises(ValueError):
                backtest({T: SCORES, **extra}, log, 1)
