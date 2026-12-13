import math
import unittest

from app.domain.irrigation import (
    IrrigationError,
    LeachingMethod,
    crop_evapotranspiration_mm,
    et0_sensitivity,
    gross_depth_mm,
    leaching_fraction,
    net_irrigation_depth_mm,
    volume_litres,
)
from app.services import run_analysis
from app.schemas import AnalysisRequest


class IrrigationTests(unittest.TestCase):
    def test_fao56_etc(self):
        self.assertEqual(crop_evapotranspiration_mm(5, 0.8), 4)

    def test_v01_crop_demand_volume(self):
        # Legacy engine: max(0, ET0 × Kc − rain) × area / efficiency.
        etc = crop_evapotranspiration_mm(5, 0.8)
        net = net_irrigation_depth_mm(etc, 0)
        gross = gross_depth_mm(net, 80)
        self.assertEqual(volume_litres(gross, 1000), 5000)

    def test_rain_can_meet_crop_et(self):
        net = net_irrigation_depth_mm(crop_evapotranspiration_mm(2, 1), 3)
        self.assertEqual(volume_litres(gross_depth_mm(net, 100), 100), 0)

    def test_one_millimetre_over_one_square_metre_is_one_litre(self):
        self.assertEqual(volume_litres(1, 1), 1)

    def test_efficiency_bounds(self):
        for value in (0, 101, float("nan"), float("inf")):
            with self.assertRaises(IrrigationError):
                gross_depth_mm(2, value)

    def test_conventional_leaching_fraction(self):
        # LR = 1.5 / (5 × 4 − 1.5) = 1.5 / 18.5
        fraction = leaching_fraction(1.5, 4, LeachingMethod.conventional_40_30_20_10)
        self.assertAlmostEqual(fraction, 1.5 / 18.5)

    def test_high_frequency_leaching_fraction(self):
        fraction = leaching_fraction(1.5, 4, LeachingMethod.high_frequency)
        self.assertAlmostEqual(fraction, 1.5 / 8)

    def test_leaching_rejected_when_fraction_would_reach_one(self):
        with self.assertRaises(IrrigationError):
            leaching_fraction(10, 4, LeachingMethod.conventional_40_30_20_10)

    def test_leaching_volume_adds_water_above_crop_demand(self):
        request = AnalysisRequest(
            area_m2=1000,
            et0_mm_per_day=5,
            et0_origin="synthetic_demonstration",
            kc=0.8,
            kc_origin="synthetic_demonstration",
            efficiency_percent=80,
            effective_rain_mm_per_day=0,
            rain_origin="synthetic_demonstration",
            reported_irrigation_l_per_day=5000,
            reported_irrigation_origin="synthetic_demonstration",
            leaching={
                "method": "conventional_40_30_20_10",
                "ecw_ds_m": 1.5,
                "target_ece_ds_m": 4,
                "ecw_origin": "synthetic_demonstration",
            },
            scenario_origin="synthetic_demonstration",
        )
        result = run_analysis(request)
        crop = result["crop"]["gross_volume_l_per_day"]
        with_leaching = result["leaching"]["gross_volume_l"]
        self.assertEqual(crop, 5000)
        self.assertGreater(with_leaching, crop)
        self.assertIn("not verified water savings", result["comparisons"][0]["interpretation"].lower())
        self.assertIsNotNone(result["soil_health_review"])

    def test_no_invented_leaching_when_rain_meets_etc(self):
        request = AnalysisRequest(
            area_m2=100,
            et0_mm_per_day=2,
            et0_origin="measured",
            kc=1,
            kc_origin="measured",
            efficiency_percent=90,
            effective_rain_mm_per_day=3,
            rain_origin="measured",
            leaching={
                "method": "high_frequency",
                "ecw_ds_m": 1,
                "target_ece_ds_m": 4,
                "ecw_origin": "measured",
            },
            scenario_origin="measured",
        )
        result = run_analysis(request)
        self.assertFalse(result["leaching"]["applied"])
        self.assertIsNone(result["leaching"]["gross_volume_l"])

    def test_sensitivity_is_calculated_not_a_forecast(self):
        rows = et0_sensitivity(5, 0.8, 0, 80, 1000)
        self.assertEqual(len(rows), 5)
        center = rows[2]
        self.assertEqual(center["factor"], 1)
        self.assertEqual(center["gross_volume_l"], 5000)

    def test_nonfinite_rejected(self):
        with self.assertRaises(IrrigationError):
            crop_evapotranspiration_mm(math.nan, 0.8)


if __name__ == "__main__":
    unittest.main()
