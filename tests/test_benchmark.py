import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("pandas") and find_spec("sklearn"), "Optional ML packages")
class FeatureTests(unittest.TestCase):
    def test_future_readings_do_not_change_past(self):
        import pandas as pd
        from predictive_maintenance.benchmark import features, SENSORS

        data = pd.DataFrame({"datetime": pd.date_range("2015-01-01 09:00", periods=48, freq="h"),
                             "machineID": "M001"})
        for sensor in SENSORS:
            data[sensor] = range(48)
        before = features(data)
        self.assertEqual(before.iloc[0].vibration_mean_24h, 11.5)
        data.loc[24:, "vibration"] = 5000
        pd.testing.assert_series_equal(features(data).iloc[0], before.iloc[0])
        with self.assertRaises(ValueError):
            features(data.drop(index=5))
