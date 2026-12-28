import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("pandas"), "Optional ML packages")
class HistoryTests(unittest.TestCase):
    def test_time_boundaries_and_machine_isolation(self):
        import pandas as pd
        from predictive_maintenance.history import add_history

        now = pd.Timestamp("2015-03-01 08:00")
        index = pd.MultiIndex.from_product([[now], ["A", "B"]], names=["datetime", "machineID"])
        daily = pd.DataFrame({"signal": [3, 2]}, index=index)
        events = pd.DataFrame({"machineID": ["A"] * 4, "errorID": "error1", "comp": "comp1",
                               "datetime": [now + pd.Timedelta(hours=h) for h in (-24, -1, 0, 1)]})
        service = events.drop(index=2)
        actual = add_history(daily, events, service)
        self.assertEqual(actual.error1_24h.tolist(), [2, 0])
        self.assertEqual(actual.comp1_hours_since_service.tolist(), [1, -1])
        past = add_history(daily, events.iloc[:-1], service.iloc[:-1])
        pd.testing.assert_frame_equal(actual, past)
