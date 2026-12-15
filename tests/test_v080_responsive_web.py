"""Tests for the responsive PWA frontend routes, report export API, and virtual-farm state endpoint."""

from __future__ import annotations

import os
import tempfile

from fastapi.testclient import TestClient

from app.config import get_settings


def _sample_analysis_payload() -> dict:
    return {
        "area_m2": 1000.0,
        "tree_count": 50,
        "et0_mm_per_day": 6.0,
        "et0_origin": "synthetic_demonstration",
        "kc": 0.9,
        "kc_origin": "synthetic_demonstration",
        "efficiency_percent": 85.0,
        "effective_rain_mm_per_day": 0.0,
        "rain_origin": "synthetic_demonstration",
        "reported_irrigation_l_per_day": 8000.0,
        "reported_irrigation_origin": "synthetic_demonstration",
        "irrigation_method": "drip",
        "scenario_origin": "synthetic_demonstration",
        "salinity": {"kind": "ecw", "value_ds_m": 2.5, "origin": "synthetic_demonstration"},
    }


def test_responsive_pwa_assets_and_api_report_and_virtual_farm_endpoints():
    with tempfile.TemporaryDirectory() as tmp:
        orig_db = os.environ.get("OASISGUARD_DATABASE_PATH")
        os.environ["OASISGUARD_DATABASE_PATH"] = f"{tmp}/resp_web.db"
        get_settings.cache_clear()
        from app.main import create_app

        app = create_app()
        client = TestClient(app)
        try:
            # 1. Static responsive PWA shell & custom date palm assets
            for path, expected_sub in (
                ("/", "OasisGuard AI"),
                ("/static/styles.css", "--forest"),
                ("/static/app.js", "refreshAnalysis"),
                ("/manifest.json", "OasisGuard AI"),
                ("/icon.svg", "<svg"),
                ("/sw.js", "CACHE_NAME"),
            ):
                r = client.get(path)
                assert r.status_code == 200, f"Failed GET {path}: {r.status_code}"
                assert expected_sub in r.text

            for img_path in ("/static/assets/liwa_palms_hero.jpg", "/static/assets/palm_drip_cutaway.jpg"):
                img_r = client.get(img_path)
                assert img_r.status_code == 200
                assert 50_000 < len(img_r.content) < 350_000, f"Unexpected image size for {img_path}: {len(img_r.content)} bytes"
                assert "max-age=86400" in img_r.headers.get("Cache-Control", "")

            # 2. Deterministic SHA-256 report export endpoint (EN & AR, Farmer & Expert)
            rep_en = client.post(
                "/api/v1/reports/export",
                json={
                    "analysis": _sample_analysis_payload(),
                    "farm_profile": {"name": "Demo farm", "origin": "synthetic_demonstration"},
                    "lang": "en",
                    "fmt": "html",
                    "style": "farmer",
                },
            )
            assert rep_en.status_code == 200
            assert len(rep_en.headers.get("X-OasisGuard-Input-Hash", "")) == 64
            assert "Demo farm" in rep_en.text

            rep_ar = client.post(
                "/api/v1/reports/export",
                json={
                    "analysis": _sample_analysis_payload(),
                    "farm_profile": {"name": "مزرعة تجريبية", "origin": "synthetic_demonstration"},
                    "lang": "ar",
                    "fmt": "html",
                    "style": "expert",
                },
            )
            assert rep_ar.status_code == 200
            assert 'dir="rtl"' in rep_ar.text

            # 3. Grounded Virtual Farm Simulator state endpoint
            vf = client.post(
                "/api/v1/virtual-farm/state?alternative_mode=robust_mc&lang=en&farm_name=Demo",
                json=_sample_analysis_payload(),
            )
            assert vf.status_code == 200
            vf_body = vf.json()
            assert vf_body["conceptual_illustration"] is True
            assert vf_body["dynamic_soil_simulation"] is False
            assert vf_body["baseline"]["daily_liters"] == 8000.0
            assert vf_body["alternative"] is not None
            assert vf_body["alternative"]["mc_satisfaction_pct"] >= 85.0
        finally:
            app.state.repository.close()
            if orig_db is None:
                os.environ.pop("OASISGUARD_DATABASE_PATH", None)
            else:
                os.environ["OASISGUARD_DATABASE_PATH"] = orig_db
            get_settings.cache_clear()
