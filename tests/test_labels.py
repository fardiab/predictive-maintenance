import unittest
from datetime import datetime, timedelta, timezone

from predictive_maintenance.labels import FailureLog

START = datetime(2026, 1, 1, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)


class FailureLogTests(unittest.TestCase):
    def test_interval_boundaries(self):
        for offset, expected in [(0, 0), (1, 1), (24, 1), (25, 0)]:
            with self.subTest(hours=offset):
                log = FailureLog([("A", START + offset * HOUR)], START + 25 * HOUR)
                self.assertEqual(log.target("A", START), expected)

    def test_machines_are_independent(self):
        log = FailureLog([("A", START + HOUR)], START + 24 * HOUR)
        self.assertEqual(log.target("B", START), 0)

    def test_short_follow_up(self):
        log = FailureLog([("A", START + HOUR)], START + 2 * HOUR)
        self.assertIsNone(log.target("B", START))
        self.assertEqual(log.target("A", START), 1)

    def test_repeated_unsorted_events(self):
        log = FailureLog([("A", START + 30 * HOUR), ("A", START + HOUR)], START + 40 * HOUR)
        self.assertEqual(log.target("A", START), 1)
        self.assertEqual(log.target("A", START + HOUR), 0)

    def test_invalid_cutoff(self):
        with self.assertRaises(ValueError):
            FailureLog([("A", START + HOUR)], START)
