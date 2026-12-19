"""TDD regression tests for all 12 independent ChatGPT review findings (P0, P1, P2)."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from unittest import mock

from fastapi.testclient import TestClient
import pytest

from app.config import get_settings
from app.db import DEMO_FARM_ID
from app.main import create_app
from app.schemas import AnalysisRequest
from app.services import run_analysis
from oasisguard.decision.historical_simulation import (
    DEFAULT_ARCHIVE_PATH,
    HistoricalSimulationConfig,
    compute_archive_days_sha256,
    load_historical_weather_archive,
    run_historical_simulation,
)
from oasisguard.decision.report import APP_VERSION
from oasisguard.models import IrrigationMethod

REPO_ROOT = Path(__file__).resolve().parents[1]


def _build_client(env_overrides: dict[str, str]) -> tuple[TestClient, tempfile.TemporaryDirectory]:
    tmp = tempfile.TemporaryDirectory()
    db_path = Path(tmp.name) / "review_fix.db"
    env = {
        "OASISGUARD_DATABASE_PATH": str(db_path),
        "OASISGUARD_GEMINI_API_KEY": "",
        **env_overrides,
    }
    get_settings.cache_clear()
    with mock.patch.dict(os.environ, env, clear=False):
        app = create_app()
    return TestClient(app), tmp


def test_p0_1_deployment_configs_serve_pwa_include_historical_and_keep_legacy_option():
    dockerfile = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    start_sh = (REPO_ROOT / "scripts" / "start_cloud.sh").read_text(encoding="utf-8")
    render_yaml = (REPO_ROOT / "render.yaml").read_text(encoding="utf-8")

    assert "COPY data/historical ./data/historical" in dockerfile
    assert "OASISGUARD_UI_MODE=pwa" in dockerfile
    assert "/api/v1/health" in dockerfile

    assert "OASISGUARD_UI_MODE" in start_sh
    assert "uvicorn app.main:create_app" in start_sh
    assert "streamlit run /app/app.py" in start_sh  # Legacy option preserved

    assert "healthCheckPath: /api/v1/health" in render_yaml
    assert "OASISGUARD_UI_MODE" in render_yaml
    assert "OASISGUARD_SESSION_SECRET" in render_yaml
    assert "OASISGUARD_INTERNAL_API_TOKEN" in render_yaml


def test_p0_2_public_demo_httponly_session_auth_csrf_isolation_and_rate_limit():
    internal_secret = "s2s-prod-internal-secret-999"
    session_secret = "hmac-session-signing-secret-888"
    admin_secret = "feedback-admin-secret-777"
    client, tmp = _build_client(
        {
            "OASISGUARD_PUBLIC_DEMO_MODE": "true",
            "OASISGUARD_DEMO_READ_ONLY_FARMS": "false",
            "OASISGUARD_INTERNAL_API_TOKEN": internal_secret,
            "OASISGUARD_SESSION_SECRET": session_secret,
            "OASISGUARD_FEEDBACK_ADMIN_TOKEN": admin_secret,
            "OASISGUARD_PUBLIC_DEMO_WRITE_RATE_LIMIT_RPM": "5",
        }
    )
    farm_payload = {
        "name": "Browser Demo Block",
        "notes": "Created via browser session",
        "area_m2": 1000.0,
        "tree_count": 50,
        "latitude": 23.13,
        "longitude": 53.78,
        "origin": "synthetic_demonstration",
        "ece_alert_ds_m": 4.0,
        "ecw_alert_ds_m": 2.7,
        "preferred_kc": 0.9,
        "preferred_efficiency_percent": 85.0,
        "irrigation_method": "drip",
        "baseline_daily_liters": 8000.0,
    }
    copilot_payload = {
        "question": "How much water do my palms need?",
        "lang": "en",
        "audience": "farmer",
        "offline_only": True,
        "analysis": {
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
        },
    }
    feedback_payload = {
        "participant_role": "grower",
        "device_type": "mobile",
        "ease_of_use": 5,
        "task_completion": "all",
        "clarity_of_results": 5,
        "assistant_used": "yes",
        "assistant_quality": 4,
        "what_was_useful": "Clear daily water need and salt caution guidance.",
        "no_issues_encountered": True,
        "encountered_issues": "",
        "improvement_suggestions": "",
        "workspace": "Farm Dashboard",
        "lang": "en",
    }
    try:
        # 1. Without token OR session cookie, protected endpoints reject with 401
        assert client.post("/api/v1/farms", json=farm_payload).status_code == 401
        assert client.post("/api/v1/copilot/chat", json=copilot_payload).status_code == 401
        assert client.post("/api/v1/feedback", json=feedback_payload).status_code == 401

        # 2. Browser requests a public-demo HttpOnly session cookie + CSRF token (never leaking secrets)
        sess_a = TestClient(client.app)
        s_resp = sess_a.post("/api/v1/session/demo")
        assert s_resp.status_code == 200
        s_body = s_resp.json()
        assert s_body["session_active"] is True
        csrf_a = s_body["csrf_token"]
        assert csrf_a and len(csrf_a) >= 24
        set_cookie_hdr = s_resp.headers.get("set-cookie", "").lower()
        assert "oasisguard_demo_session=" in set_cookie_hdr
        assert "httponly" in set_cookie_hdr
        assert "samesite=lax" in set_cookie_hdr
        for secret in (internal_secret, session_secret, admin_secret):
            assert secret not in s_resp.text

        # 3. Missing or invalid CSRF header is rejected (401) even with valid HttpOnly cookie
        assert sess_a.post("/api/v1/farms", json=farm_payload).status_code == 401
        assert sess_a.post("/api/v1/farms", json=farm_payload, headers={"X-OasisGuard-CSRF-Token": "bad"}).status_code == 401

        # 4. Valid HttpOnly cookie + CSRF allows farm CRUD, Copilot, and Feedback
        hdr_a = {"X-OasisGuard-CSRF-Token": csrf_a}
        created = sess_a.post("/api/v1/farms", json=farm_payload, headers=hdr_a)
        assert created.status_code == 201
        farm_id = created.json()["id"]

        cop = sess_a.post("/api/v1/copilot/chat", json=copilot_payload, headers=hdr_a)
        assert cop.status_code == 200
        assert cop.json()["reply"]

        fb = sess_a.post("/api/v1/feedback", json=feedback_payload, headers=hdr_a)
        assert fb.status_code == 201

        # 5. Browser demo session CANNOT access admin feedback summary/export (401)
        assert sess_a.get("/api/v1/feedback/summary", headers=hdr_a).status_code == 401
        assert sess_a.get("/api/v1/feedback/export?fmt=csv", headers=hdr_a).status_code == 401

        # 6. Second browser session B is isolated from A and cannot spoof X-OasisGuard-Session-Id
        sess_b = TestClient(client.app)
        s_b = sess_b.post("/api/v1/session/demo")
        assert s_b.status_code == 200
        hdr_b = {"X-OasisGuard-CSRF-Token": s_b.json()["csrf_token"]}
        farms_b = [f["id"] for f in sess_b.get("/api/v1/farms").json()["farms"]]
        assert farms_b == [DEMO_FARM_ID]
        assert sess_b.patch(f"/api/v1/farms/{farm_id}", json={"name": "Hijack"}, headers=hdr_b).status_code == 403
        assert sess_b.delete(f"/api/v1/farms/{farm_id}", headers=hdr_b).status_code == 403

        # 7. Per-session write rate limit triggers 429 on burst writes
        # Session A already performed 3 writes (create farm, copilot, feedback); limit is 5 RPM -> 4th, 5th pass, 6th -> 429
        assert sess_a.patch(f"/api/v1/farms/{farm_id}", json={"name": "Upd1"}, headers=hdr_a).status_code == 200
        assert sess_a.patch(f"/api/v1/farms/{farm_id}", json={"name": "Upd2"}, headers=hdr_a).status_code == 200
        burst = sess_a.delete(f"/api/v1/farms/{farm_id}", headers=hdr_a)
        assert burst.status_code == 429
    finally:
        client.app.state.repository.close()
        get_settings.cache_clear()
        tmp.cleanup()

    # 8. When public_demo_mode=False, /api/v1/session/demo is forbidden (403)
    client_priv, tmp2 = _build_client(
        {"OASISGUARD_PUBLIC_DEMO_MODE": "false", "OASISGUARD_INTERNAL_API_TOKEN": internal_secret}
    )
    try:
        assert client_priv.post("/api/v1/session/demo").status_code == 403
    finally:
        client_priv.app.state.repository.close()
        get_settings.cache_clear()
        tmp2.cleanup()


def test_p0_3_historical_simulation_strictly_advisory_everywhere():
    sim = run_historical_simulation(
        config=HistoricalSimulationConfig(
            area_m2=1000.0,
            tree_count=50,
            kc=0.9,
            efficiency_percent=85.0,
            baseline_daily_liters=8000.0,
            ecw_ds_m=2.5,
            irrigation_method=IrrigationMethod.drip,
            mc_samples=200,
            seed=42,
            include_daily_timeline=True,
            include_visual_farm_frames=True,
        )
    )
    assert sim["governance"]["actionable"] is False
    assert sim["governance"]["specialist_review_required"] is True
    assert sim["governance"]["advisory_only"] is True

    # ZERO individual daily records or visual frames may claim actionable=True
    for day in sim["daily_timeline"]:
        ua = day["policies"]["uncertainty_aware"]
        assert ua["actionable"] is False, f"Day {day['date']} returned actionable=True!"
        assert ua["specialist_review_required"] is True
        assert ua["advisory_only"] is True

    for frame in sim["visual_farm_frames"]:
        assert frame["actionable"] is False
        assert frame["specialist_review_required"] is True
        assert frame["advisory_only"] is True


def test_p0_4_frontend_never_fabricates_previous_ece():
    app_js = (REPO_ROOT / "backend" / "app" / "static" / "app.js").read_text(encoding="utf-8")
    assert "Number(c.ec_value_ds_m || 4) - 0.2" not in app_js
    assert "previous_ece_ds_m" in app_js


def test_p1_5_safe_quantiles_honestly_handles_non_finite_ece_and_valid_json():
    # S1 (crop-only) has LF=0 in ~50%+ of samples -> ECe_ss = +inf in those samples!
    req = AnalysisRequest(
        area_m2=1000.0,
        tree_count=50,
        et0_mm_per_day=6.0,
        et0_origin="synthetic_demonstration",
        kc=0.9,
        kc_origin="synthetic_demonstration",
        efficiency_percent=85.0,
        effective_rain_mm_per_day=0.0,
        rain_origin="synthetic_demonstration",
        reported_irrigation_l_per_day=8000.0,
        reported_irrigation_origin="synthetic_demonstration",
        irrigation_method="drip",
        scenario_origin="synthetic_demonstration",
        salinity={"kind": "ecw", "value_ds_m": 2.5, "origin": "synthetic_demonstration"},
        uncertainty={"enabled": True, "n_samples": 1000, "seed": 42},
    )
    res = run_analysis(req)
    # Must serialize strictly as valid RFC 8259 JSON (no Infinity or NaN)
    json.dumps(res, allow_nan=False)

    mc = res["v04_optimization"]["monte_carlo_uncertainty"]
    by_id = {c["option_id"]: c for c in mc["candidates"]}
    s1 = by_id["S1"]
    assert s1["non_finite_ece_fraction"] > 0.25
    assert s1["non_finite_ece_fraction"] == pytest.approx(1.0 - s1["finite_ece_fraction"], abs=1e-4)
    # Unbounded p95 MUST NOT silently hide infinite tail as a finite number
    assert s1["ece_ss_p95_unbounded"] is True
    assert s1["ece_ss_p95_ds_m"] is None
    assert "ece_ss_finite_only_p95_ds_m" in s1
    assert s1["ece_quantiles_note"]

    # Fully finite candidate (S2_target or high-LF frontier) reports finite p05/p50/p95 with unbounded=False
    high_lf = [c for c in mc["candidates"] if c["non_finite_ece_fraction"] == 0.0][0]
    assert high_lf["ece_ss_p95_unbounded"] is False
    assert high_lf["ece_ss_p95_ds_m"] is not None


def test_p1_6_incomplete_period_never_reports_full_year_annual_totals(tmp_path: Path):
    archive = load_historical_weather_archive(DEFAULT_ARCHIVE_PATH)
    # 10-day partial archive
    sub_days = archive["days"][:10]
    partial = {
        **archive,
        "archive_id": "partial_10d",
        "day_count": 10,
        "date_start": sub_days[0]["date"],
        "date_end": sub_days[-1]["date"],
        "days": sub_days,
        "days_sha256": compute_archive_days_sha256(sub_days),
    }
    p = tmp_path / "partial.json"
    p.write_text(json.dumps(partial), encoding="utf-8")

    sim = run_historical_simulation(
        archive_path=p,
        config=HistoricalSimulationConfig(
            area_m2=1000.0,
            tree_count=50,
            kc=0.9,
            efficiency_percent=85.0,
            baseline_daily_liters=12000.0,
            ecw_ds_m=2.5,
            mc_samples=200,
            seed=42,
        ),
    )
    assert sim["weather_summary"]["is_complete_year"] is False
    assert sim["weather_summary"]["period_completeness"] == "incomplete_period"
    for pk in ("fixed_baseline", "crop_only", "uncertainty_aware"):
        pol = sim["policies"][pk]
        assert pol["annual_volume_l"] is None
        assert pol["annual_volume_m3"] is None
        assert pol["period_volume_l"] > 0
        if pk != "fixed_baseline":
            assert pol["water_difference_vs_baseline_pct"] is None
            assert pol["period_water_difference_vs_baseline_pct"] is not None


def test_p1_8_shared_mc_samples_across_all_policies_and_independent_benchmarks():
    for base_l, expected_base_m3, expected_rob_diff in (
        (8000.0, 2920.0, -28.23),
        (12000.0, 4380.0, 14.51),
    ):
        sim = run_historical_simulation(
            config=HistoricalSimulationConfig(
                area_m2=1000.0,
                tree_count=50,
                kc=0.9,
                efficiency_percent=85.0,
                baseline_daily_liters=base_l,
                ecw_ds_m=2.5,
                irrigation_method=IrrigationMethod.drip,
                mc_samples=500,
                seed=42,
                include_daily_timeline=False,
            )
        )
        assert sim["weather_summary"]["is_complete_year"] is True
        s0 = sim["policies"]["fixed_baseline"]
        s1 = sim["policies"]["crop_only"]
        rob = sim["policies"]["uncertainty_aware"]

        # Exact independent historical benchmarks
        assert s0["annual_volume_m3"] == pytest.approx(expected_base_m3, abs=0.01)
        assert s1["annual_volume_m3"] == pytest.approx(2690.036, abs=0.05)
        assert rob["annual_volume_m3"] == pytest.approx(3744.373, abs=0.05)
        assert rob["water_difference_vs_baseline_pct"] == pytest.approx(expected_rob_diff, abs=0.05)

        # Identical shared MC evaluation across ALL 3 policies, distinct from nominal counts
        for pol in (s0, s1, rob):
            assert pol["evaluated_on_identical_mc_samples"] is True
            assert "nominal_water_demand_failure_days" in pol
            assert "nominal_salinity_exceedance_days" in pol
            assert pol["mean_assumed_satisfaction_fraction"] is not None
            assert pol["mean_assumed_water_failure_fraction"] is not None
            assert pol["mean_assumed_salinity_exceedance_fraction"] is not None
        assert rob["mean_assumed_satisfaction_fraction"] > s0["mean_assumed_satisfaction_fraction"]
        # S1 fails nominal salinity 365/365 days, while under MC draws where sampled ETc < nominal ETc it satisfies ~17% (still far below robust >=85%)
        assert s1["nominal_salinity_exceedance_days"] == 365
        assert 0.0 < s1["mean_assumed_satisfaction_fraction"] < 0.30
        assert rob["mean_assumed_satisfaction_fraction"] >= 0.85


def test_p1_7_p1_9_p2_10_11_12_ui_version_pathsep_and_modeled_risk_wording():
    assert APP_VERSION == "0.8.1"
    client, tmp = _build_client({})
    try:
        assert client.get("/api/v1/health").json()["version"] == "0.8.1"
        assert client.get("/api/v1/meta").json()["version"] == "0.8.1"
    finally:
        client.app.state.repository.close()
        get_settings.cache_clear()
        tmp.cleanup()

    # Cross-platform os.pathsep in QA scripts
    run_qa = (REPO_ROOT / "scripts" / "run_qa_audit.py").read_text(encoding="utf-8")
    e2e_qa = (REPO_ROOT / "tests" / "e2e" / "test_cross_browser_qa.py").read_text(encoding="utf-8")
    assert "os.pathsep" in run_qa
    assert "os.pathsep" in e2e_qa

    # P1 #7, P1 #9, P2 #12 in PWA JS & i18n
    app_js = (REPO_ROOT / "backend" / "app" / "static" / "app.js").read_text(encoding="utf-8")
    assert "simPlaybackOverride" in app_js
    assert "/historical/simulate" in app_js
    assert '"Low modeled risk"' in app_js
    en_i18n = json.loads((REPO_ROOT / "src" / "oasisguard" / "i18n" / "en.json").read_text(encoding="utf-8"))
    assert "0.8.1" in en_i18n["version_badge"]
    assert "modeled" in en_i18n["farmer"]["salinity_badge"]["low"].lower()
