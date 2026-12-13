import unittest
from oasisguard.decision.scenarios import build_candidates, compare_scenarios
from oasisguard.decision.frontier import calculate_tradeoff_frontier
from oasisguard.models import ProvenanceTag, IrrigationMethod
from oasisguard.config import load_thresholds

class OptimizationTests(unittest.TestCase):
    def setUp(self):
        self.thresholds = load_thresholds()
        self.farm = {
            "area_m2": 1000,
            "tree_count": 50,
            "irrigation_efficiency": 85.0,
            "baseline_daily_liters": 8000.0,
            "irrigation_method": IrrigationMethod.drip
        }

    def test_build_candidates(self):
        # et0=6, kc=0.9, rain=0 -> etc_mm = 5.4
        # S1 (ET-matched): 5.4 / 0.85 * 1000 = 6352.9 L
        candidates = build_candidates(self.farm, 6.0, 0.9, 0.0, 85.0, 2.5, self.thresholds)
        ids = [c.schedule_id for c in candidates]
        self.assertIn("S0", ids)
        self.assertIn("S1", ids)
        self.assertIn("S2", ids)
        
        s1 = next(c for c in candidates if c.schedule_id == "S1")
        self.assertAlmostEqual(s1.daily_liters, 6352.94, places=1)

    def test_frontier_correctness(self):
        etc_l = 5400.0
        df = calculate_tradeoff_frontier(2.5, etc_l, 85.0, 1000.0)
        self.assertEqual(len(df), 20)
        # Higher volume should mean lower salinity
        self.assertTrue(df.iloc[0]['daily_liters'] < df.iloc[-1]['daily_liters'])
        self.assertTrue(df.iloc[0]['modeled_ece_ss'] > df.iloc[-1]['modeled_ece_ss'])

    def test_high_salinity_water(self):
        # Water ECw = 10 (Very High)
        candidates = build_candidates(self.farm, 6.0, 0.9, 0.0, 85.0, 10.0, self.thresholds)
        s2 = next(c for c in candidates if c.schedule_id == "S2")
        s0 = next(c for c in candidates if c.schedule_id == "S0")
        comp = compare_scenarios(s0, s2, self.farm, [], 10.0, self.thresholds)
        self.assertEqual(comp.risk.level, "high")

if __name__ == "__main__":
    unittest.main()
