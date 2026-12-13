import os
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient
import httpx

from app.config import Settings, get_settings
from app.weather import resolve_weather_et0


class ApiV06Tests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        os.environ["OASISGUARD_DATABASE_PATH"] = self._tmpdir.name + "/test_v06.db"
        os.environ.pop("OASISGUARD_SUPABASE_URL", None)
        get_settings.cache_clear()
        from app.main import create_app

        self.app = create_app()
        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.state.repository.close()
        get_settings.cache_clear()
        self._tmpdir.cleanup()

    def test_farm_persistence_crud_and_demo_protection(self):
        create_resp = self.client.post(
            "/api/v1/farms",
            json={
                "name": "Liwa Pilot Block",
                "notes": "Test persistence",
                "area_m2": 3200,
                "tree_count": 160,
                "latitude": 23.13,
                "longitude": 53.78,
                "origin": "measured",
                "ece_alert_ds_m": 4.0,
                "ecw_alert_ds_m": 2.7,
                "preferred_kc": 0.85,
                "preferred_efficiency_percent": 88.0,
                "irrigation_method": "flood_basin",
                "baseline_daily_liters": 24000.0,
            },
        )
        self.assertEqual(create_resp.status_code, 201)
        created = create_resp.json()
        self.assertEqual(created["tree_count"], 160)
        self.assertEqual(created["irrigation_method"], "flood_basin")

        patch_resp = self.client.patch(
            f"/api/v1/farms/{created['id']}",
            json={"area_m2": 3500, "baseline_daily_liters": 25000.0},
        )
        self.assertEqual(patch_resp.status_code, 200)
        self.assertEqual(patch_resp.json()["area_m2"], 3500)
        self.assertEqual(patch_resp.json()["baseline_daily_liters"], 25000.0)

        # Demo farm cannot be deleted
        del_demo = self.client.delete("/api/v1/farms/demo-al-dhafra")
        self.assertEqual(del_demo.status_code, 400)

        # User-created farm can be deleted
        del_resp = self.client.delete(f"/api/v1/farms/{created['id']}")
        self.assertEqual(del_resp.status_code, 200)
        self.assertTrue(del_resp.json()["deleted"])

    def test_analyze_respects_irrigation_method_and_returns_sensitivity(self):
        resp = self.client.post(
            "/api/v1/analyze",
            json={
                "area_m2": 1000,
                "tree_count": 50,
                "et0_mm_per_day": 6.0,
                "et0_origin": "measured",
                "kc": 0.9,
                "kc_origin": "measured",
                "efficiency_percent": 85.0,
                "effective_rain_mm_per_day": 0.0,
                "rain_origin": "measured",
                "reported_irrigation_l_per_day": 9000.0,
                "reported_irrigation_origin": "measured",
                "irrigation_method": "flood_basin",
                "scenario_origin": "measured",
                "salinity": {"kind": "ecw", "value_ds_m": 1.2, "origin": "measured", "ecw_alert_ds_m": 2.7},
            },
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["v04_optimization"]["irrigation_method"], "flood_basin")
        self.assertEqual(len(body["et0_sensitivity"]), 5)
        # Water reduction from 9000 -> 6786 raises modeled ECe (1.26 -> 3.30 dS/m),
        # so S2 is a feasible alternative requiring agronomic review (actionable rec withheld).
        self.assertEqual(body["v04_optimization"]["recommendation_status"], "feasible_requires_review")
        self.assertIsNone(body["v04_optimization"]["recommended_candidate_id"])
        self.assertEqual(body["v04_optimization"]["best_feasible_alternative"]["option_id"], "S2")

    def test_weather_resolve_live_cache_and_hargreaves_fallback(self):
        payload = {
            "latitude": 23.13,
            "longitude": 53.78,
            "timezone": "Asia/Dubai",
            "daily": {
                "time": ["2026-12-12"],
                "et0_fao_evapotranspiration": [4.1],
                "precipitation_sum": [0.0],
                "temperature_2m_max": [28.0],
                "temperature_2m_min": [16.0],
            },
        }
        cache_file = Path(self._tmpdir.name) / "weather_cache.json"
        settings = Settings(database_path=self._tmpdir.name + "/unused.db")

        def ok_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json=payload)

        with httpx.Client(transport=httpx.MockTransport(ok_handler)) as client:
            live = resolve_weather_et0(settings, 23.13, 53.78, forecast_days=1, mode="auto", cache_path=cache_file, client=client)
        self.assertEqual(live["provenance"], "open_meteo_api")
        self.assertFalse(live["fallback_used"])

        def fail_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(503, json={"error": True})

        with httpx.Client(transport=httpx.MockTransport(fail_handler)) as client:
            cached = resolve_weather_et0(settings, 23.13, 53.78, forecast_days=1, mode="auto", cache_path=cache_file, client=client)
        self.assertEqual(cached["provenance"], "open_meteo_cache")
        self.assertTrue(cached["fallback_used"])

        # Hargreaves fallback via API endpoint
        hg = self.client.get(
            "/api/v1/weather/resolve",
            params={"latitude": 23.13, "longitude": 53.78, "mode": "hargreaves", "tmax_c": 38.0, "tmin_c": 24.0, "doy": 172},
        )
        self.assertEqual(hg.status_code, 200)
        hg_body = hg.json()
        self.assertEqual(hg_body["provenance"], "modeled_rule")
        self.assertGreater(hg_body["days"][0]["et0_fao_evapotranspiration_mm"], 0)


if __name__ == "__main__":
    unittest.main()
