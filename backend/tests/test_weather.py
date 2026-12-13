import unittest

import httpx

from app.config import Settings, get_settings
from app.weather import WeatherError, fetch_open_meteo_et0, parse_open_meteo_daily


PAYLOAD = {
    "latitude": 23.652,
    "longitude": 53.706,
    "timezone": "Asia/Dubai",
    "daily": {
        "time": ["2026-12-11", "2026-12-12"],
        "et0_fao_evapotranspiration": [4.6, 4.9],
        "precipitation_sum": [0.0, None],
    },
}


class WeatherTests(unittest.TestCase):
    def test_parser_keeps_weather_model_label(self):
        parsed = parse_open_meteo_daily(PAYLOAD)
        self.assertEqual(parsed["source_kind"], "weather_model")
        self.assertEqual(parsed["days"][0]["et0_fao_evapotranspiration_mm"], 4.6)
        self.assertIsNone(parsed["days"][1]["precipitation_sum_mm"])
        self.assertTrue(any("not effective rainfall" in note for note in parsed["notes"]))

    def test_parser_does_not_invent_missing_et0(self):
        broken = {
            "daily": {
                "time": ["2026-12-11"],
                "et0_fao_evapotranspiration": [None],
                "precipitation_sum": [0],
            }
        }
        with self.assertRaises(WeatherError):
            parse_open_meteo_daily(broken)

    def test_fetch_uses_supplied_client_and_does_not_relabel(self):
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertIn("/v1/forecast", str(request.url))
            self.assertEqual(request.url.params["timezone"], "Asia/Dubai")
            return httpx.Response(200, json=PAYLOAD)

        settings = Settings(open_meteo_base_url="https://api.open-meteo.com", database_path="data/unused-weather.db")
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            parsed = fetch_open_meteo_et0(settings, 23.652, 53.706, forecast_days=2, client=client)
        self.assertEqual(parsed["source_kind"], "weather_model")
        self.assertEqual(len(parsed["days"]), 2)

    def test_http_failure_has_no_fallback_number(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(503, json={"error": True})

        settings = Settings(database_path="data/unused-weather.db")
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            with self.assertRaises(WeatherError) as caught:
                fetch_open_meteo_et0(settings, 23.6, 53.7, client=client)
        self.assertIn("No weather value was invented", str(caught.exception))

    def tearDown(self):
        get_settings.cache_clear()


if __name__ == "__main__":
    unittest.main()
