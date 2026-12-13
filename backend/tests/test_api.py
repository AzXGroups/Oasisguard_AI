import unittest

from fastapi.testclient import TestClient

from app.config import get_settings
from app.domain.forecasting import forecast_status
from app.domain.iot import FUTURE_READING_DDL, sensor_contract


class ApiTests(unittest.TestCase):
    def setUp(self):
        import os
        import tempfile

        self._tmpdir = tempfile.TemporaryDirectory()
        os.environ["OASISGUARD_DATABASE_PATH"] = self._tmpdir.name + "/test.db"
        os.environ.pop("OASISGUARD_SUPABASE_URL", None)
        get_settings.cache_clear()
        from app.main import create_app

        self.app = create_app()
        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.state.repository.close()
        get_settings.cache_clear()
        self._tmpdir.cleanup()

    def test_health_and_meta_do_not_claim_a_model(self):
        health = self.client.get("/api/v1/health")
        self.assertEqual(health.status_code, 200)
        meta = self.client.get("/api/v1/meta")
        self.assertEqual(meta.status_code, 200)
        body = meta.json()
        self.assertFalse(body["ml_model_loaded"])
        self.assertFalse(body["iot_connected"])
        self.assertEqual(body["database"], "sqlite")
        self.assertFalse(body["supabase_configured"])

    def test_demo_farm_is_labeled_synthetic(self):
        response = self.client.get("/api/v1/farms")
        self.assertEqual(response.status_code, 200)
        farms = response.json()["farms"]
        self.assertEqual(len(farms), 1)
        self.assertEqual(farms[0]["origin"], "synthetic_demonstration")
        self.assertIn("Not a real holding", farms[0]["notes"])
        self.assertIsNone(farms[0]["preferred_kc"])

    def test_create_farm_validates_coordinates(self):
        response = self.client.post(
            "/api/v1/farms",
            json={
                "name": "North block",
                "area_m2": 2500,
                "latitude": 23.6,
                "origin": "measured",
                "ece_alert_ds_m": 4,
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_monitoring_scenario_matches_legacy_arithmetic(self):
        response = self.client.post("/api/v1/scenarios/demo-monitoring/run")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["demonstration"]["provenance"], "synthetic_demonstration")
        self.assertEqual(body["crop"]["etc_mm_per_day"], 4)
        self.assertEqual(body["crop"]["gross_volume_l_per_day"], 5000)
        comparison = body["comparisons"][0]
        self.assertEqual(comparison["reported_minus_modeled_l"], 1000)
        self.assertEqual(comparison["reported_minus_modeled_percent"], 16.67)
        self.assertTrue(body["salinity"]["caution"])
        self.assertEqual(body["salinity"]["trend_ds_m"], 0.2)
        self.assertEqual(body["crop"]["origin"], "calculated")
        self.assertTrue(any("not verified water savings" in item.lower() for item in body["limitations"]))

    def test_rain_scenario_demand_is_zero(self):
        body = self.client.post("/api/v1/scenarios/demo-rain/run").json()
        self.assertEqual(body["crop"]["gross_volume_l_per_day"], 0)
        self.assertFalse(body["salinity"]["caution"])

    def test_bulk_scenario_does_not_trip_ece_alert(self):
        body = self.client.post("/api/v1/scenarios/demo-bulk-sensor/run").json()
        self.assertIsNone(body["salinity"]["caution"])
        self.assertFalse(body["salinity"]["comparable_to_ece_threshold"])
        self.assertEqual(body["salinity"]["value_ds_m"], 6)

    def test_threshold_scenario(self):
        body = self.client.post("/api/v1/scenarios/demo-threshold/run").json()
        self.assertEqual(body["salinity"]["status"], "review_ece_threshold_met")
        self.assertEqual(body["crop"]["gross_volume_l_per_day"], 200)

    def test_invalid_efficiency(self):
        response = self.client.post(
            "/api/v1/analyze",
            json={
                "area_m2": 100,
                "et0_mm_per_day": 2,
                "et0_origin": "measured",
                "kc": 1,
                "kc_origin": "measured",
                "efficiency_percent": 0,
                "effective_rain_mm_per_day": 0,
                "rain_origin": "measured",
                "scenario_origin": "measured",
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_forecast_and_iot_are_not_fake_features(self):
        forecast = self.client.get("/api/v1/forecast/status")
        self.assertEqual(forecast.status_code, 200)
        self.assertFalse(forecast.json()["model_trained"])
        self.assertFalse(forecast.json()["predictions_served"])
        iot = self.client.get("/api/v1/iot/contract")
        self.assertFalse(iot.json()["connected"])
        self.assertFalse(iot.json()["simulated_readings"])
        self.assertNotIn("value_ds_m", iot.json())

    def test_unknown_scenario(self):
        self.assertEqual(self.client.post("/api/v1/scenarios/missing/run").status_code, 404)

    def test_supabase_url_refuses_startup(self):
        import os

        os.environ["OASISGUARD_SUPABASE_URL"] = "https://example.supabase.co"
        get_settings.cache_clear()
        from app.main import create_app

        with self.assertRaises(RuntimeError):
            create_app()
        os.environ.pop("OASISGUARD_SUPABASE_URL", None)
        get_settings.cache_clear()


class BoundaryTests(unittest.TestCase):
    def test_sklearn_may_be_installed_without_a_model(self):
        import sklearn

        self.assertTrue(sklearn.__version__)
        status = forecast_status()
        self.assertFalse(status["model_trained"])
        self.assertTrue(status["sklearn_installed"])

    def test_future_sensor_ddl_is_not_created(self):
        self.assertIn("measurement_kind", FUTURE_READING_DDL)
        self.assertIn("bulk_sensor", FUTURE_READING_DDL)
        contract = sensor_contract()
        self.assertFalse(contract["readings_stored"])


if __name__ == "__main__":
    unittest.main()
