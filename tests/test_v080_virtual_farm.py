"""Unit and integration tests for the interactive Virtual Farm Simulator."""

from __future__ import annotations

import json
import math
from pathlib import Path
import tempfile

from app.schemas import AnalysisRequest
from app.services import run_analysis
from oasisguard.virtual_farm import (
    build_virtual_farm_state,
    compute_root_zone_layer_profile,
    load_verified_historical_weather,
    render_virtual_farm_html,
)


def _req(**overrides) -> AnalysisRequest:
    base = {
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
    base.update(overrides)
    return AnalysisRequest(**base)


def test_root_zone_40_30_20_10_layer_profile_and_zero_drainage_honesty():
    # Valid positive LF: 4 depth quarters monotonically increase in steady-state ECe with depth
    layers = compute_root_zone_layer_profile(ecw=2.5, lf=0.20)
    assert len(layers) == 4
    assert [l["uptake_pct"] for l in layers] == [40, 30, 20, 10]
    assert all(l["conceptual_steady_state_screening"] is True for l in layers)
    assert all(l["dynamic_soil_simulation"] is False for l in layers)
    mids = [l["ece_mid_ds_m"] for l in layers]
    assert mids[0] < mids[1] < mids[2] < mids[3]
    # Top of Q1 (u=0) must equal 0.5 * ECw = 1.25 dS/m; bottom of Q4 (u=1) = 0.5 * ECw / LF = 6.25 dS/m
    assert math.isclose(layers[0]["ece_top_ds_m"], 1.25, rel_tol=1e-6)
    assert math.isclose(layers[3]["ece_bot_ds_m"], 6.25, rel_tol=1e-6)

    # Zero drainage with saline water -> undefined values, high risk (never fabricated numbers)
    zero_layers = compute_root_zone_layer_profile(ecw=2.5, lf=0.0)
    assert all(l["ece_mid_ds_m"] is None and l["status"] == "high" for l in zero_layers)

    # Missing ECw -> insufficient_evidence
    missing_layers = compute_root_zone_layer_profile(ecw=None, lf=0.2)
    assert all(l["ece_mid_ds_m"] is None and l["status"] == "insufficient_evidence" for l in missing_layers)


def test_virtual_farm_state_tracks_live_engine_inputs_and_guardrails():
    # Baseline normal conditions vs higher ECw / different palm count / efficiency
    req_norm = _req()
    res_norm = run_analysis(req_norm)
    vf_norm = build_virtual_farm_state(res_norm, req_norm.model_dump(mode="json"), alternative_mode="robust_mc", lang="en")

    assert vf_norm["conceptual_illustration"] is True
    assert vf_norm["dynamic_soil_simulation"] is False
    assert vf_norm["fabricated_sensors"] is False
    assert vf_norm["baseline"]["daily_liters"] == 8000.0
    assert vf_norm["baseline"]["per_palm_liters"] == 160.0
    assert vf_norm["baseline"]["risk_level"] == "low"
    assert vf_norm["alternative"] is not None
    assert vf_norm["alternative"]["mc_satisfaction_pct"] >= 85.0
    assert vf_norm["specialist_review_required"] is True

    # Adjust controls: higher ECw (10 dS/m), 100 palms, lower efficiency (75%), higher ET0 (8 mm/d)
    req_hi = _req(
        tree_count=100,
        et0_mm_per_day=8.0,
        efficiency_percent=75.0,
        reported_irrigation_l_per_day=10000.0,
        salinity={"kind": "ecw", "value_ds_m": 10.0, "origin": "synthetic_demonstration"},
    )
    res_hi = run_analysis(req_hi)
    vf_hi = build_virtual_farm_state(res_hi, req_hi.model_dump(mode="json"), alternative_mode="robust_mc", lang="en")
    assert vf_hi["tree_count"] == 100
    assert vf_hi["baseline"]["per_palm_liters"] == 100.0
    assert vf_hi["baseline"]["risk_level"] == "high"
    assert vf_hi["specialist_review_required"] is True


def test_virtual_farm_html_renderer_en_ar_compact_full_and_xss_safety():
    req = _req()
    res = run_analysis(req)
    vf_en = build_virtual_farm_state(
        res,
        req.model_dump(mode="json"),
        farm_name="Demo <script>alert(1)</script> Block",
        alternative_mode="robust_mc",
        lang="en",
    )
    html_full_en = render_virtual_farm_html(vf_en, compact=False, lang="en")
    assert "Conceptual Illustration Only" in html_full_en
    assert "vf-canvas-0" in html_full_en and "vf-canvas-1" in html_full_en
    assert "<script>alert(1)</script>" not in html_full_en
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_full_en

    html_compact_en = render_virtual_farm_html(vf_en, compact=True, lang="en")
    assert "vf-canvas-0" in html_compact_en
    assert "vf-canvas-1" not in html_compact_en

    vf_ar = build_virtual_farm_state(res, req.model_dump(mode="json"), alternative_mode="best_feasible", lang="ar")
    html_full_ar = render_virtual_farm_html(vf_ar, compact=False, lang="ar")
    assert 'dir="rtl"' in html_full_ar
    assert "توضيح مفاهيمي فقط" in html_full_ar


def test_historical_weather_loader_never_fabricates_when_absent_and_loads_verified_archive():
    with tempfile.TemporaryDirectory() as tmp:
        missing = Path(tmp) / "missing_hist.json"
        assert load_verified_historical_weather(missing) is None

        # Invalid file missing attribution -> rejected cleanly
        bad = Path(tmp) / "unattributed.json"
        bad.write_text(json.dumps({"days": [{"date": "2025-07-01", "et0_fao_evapotranspiration_mm": 8.5}]}), encoding="utf-8")
        assert load_verified_historical_weather(bad) is None

        # Valid verified archive -> loaded cleanly
        good = Path(tmp) / "verified.json"
        good.write_text(
            json.dumps(
                {
                    "source": "open-meteo-archive",
                    "provenance": "open_meteo_historical_archive",
                    "attribution": "Historical weather by Open-Meteo.com (CC BY 4.0)",
                    "date_range": "2025-07-01..2025-07-02",
                    "days": [
                        {"date": "2025-07-01", "et0_fao_evapotranspiration_mm": 8.2, "temperature_2m_max_c": 44.0, "temperature_2m_min_c": 29.0},
                        {"date": "2025-07-02", "et0_fao_evapotranspiration_mm": 8.5, "temperature_2m_max_c": 45.1, "temperature_2m_min_c": 30.2},
                    ],
                }
            ),
            encoding="utf-8",
        )
        loaded = load_verified_historical_weather(good)
        assert loaded is not None
        assert len(loaded["days"]) == 2
        assert loaded["provenance"] == "open_meteo_historical_archive"
