import unittest

from app.domain.salinity import MeasurementKind, SalinityError, SalinityStatus, assess_salinity


class SalinityTests(unittest.TestCase):
    def test_ece_at_threshold_is_review(self):
        result = assess_salinity(MeasurementKind.ece, 5, ece_alert_ds_m=5, previous_ece_ds_m=5)
        self.assertTrue(result["caution"])
        self.assertEqual(result["status"], SalinityStatus.review_ece_threshold_met.value)
        self.assertTrue(result["comparable_to_ece_threshold"])
        self.assertFalse(result["comparable_to_ecw_threshold"])

    def test_rising_ece_below_threshold_is_a_monitoring_policy(self):
        result = assess_salinity(MeasurementKind.ece, 4, ece_alert_ds_m=5, previous_ece_ds_m=3.8)
        self.assertTrue(result["caution"])
        self.assertEqual(result["status"], SalinityStatus.review_ece_increase.value)
        self.assertAlmostEqual(result["trend_ds_m"], 0.2)

    def test_increase_rule_can_be_turned_off(self):
        result = assess_salinity(
            MeasurementKind.ece,
            4,
            ece_alert_ds_m=5,
            previous_ece_ds_m=3.8,
            caution_on_ece_increase=False,
        )
        self.assertFalse(result["caution"])
        self.assertEqual(result["status"], SalinityStatus.below_configured_ece_threshold.value)

    def test_stable_ece_below_threshold(self):
        result = assess_salinity(MeasurementKind.ece, 2, ece_alert_ds_m=5, previous_ece_ds_m=2)
        self.assertFalse(result["caution"])

    def test_bulk_sensor_is_not_compared_with_ece_threshold(self):
        result = assess_salinity(MeasurementKind.bulk_sensor, 6, ece_alert_ds_m=5, ecw_alert_ds_m=2)
        self.assertIsNone(result["caution"])
        self.assertEqual(result["status"], SalinityStatus.uncalibrated_bulk.value)
        self.assertFalse(result["comparable_to_ece_threshold"])
        self.assertFalse(result["comparable_to_ecw_threshold"])
        self.assertIn("not compared", result["message"])

    def test_ecw_is_not_compared_with_ece_threshold(self):
        result = assess_salinity(MeasurementKind.ecw, 6, ece_alert_ds_m=1, ecw_alert_ds_m=8)
        self.assertFalse(result["caution"])
        self.assertFalse(result["comparable_to_ece_threshold"])
        self.assertTrue(result["comparable_to_ecw_threshold"])
        self.assertEqual(result["status"], SalinityStatus.below_configured_ecw_threshold.value)
        self.assertIn("not treated as soil ECe", result["message"])

    def test_ecw_without_its_own_threshold_is_not_a_pass(self):
        result = assess_salinity(MeasurementKind.ecw, 1.2, ece_alert_ds_m=4)
        self.assertIsNone(result["caution"])
        self.assertEqual(result["status"], SalinityStatus.ecw_threshold_not_configured.value)

    def test_previous_ece_rejected_for_non_ece(self):
        with self.assertRaises(SalinityError):
            assess_salinity(MeasurementKind.bulk_sensor, 1, previous_ece_ds_m=1)
        with self.assertRaises(SalinityError):
            assess_salinity(MeasurementKind.ecw, 1, previous_ece_ds_m=1)

    def test_ece_requires_a_threshold(self):
        with self.assertRaises(SalinityError):
            assess_salinity(MeasurementKind.ece, 2)


if __name__ == "__main__":
    unittest.main()
