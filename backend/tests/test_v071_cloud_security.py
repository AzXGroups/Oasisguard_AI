"""Regression tests for OasisGuard AI v0.7.1 cloud deployment security and tester isolation."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from app.config import get_settings
from app.db import DEMO_FARM_ID
from app.main import create_app
from oasisguard.api_client import create_api_session


SAMPLE_FARM_PAYLOAD = {
    "name": "Tester Synthetic Block",
    "notes": "Synthetic usability test block",
    "area_m2": 900.0,
    "tree_count": 45,
    "latitude": 23.65,
    "longitude": 53.70,
    "origin": "synthetic_demonstration",
    "ece_alert_ds_m": 5.0,
    "ecw_alert_ds_m": 2.7,
    "caution_on_ece_increase": True,
    "preferred_kc": 0.9,
    "preferred_efficiency_percent": 85.0,
    "irrigation_method": "drip",
    "baseline_daily_liters": 7500.0,
}

SAMPLE_COPILOT_PAYLOAD = {
    "question": "How much water do my palms need?",
    "lang": "en",
    "audience": "farmer",
    "offline_only": True,
    "analysis": {
        "area_m2": 1000.0,
        "et0_mm_per_day": 6.0,
        "et0_origin": "synthetic_demonstration",
        "kc": 0.9,
        "kc_origin": "synthetic_demonstration",
        "efficiency_percent": 85.0,
        "effective_rain_mm_per_day": 0.0,
        "rain_origin": "synthetic_demonstration",
        "irrigation_method": "drip",
        "ecw_ds_m": 2.5,
        "ecw_origin": "synthetic_demonstration",
        "baseline_daily_liters": 8000.0,
        "tree_count": 50,
    },
}


class CloudSecurityTests(unittest.TestCase):
    def _build_client(self, env_overrides: dict[str, str]) -> tuple[TestClient, tempfile.TemporaryDirectory]:
        tmp = tempfile.TemporaryDirectory()
        db_path = Path(tmp.name) / "cloud_test.db"
        env = {
            "OASISGUARD_DATABASE_PATH": str(db_path),
            "OASISGUARD_GEMINI_API_KEY": "",
            **env_overrides,
        }
        get_settings.cache_clear()
        with mock.patch.dict(os.environ, env, clear=False):
            app = create_app()
        return TestClient(app), tmp

    def test_internal_token_protects_mutations_and_copilot_without_leaking_secrets(self) -> None:
        secret = "test-internal-s2s-token-998877"
        client, tmp = self._build_client(
            {
                "OASISGUARD_INTERNAL_API_TOKEN": secret,
                "OASISGUARD_PUBLIC_DEMO_MODE": "false",
            }
        )
        try:
            # Health and meta remain reachable and never leak the token
            health = client.get("/api/v1/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json()["version"], "0.8.1")

            meta = client.get("/api/v1/meta")
            self.assertEqual(meta.status_code, 200)
            meta_json = meta.json()
            self.assertTrue(meta_json["internal_auth_enabled"])
            self.assertNotIn(secret, meta.text)

            # Missing or wrong token rejected with 401 on mutations & Copilot
            self.assertEqual(client.post("/api/v1/farms", json=SAMPLE_FARM_PAYLOAD).status_code, 401)
            self.assertEqual(
                client.post(
                    "/api/v1/farms",
                    json=SAMPLE_FARM_PAYLOAD,
                    headers={"X-OasisGuard-Internal-Token": "wrong-token"},
                ).status_code,
                401,
            )
            self.assertEqual(
                client.post("/api/v1/copilot/chat", json=SAMPLE_COPILOT_PAYLOAD).status_code,
                401,
            )

            # Valid X-OasisGuard-Internal-Token succeeds
            auth_headers = {"X-OasisGuard-Internal-Token": secret}
            created = client.post("/api/v1/farms", json=SAMPLE_FARM_PAYLOAD, headers=auth_headers)
            self.assertEqual(created.status_code, 201)
            farm_id = created.json()["id"]

            # Unauthorized PATCH/DELETE rejected
            self.assertEqual(
                client.patch(f"/api/v1/farms/{farm_id}", json={"name": "Hijack"}).status_code,
                401,
            )
            self.assertEqual(client.delete(f"/api/v1/farms/{farm_id}").status_code, 401)

            # Valid Bearer token also works for Copilot offline fallback
            cop = client.post(
                "/api/v1/copilot/chat",
                json=SAMPLE_COPILOT_PAYLOAD,
                headers={"Authorization": f"Bearer {secret}"},
            )
            self.assertEqual(cop.status_code, 200)
            self.assertEqual(cop.json()["audience"], "farmer")
            self.assertEqual(cop.json()["mode_used"], "offline_deterministic_fallback")
            self.assertTrue(cop.json()["reply"])
        finally:
            client.app.state.repository.close()
            get_settings.cache_clear()
            tmp.cleanup()

    def test_public_demo_mode_isolates_testers_and_protects_demo_farm(self) -> None:
        secret = "demo-token-abc123"
        client, tmp = self._build_client(
            {
                "OASISGUARD_INTERNAL_API_TOKEN": secret,
                "OASISGUARD_PUBLIC_DEMO_MODE": "true",
                "OASISGUARD_DEMO_READ_ONLY_FARMS": "false",
            }
        )
        try:
            headers_a = {
                "X-OasisGuard-Internal-Token": secret,
                "X-OasisGuard-Session-Id": "tester_session_alpha",
            }
            headers_b = {
                "X-OasisGuard-Internal-Token": secret,
                "X-OasisGuard-Session-Id": "tester_session_beta",
            }

            # Creating a farm without session header is forbidden in public demo mode
            no_sess = client.post(
                "/api/v1/farms",
                json=SAMPLE_FARM_PAYLOAD,
                headers={"X-OasisGuard-Internal-Token": secret},
            )
            self.assertEqual(no_sess.status_code, 403)

            # Tester A creates a farm
            created_a = client.post("/api/v1/farms", json=SAMPLE_FARM_PAYLOAD, headers=headers_a)
            self.assertEqual(created_a.status_code, 201)
            farm_a_id = created_a.json()["id"]
            self.assertNotIn("owner_session_id", created_a.json())

            # Tester A sees Demo Farm + their own farm
            farms_a = [f["id"] for f in client.get("/api/v1/farms", headers=headers_a).json()["farms"]]
            self.assertIn(DEMO_FARM_ID, farms_a)
            self.assertIn(farm_a_id, farms_a)

            # Tester B sees ONLY Demo Farm — never Tester A's farm
            farms_b = [f["id"] for f in client.get("/api/v1/farms", headers=headers_b).json()["farms"]]
            self.assertEqual(farms_b, [DEMO_FARM_ID])

            # Tester B cannot modify or delete Tester A's farm (403 Forbidden)
            self.assertEqual(
                client.patch(f"/api/v1/farms/{farm_a_id}", json={"name": "Tampered"}, headers=headers_b).status_code,
                403,
            )
            self.assertEqual(
                client.delete(f"/api/v1/farms/{farm_a_id}", headers=headers_b).status_code,
                403,
            )

            # Shared Demo Farm cannot be modified or deleted in public demo mode
            self.assertEqual(
                client.patch(f"/api/v1/farms/{DEMO_FARM_ID}", json={"name": "Renamed Demo"}, headers=headers_a).status_code,
                403,
            )
            self.assertEqual(
                client.delete(f"/api/v1/farms/{DEMO_FARM_ID}", headers=headers_a).status_code,
                403,
            )

            # Tester A can modify and delete their own farm
            self.assertEqual(
                client.patch(f"/api/v1/farms/{farm_a_id}", json={"name": "Updated Block A"}, headers=headers_a).status_code,
                200,
            )
            self.assertEqual(
                client.delete(f"/api/v1/farms/{farm_a_id}", headers=headers_a).status_code,
                200,
            )
        finally:
            client.app.state.repository.close()
            get_settings.cache_clear()
            tmp.cleanup()

    def test_public_demo_read_only_mode_and_offline_fallbacks(self) -> None:
        secret = "demo-readonly-token"
        client, tmp = self._build_client(
            {
                "OASISGUARD_INTERNAL_API_TOKEN": secret,
                "OASISGUARD_PUBLIC_DEMO_MODE": "true",
                "OASISGUARD_DEMO_READ_ONLY_FARMS": "true",
            }
        )
        try:
            headers = {
                "X-OasisGuard-Internal-Token": secret,
                "X-OasisGuard-Session-Id": "tester_ro_1",
            }
            self.assertEqual(
                client.post("/api/v1/farms", json=SAMPLE_FARM_PAYLOAD, headers=headers).status_code,
                403,
            )

            # Offline Hargreaves weather fallback still works in public demo mode
            w = client.get(
                "/api/v1/weather/resolve",
                params={"latitude": 23.65, "longitude": 53.70, "mode": "hargreaves", "tmax_c": 38, "tmin_c": 24, "doy": 170},
            )
            self.assertEqual(w.status_code, 200)
            self.assertEqual(w.json()["provenance"], "modeled_rule")
            self.assertGreater(w.json()["days"][0]["et0_fao_evapotranspiration_mm"], 0)
        finally:
            client.app.state.repository.close()
            get_settings.cache_clear()
            tmp.cleanup()

    def test_api_client_attaches_internal_token_and_session_headers(self) -> None:
        session = create_api_session(
            "http://127.0.0.1:8000",
            internal_token="s2s-secret",
            session_id="sess-42",
        )
        self.assertFalse(session.trust_env)
        self.assertEqual(session.headers.get("X-OasisGuard-Internal-Token"), "s2s-secret")
        self.assertEqual(session.headers.get("X-OasisGuard-Session-Id"), "sess-42")


if __name__ == "__main__":
    unittest.main()
