"""Regression tests for v0.8.1 Badr branch improvements:
- Single-source version synchronization (_version.py) & PWA cache-busting parity
- Numerical Verification Report fixes (Nominal ECe_ss vs. MC p50 ECe separation + 2-decimal flow display)
- FAO-56 Table 12 / Eq. 62 hyper-arid date palm Kc & Al-Muaini (2019b) canopy light-interception helpers
- Opt-in 4-layer (40-30-20-10) daily transient root-zone salt-mass balance conservation & disclosures
- Thread-safe WAL SQLite longitudinal farm_measurements, EC25 normalization, ec_bulk quarantine & session isolation
- U03 practical grower UI hooks & repository Markdown link / merge-conflict hygiene
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import tempfile

from fastapi.testclient import TestClient
import pytest

from app.config import get_settings
from app.domain.salinity import MeasurementKind
from app.main import APP_VERSION, create_app
from app.schemas import AnalysisRequest
from app.services import run_analysis
from oasisguard._version import __version__
from oasisguard.agronomy.crop_coefficients import (
    adjust_kc_arid_climate,
    estimate_etc_canopy_light_interception,
    fao56_date_palm_stage_kc,
)
from oasisguard.agronomy.leaching import steady_state_ece
from oasisguard.decision.historical_simulation import (
    HistoricalSimulationConfig,
    run_historical_simulation,
    simulate_transient_root_zone_salt_balance,
)
from oasisguard.decision.report import APP_VERSION as REPORT_APP_VERSION
from oasisguard.virtual_farm import build_virtual_farm_state

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_client(extra_env: dict[str, str] | None = None):
    tmp = tempfile.TemporaryDirectory()
    db_path = Path(tmp.name) / "test_v081.db"
    env_backup = os.environ.copy()
    os.environ["OASISGUARD_DATABASE_PATH"] = str(db_path)
    os.environ["OASISGUARD_PUBLIC_DEMO_MODE"] = "true"
    os.environ["OASISGUARD_DEMO_READ_ONLY_FARMS"] = "false"
    if extra_env:
        os.environ.update(extra_env)
    get_settings.cache_clear()
    app = create_app()
    client = TestClient(app)
    return client, tmp, env_backup


def _teardown_client(client: TestClient, tmp: tempfile.TemporaryDirectory, env_backup: dict[str, str]) -> None:
    client.app.state.repository.close()
    os.environ.clear()
    os.environ.update(env_backup)
    get_settings.cache_clear()
    tmp.cleanup()


def test_version_single_source_of_truth_and_pwa_shell_sync():
    assert __version__ == "0.8.1"
    assert APP_VERSION == __version__
    assert REPORT_APP_VERSION == __version__

    index_html = (REPO_ROOT / "backend" / "app" / "static" / "index.html").read_text(encoding="utf-8")
    sw_js = (REPO_ROOT / "backend" / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    app_js = (REPO_ROOT / "backend" / "app" / "static" / "app.js").read_text(encoding="utf-8")

    css_match = re.search(r'/static/styles\.css\?v=[A-Za-z0-9._-]+', index_html)
    js_match = re.search(r'/static/app\.js\?v=[A-Za-z0-9._-]+', index_html)
    assert css_match is not None and js_match is not None
    assert css_match.group(0) in sw_js
    assert js_match.group(0) in sw_js
    assert "Al Dhafra · v0.8.1" in index_html
    assert "Al Dhafra · v0.8.1" in app_js
    assert "v0.8.1-sim" in app_js


def test_virtual_farm_separates_nominal_fao29_ece_from_mc_p50_ece():
    req_dict = {
        "tree_count": 50,
        "area_m2": 1000.0,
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
        "salinity": {
            "kind": "ecw",
            "value_ds_m": 2.5,
            "origin": "synthetic_demonstration",
            "ecw_alert_ds_m": 2.7,
        },
    }
    res = run_analysis(AnalysisRequest(**req_dict))
    vf = build_virtual_farm_state(res, req_dict, alternative_mode="robust_mc", lang="en")

    base_p = vf["baseline"]
    alt_p = vf["alternative"]
    assert alt_p is not None

    expected_base_nom = round(float(steady_state_ece(2.5, base_p["lf"])), 2)
    expected_alt_nom = round(float(steady_state_ece(2.5, alt_p["lf"])), 2)

    assert base_p["nominal_ece_ss_ds_m"] == expected_base_nom
    assert alt_p["nominal_ece_ss_ds_m"] == expected_alt_nom
    assert alt_p["modeled_ece_ss_ds_m"] == expected_alt_nom
    assert alt_p["mc_ece_p50_ds_m"] is not None
    # Under asymmetric MC draws, p50 (~2.73) differs slightly from nominal (~2.70); both are now explicit
    assert alt_p["nominal_ece_ss_ds_m"] == 2.70
    assert alt_p["mc_ece_p50_ds_m"] >= alt_p["nominal_ece_ss_ds_m"]

    app_js = (REPO_ROOT / "backend" / "app" / "static" / "app.js").read_text(encoding="utf-8")
    assert "Nominal ECe_ss (dS/m)" in app_js
    assert "MC p50 ECe (dS/m)" in app_js
    assert "fmtNum(f.water_flow_l_min, 2)" in app_js


def test_fao56_hyper_arid_crop_coefficients_and_canopy_interception():
    assert fao56_date_palm_stage_kc("initial") == 0.90
    assert fao56_date_palm_stage_kc("mid") == 0.95
    assert fao56_date_palm_stage_kc("end") == 0.95
    assert fao56_date_palm_stage_kc("late") == 0.95
    with pytest.raises(ValueError):
        fao56_date_palm_stage_kc("unknown_stage")  # type: ignore[arg-type]

    # At FAO-56 standard sub-humid conditions (u2=2.0 m/s, RHmin=45%), adjustment is 0
    std = adjust_kc_arid_climate(0.95, u2_m_s=2.0, rh_min_pct=45.0, crop_height_m=8.0)
    assert std["kc_adjusted"] == pytest.approx(0.95, abs=1e-4)

    # Under Liwa summer hyper-arid conditions (u2=3.5 m/s, RHmin=15% clamped to FAO-56 20%, h=8 m), Kc increases to ~1.164
    arid = adjust_kc_arid_climate(0.95, u2_m_s=3.5, rh_min_pct=15.0, crop_height_m=8.0)
    assert 1.12 <= arid["kc_adjusted"] <= 1.20
    assert arid["delta_kc"] > 0.15

    # Al-Muaini et al. (2019b) canopy light-interception scaling
    canopy = estimate_etc_canopy_light_interception(8.0, light_interception_fraction=0.60)
    assert canopy["effective_kc"] == pytest.approx(0.57, abs=1e-4)
    assert canopy["etc_mm_per_day"] == pytest.approx(4.56, abs=1e-3)
    with pytest.raises(ValueError):
        estimate_etc_canopy_light_interception(8.0, light_interception_fraction=1.2)


def test_transient_4layer_salt_mass_balance_conservation_and_api_opt_in():
    # Default historical simulation keeps transient_salt_balance disabled (None)
    default_sim = run_historical_simulation(
        config=HistoricalSimulationConfig(mc_samples=120, include_daily_timeline=False)
    )
    assert default_sim["transient_salt_balance"] is None

    # Opt-in transient simulation preserves exact salt-mass closure across all 365 days
    trans_sim = run_historical_simulation(
        config=HistoricalSimulationConfig(
            mc_samples=120,
            include_daily_timeline=False,
            include_transient_salt_balance=True,
            ecw_ds_m=2.5,
            baseline_daily_liters=8000.0,
        )
    )
    tb = trans_sim["transient_salt_balance"]
    assert tb is not None
    assert tb["field_calibrated"] is False
    assert tb["exploratory_uncalibrated_transient_preview"] is True
    assert tb["replaces_primary_steady_state_advisory"] is False

    for pol_key in ("fixed_baseline", "crop_only", "uncertainty_aware"):
        p_tb = tb["policies"][pol_key]
        assert p_tb["evaluated_days"] == 365
        assert p_tb["mass_balance_closure_error_ds_m_l"] < 1e-8
        assert p_tb["field_calibrated"] is False

    # Zero-leaching Crop-Only (S1) retains significantly more root-zone salt than Uncertainty-Aware leaching
    s1_tb = tb["policies"]["crop_only"]
    rob_tb = tb["policies"]["uncertainty_aware"]
    assert s1_tb["final_uptake_weighted_ece_ds_m"] > rob_tb["final_uptake_weighted_ece_ds_m"]
    assert rob_tb["cumulative_salt_leached_ds_m_l"] > s1_tb["cumulative_salt_leached_ds_m_l"]


def test_sqlite_wal_farm_measurements_ec25_quarantine_and_session_isolation():
    client, tmp, env_backup = _make_client()
    try:
        repo = client.app.state.repository
        journal_mode = repo._connection.execute("PRAGMA journal_mode").fetchone()[0].lower()
        assert journal_mode == "wal"

        # Session A mints demo cookie + CSRF token and creates a farm
        sess_a = client.post("/api/v1/session/demo")
        assert sess_a.status_code == 200
        csrf_a = sess_a.json()["csrf_token"]
        headers_a = {"X-OasisGuard-CSRF-Token": csrf_a}

        create_res = client.post(
            "/api/v1/farms",
            headers=headers_a,
            json={
                "name": "Liwa Measurement Test Block",
                "notes": "Longitudinal test",
                "area_m2": 1000.0,
                "tree_count": 50,
                "origin": "measured",
                "ece_alert_ds_m": 4.0,
            },
        )
        assert create_res.status_code == 201
        farm_id = create_res.json()["id"]

        # Reject calculated origin on measurement table
        bad_origin = client.post(
            f"/api/v1/farms/{farm_id}/measurements",
            headers=headers_a,
            json={
                "measurement_kind": "ece",
                "value_ds_m": 3.0,
                "measured_at": "2026-12-01T08:00:00Z",
                "origin": "calculated",
            },
        )
        assert bad_origin.status_code == 422

        # Add 3 high bulk soil EC readings -> must remain quarantined and NEVER trigger lab ECe trend caution
        for idx, val in enumerate((2.5, 4.0, 5.5), start=1):
            r_bulk = client.post(
                f"/api/v1/farms/{farm_id}/measurements",
                headers=headers_a,
                json={
                    "measurement_kind": "bulk_sensor",
                    "value_ds_m": val,
                    "temperature_c": 30.0,
                    "measured_at": f"2026-12-0{idx}T08:00:00Z",
                    "origin": "measured",
                },
            )
            assert r_bulk.status_code == 201
            m_bulk = r_bulk.json()["measurement"]
            assert m_bulk["equivalent_to_lab_ece"] is False
            assert m_bulk["calibration_required_for_ece"] is True
            # At 30°C (>25°C), EC25 temperature-compensated value is lower than raw EC_t
            assert m_bulk["ec25_ds_m"] < val

        list_after_bulk = client.get(f"/api/v1/farms/{farm_id}/measurements")
        assert list_after_bulk.status_code == 200
        trend_bulk = list_after_bulk.json()["ece_trend_summary"]
        assert trend_bulk["lab_ece_sample_count"] == 0
        assert trend_bulk["quarantined_ec_bulk_count"] == 3
        assert trend_bulk["rising_trend_caution"] is False

        # Add 3 dated rising laboratory saturated-paste ECe readings (2.8 -> 3.1 -> 3.5 dS/m at 25°C)
        for day_num, val in ((10, 2.8), (14, 3.1), (18, 3.5)):
            r_ece = client.post(
                f"/api/v1/farms/{farm_id}/measurements",
                headers=headers_a,
                json={
                    "measurement_kind": "ece",
                    "value_ds_m": val,
                    "temperature_c": 25.0,
                    "measured_at": f"2026-12-{day_num}T09:00:00Z",
                    "origin": "measured",
                },
            )
            assert r_ece.status_code == 201

        list_after_ece = client.get(f"/api/v1/farms/{farm_id}/measurements?kind=ece")
        assert list_after_ece.status_code == 200
        body_ece = list_after_ece.json()
        assert len(body_ece["measurements"]) == 3
        trend_ece = body_ece["ece_trend_summary"]
        assert trend_ece["lab_ece_sample_count"] == 3
        assert trend_ece["rising_trend_caution"] is True
        assert trend_ece["last_three_delta_ds_m"] == pytest.approx(0.7, abs=1e-3)

        # Cross-session isolation: fresh client B cannot read or write Session A's farm measurements
        client_b = TestClient(client.app)
        sess_b = client_b.post("/api/v1/session/demo")
        csrf_b = sess_b.json()["csrf_token"]
        assert client_b.get(f"/api/v1/farms/{farm_id}/measurements").status_code == 403
        assert (
            client_b.post(
                f"/api/v1/farms/{farm_id}/measurements",
                headers={"X-OasisGuard-CSRF-Token": csrf_b},
                json={
                    "measurement_kind": "ecw",
                    "value_ds_m": 2.4,
                    "measured_at": "2026-12-19T08:00:00Z",
                    "origin": "measured",
                },
            ).status_code
            == 403
        )
    finally:
        _teardown_client(client, tmp, env_backup)


def test_u03_ui_utilities_and_repository_markdown_links_integrity():
    client, tmp, env_backup = _make_client()
    try:
        landing = client.get("/")
        assert landing.status_code == 200
        assert "Every drop" in landing.text
        dashboard = client.get("/app")
        assert dashboard.status_code == 200
        assert "OasisGuard AI" in dashboard.text
        app_js = (REPO_ROOT / "backend" / "app" / "static" / "app.js").read_text(encoding="utf-8")
        # U03 practical grower decision-support utilities + U04 loading/validation refinements coexist
        assert 'data-season-et0="4.05"' in app_js
        assert 'data-season-et0="9.35"' in app_js
        assert "btn-copy-field-summary" in app_js
        assert "pumping-cost-estimator" in app_js
        assert "not verified field savings" in app_js
        assert "loading_stage_connecting" in app_js
        assert "validateFarmFormInputs" in app_js
    finally:
        _teardown_client(client, tmp, env_backup)

    # Ensure zero git conflict markers and zero broken relative Markdown links in README.md and researches/README.md
    for md_rel in ("README.md", "researches/README.md"):
        md_path = REPO_ROOT / md_rel
        text = md_path.read_text(encoding="utf-8")
        assert "<<<<<<<" not in text
        assert ">>>>>>>" not in text
        assert "badr/docs/" not in text
        for raw_target in re.findall(r"\]\(([^)]+)\)", text):
            target = raw_target.split("#", 1)[0].strip()
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (md_path.parent / target).resolve()
            assert resolved.exists(), f"Broken link in {md_rel}: {raw_target} -> {resolved}"
