import unittest
from oasisguard.agronomy.et0_fallback import hargreaves_et0
from oasisguard.agronomy.leaching import leaching_requirement, steady_state_ece
from oasisguard.agronomy.salinity_rules import assess_salt_risk
from oasisguard.models import SalinityReading, ECType, ProvenanceTag, IrrigationMethod
from oasisguard.config import load_thresholds
from datetime import datetime

class ScienceTests(unittest.TestCase):
    def setUp(self):
        self.thresholds = load_thresholds()

    def test_hargreaves_value(self):
        # Sample for Al Dhafra-like coordinates
        et0 = hargreaves_et0(tmax_c=35, tmin_c=25, lat_deg=23.13, doy=172)
        self.assertGreater(et0, 0)
        self.assertLess(et0, 15) # Physical sanity

    def test_leaching_logic(self):
        # High frequency (drip)
        lr = leaching_requirement(ecw=2.0, method=IrrigationMethod.drip, thresholds=self.thresholds)
        self.assertEqual(lr, 2.0 / (2 * 32.0))
        
        # Surface
        lr_s = leaching_requirement(ecw=2.0, method=IrrigationMethod.flood_basin, thresholds=self.thresholds)
        self.assertEqual(lr_s, 2.0 / (5 * 4.0 - 2.0))

    def test_risk_rubric_insufficient(self):
        assessment = assess_salt_risk({}, [], None, None, None, self.thresholds)
        self.assertEqual(assessment.level, "insufficient_evidence")
        self.assertTrue(assessment.expert_review_required)

    def test_risk_rubric_high(self):
        # Case where ECe_ss is high
        # ecw=6, lf=0.1 -> ece_ss = 6 * (1 + 10) / 4 = 16.5 (High)
        assessment = assess_salt_risk(
            farm_profile={},
            readings=[],
            ecw=6.0,
            applied_l=100.0,
            etc_l=90.0,
            thresholds=self.thresholds
        )
        self.assertEqual(assessment.level, "high")
        self.assertTrue(assessment.expert_review_required)

if __name__ == "__main__":
    unittest.main()
