"""Phase D: Historical Al Dhafra Weather Simulation scientific consistency, guardrail, and API tests."""

from __future__ import annotations

from datetime import date, timedelta
import json
import os
from pathlib import Path
import tempfile

from fastapi.testclient import TestClient
import pytest

from app.config import get_settings
from oasisguard.config import load_thresholds
from oasisguard.decision.frontier import evaluate_tradeoff_frontier
from oasisguard.decision.historical_simulation import (
    DEFAULT_ARCHIVE_PATH,
    HistoricalSimulationConfig,
    compute_archive_days_sha256,
    load_historical_weather_archive,
    run_historical_simulation,
)
from oasisguard.decision.scenarios import assess_baseline_schedule, build_candidates, compare_scenarios, select_recommendations
from oasisguard.decision.uncertainty import UncertaintyConfig, run_monte_carlo_uncertainty
from oasisguard.models import IrrigationMethod


def test_verified_al_dhafra_historical_archive_provenance_and_missing_data_handling(tmp_path: Path):
    archive = load_historical_weather_archive(DEFAULT_ARCHIVE_PATH)
    assert archive["archive_id"] == "al_dhafra_liwa_2025"
    assert archive["day_count"] == 365
    assert archive["date_start"] == "2025-01-01"
    assert archive["date_end"] == "2025-12-31"
    assert archive["data_origin"] == "weather_model_reanalysis"
    assert "Al Dhafra" in archive["location_name"]
    assert "CC BY 4.0" in archive["attribution"]
    assert "ERA5" in archive["attribution"]
    assert archive["retrieved_at_utc"]
    assert archive["requested_coordinates"]["latitude"] == pytest.approx(23.1333, abs=1e-4)
    assert archive["requested_coordinates"]["longitude"] == pytest.approx(53.7833, abs=1e-4)
    assert archive["resolved_grid_coordinates"]["latitude"] is not None
    assert "et0_fao_evapotranspiration_mm" in archive["units"]
    assert archive["missing_data_policy"]
    assert archive["missing_counts"]["et0_fao_evapotranspiration_mm"] == 0

    # Verify consecutive dates and cryptographic integrity checksum
    dates = [date.fromisoformat(d["date"]) for d in archive["days"]]
    assert len(dates) == 365
    for i in range(1, len(dates)):
        assert dates[i] - dates[i - 1] == timedelta(days=1)
    assert compute_archive_days_sha256(archive["days"]) == archive["days_sha256"]

    # Missing-data handling: Hargreaves fallback when ET0 missing & temps exist; excluded (never 0) when both missing
    custom_days = [
        {
            "date": "2025-06-01",
            "et0_fao_evapotranspiration_mm": 9.0,
            "temperature_2m_max_c": 44.0,
            "temperature_2m_min_c": 27.0,
            "precipitation_sum_mm": 0.0,
            "wind_speed_10m_max_km_h": 20.0,
            "et0_origin": "weather_model_reanalysis",
        },
        {
            "date": "2025-06-02",
            "et0_fao_evapotranspiration_mm": None,
            "temperature_2m_max_c": 45.0,
            "temperature_2m_min_c": 28.0,
            "precipitation_sum_mm": 0.0,
            "wind_speed_10m_max_km_h": 18.0,
            "et0_origin": "missing",
        },
        {
            "date": "2025-06-03",
            "et0_fao_evapotranspiration_mm": None,
            "temperature_2m_max_c": None,
            "temperature_2m_min_c": None,
            "precipitation_sum_mm": None,
            "wind_speed_10m_max_km_h": None,
            "et0_origin": "missing",
        },
    ]
    custom_archive = {
        **archive,
        "archive_id": "custom_missing_test",
        "day_count": 3,
        "date_start": "2025-06-01",
        "date_end": "2025-06-03",
        "days": custom_days,
        "days_sha256": compute_archive_days_sha256(custom_days),
    }
    p = tmp_path / "custom.json"
    p.write_text(json.dumps(custom_archive), encoding="utf-8")

    sim = run_historical_simulation(
        archive_path=p,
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
        ),
    )
    assert sim["weather_summary"]["total_archive_days"] == 3
    assert sim["weather_summary"]["evaluated_days"] == 2
    assert sim["weather_summary"]["hargreaves_fallback_days"] == 1
    assert sim["weather_summary"]["missing_weather_days"] == 1
    assert sim["daily_timeline"][1]["et0_origin"] == "hargreaves_fallback"
    assert sim["daily_timeline"][1]["et0_mm_per_day"] > 5.0
    assert sim["daily_timeline"][2]["et0_origin"] == "missing_excluded"
    assert sim["daily_timeline"][2]["policies"]["fixed_baseline"]["status"] == "missing_weather"
    assert sim["daily_timeline"][2]["policies"]["crop_only"]["daily_liters"] is None


def test_historical_policy_comparison_annual_seasonal_consistency_and_phase_b_equivalence():
    cfg = HistoricalSimulationConfig(
        area_m2=1000.0,
        tree_count=50,
        kc=0.9,
        efficiency_percent=85.0,
        baseline_daily_liters=8000.0,
        ecw_ds_m=2.5,
        irrigation_method=IrrigationMethod.drip,
        mc_samples=400,
        seed=42,
        min_satisfaction_fraction=0.85,
        max_water_failure_fraction=0.05,
    )
    sim = run_historical_simulation(config=cfg)
    assert sim["weather_summary"]["evaluated_days"] == 365
    assert sim["weather_summary"]["missing_weather_days"] == 0

    pol = sim["policies"]
    s0 = pol["fixed_baseline"]
    s1 = pol["crop_only"]
    rob = pol["uncertainty_aware"]

    # Exact fixed baseline accounting: 8,000 L/day * 365 days = 2,920,000 L = 2,920 m3
    assert s0["annual_volume_l"] == pytest.approx(2_920_000.0, rel=1e-9)
    assert s0["annual_volume_m3"] == pytest.approx(2920.0, rel=1e-9)
    assert s0["per_palm_annual_m3"] == pytest.approx(58.4, rel=1e-9)
    # Peak Al Dhafra summer ET0 exceeds 8000*0.85 / (0.9*1000) = 7.556 mm/day -> S0 must fail water demand in summer!
    assert s0["water_demand_failure_days"] > 100
    assert s0["salinity_exceedance_days"] >= s0["water_demand_failure_days"]

    # Crop-only (S1) meets daily water demand (0 water failures) but has LF=0 -> 365 salinity exceedances with ECw=2.5!
    assert s1["water_demand_failure_days"] == 0
    assert s1["salinity_exceedance_days"] == 365
    assert s1["annual_volume_l"] > 0

    # Uncertainty-aware robust policy meets demand & steady-state target across all 365 days at ECw=2.5 dS/m
    assert rob["feasible_days"] == 365
    assert rob["infeasible_days"] == 0
    assert rob["annual_volume_l"] > s1["annual_volume_l"]  # Must apply more than crop-only to include leaching & uncertainty buffer
    assert rob["water_demand_failure_days"] == 0

    # Exact seasonal sum identity for all 3 policies
    for key in ("fixed_baseline", "crop_only", "uncertainty_aware"):
        seasons = pol[key]["seasonal"]
        assert set(seasons.keys()) == {"winter", "spring", "summer", "autumn"}
        assert sum(s["day_count"] for s in seasons.values()) == 365
        assert sum(s["volume_l"] for s in seasons.values()) == pytest.approx(pol[key]["annual_volume_l"], rel=1e-9)

    # Authentic Al Dhafra seasonality: Summer ET0 & crop-only volume strictly exceed Winter
    assert sim["weather_summary"]["seasonal"]["summer"]["mean_et0_mm"] > sim["weather_summary"]["seasonal"]["winter"]["mean_et0_mm"] * 2.0
    assert s1["seasonal"]["summer"]["mean_daily_liters"] > s1["seasonal"]["winter"]["mean_daily_liters"] * 2.0

    # Spot-check exact numerical equivalence with Phase B run_monte_carlo_uncertainty on 3 calendar days
    thresholds = load_thresholds()
    by_date = {row["date"]: row for row in sim["daily_timeline"]}
    for check_date in ("2025-01-15", "2025-04-15", "2025-07-15"):
        row = by_date[check_date]
        et0 = row["et0_mm_per_day"]
        net_l = max(0.0, et0 * cfg.kc - cfg.effective_rain_mm_per_day) * cfg.area_m2
        fp = {
            "area_m2": cfg.area_m2,
            "tree_count": cfg.tree_count,
            "net_demand_l": net_l,
            "irrigation_efficiency": cfg.efficiency_percent,
            "efficiency_percent": cfg.efficiency_percent,
            "baseline_daily_liters": cfg.baseline_daily_liters,
            "irrigation_method": cfg.irrigation_method,
        }
        cands = build_candidates(fp, et0, cfg.kc, cfg.effective_rain_mm_per_day, cfg.efficiency_percent, cfg.ecw_ds_m, thresholds)
        s0_c = next(c for c in cands if c.schedule_id == "S0")
        base_a = assess_baseline_schedule(s0_c, fp, [], cfg.ecw_ds_m, thresholds)
        comps = [compare_scenarios(s0_c, c, fp, [], cfg.ecw_ds_m, thresholds) for c in cands if c.schedule_id != "S0"]
        fr = evaluate_tradeoff_frontier(
            cfg.ecw_ds_m, net_l, cfg.efficiency_percent, cfg.area_m2, fp, [], thresholds,
            baseline_liters=s0_c.daily_liters, baseline_ece_ss=base_a["risk"].get("ece_projected_ds_m"),
        )
        sel = select_recommendations(comps, fr, base_a, net_l, cfg.efficiency_percent, cfg.ecw_ds_m, scenario_origin="synthetic_demonstration")
        fixed_mc = [{"option_id": c.schedule_id, "source": "candidate", "daily_liters": c.daily_liters} for c in cands if c.daily_liters > 0]
        fixed_mc.extend({"option_id": pt["option_id"], "source": "frontier", "daily_liters": pt["daily_liters"]} for pt in fr)
        direct_mc = run_monte_carlo_uncertainty(
            ecw=cfg.ecw_ds_m, et0_mm=et0, kc=cfg.kc, effective_rain_mm=cfg.effective_rain_mm_per_day,
            efficiency=cfg.efficiency_percent, area_m2=cfg.area_m2, method=cfg.irrigation_method,
            thresholds=thresholds, fixed_candidates=fixed_mc, deterministic_selection=sel,
            baseline_assessment=base_a, tree_count=cfg.tree_count, baseline_liters=cfg.baseline_daily_liters,
            config=UncertaintyConfig(
                n_samples=cfg.mc_samples,
                seed=cfg.seed,
                min_satisfaction_fraction=cfg.min_satisfaction_fraction,
                max_water_failure_fraction=cfg.max_water_failure_fraction,
            ),
        )
        direct_rob = direct_mc["min_water_robust_alternative"]
        hist_rob = row["policies"]["uncertainty_aware"]
        assert direct_rob is not None
        assert hist_rob["daily_liters"] == pytest.approx(direct_rob["daily_liters"], rel=1e-6)
        assert hist_rob["constraint_satisfaction_fraction"] == pytest.approx(direct_rob["constraint_satisfaction_fraction"], abs=1e-4)


def test_infeasible_days_handled_transparently_without_zero_irrigation_savings():
    # ECw = 10.0 dS/m: ECe_ss(10.0, 0.45) ≈ 8.11 > 4.0 dS/m -> operationally infeasible on ALL 365 days!
    cfg = HistoricalSimulationConfig(
        area_m2=1000.0,
        tree_count=50,
        kc=0.9,
        efficiency_percent=85.0,
        baseline_daily_liters=8000.0,
        ecw_ds_m=10.0,
        irrigation_method=IrrigationMethod.drip,
        mc_samples=200,
        seed=42,
    )
    sim = run_historical_simulation(config=cfg)
    rob = sim["policies"]["uncertainty_aware"]

    assert rob["feasible_days"] == 0
    assert rob["infeasible_days"] == 365
    assert rob["infeasible_days_never_counted_as_zero_savings"] is True
    # Must NOT treat withheld days as 0 L/day to manufacture fake 100% water savings!
    assert rob["annual_volume_l"] is None
    assert rob["water_difference_vs_baseline_l"] is None
    assert rob["water_difference_vs_baseline_pct"] is None
    assert rob["annual_volume_with_baseline_fallback_l"] == pytest.approx(2_920_000.0, rel=1e-9)

    sample_day = sim["daily_timeline"][180]["policies"]["uncertainty_aware"]
    assert sample_day["status"] == "withheld_infeasible"
    assert sample_day["daily_liters"] is None
    assert sample_day["specialist_review_required"] is True


def test_guardrails_provenance_separation_and_bit_for_bit_reproducibility():
    cfg = HistoricalSimulationConfig(
        area_m2=1000.0,
        tree_count=50,
        kc=0.9,
        efficiency_percent=85.0,
        baseline_daily_liters=8000.0,
        ecw_ds_m=2.5,
        irrigation_method=IrrigationMethod.drip,
        farm_parameters_origin="measured",
        drainage_evidence_confirmed=False,
        has_recent_lab_ece=False,
        mc_samples=250,
        seed=77,
    )
    sim1 = run_historical_simulation(config=cfg)
    sim2 = run_historical_simulation(config=cfg)
    assert sim1 == sim2  # Bit-for-bit reproducible

    # Scientific disclosures & guardrails
    disc = sim1["disclosures"]
    assert disc["steady_state_not_transient_trajectory"] is True
    assert "transient" in disc["steady_state_disclaimer"].lower()
    assert "drainage" in disc["drainage_and_salt_fate_limitation"].lower()
    assert "not empirically validated" in disc["uncertainty_disclaimer"].lower()

    # Provenance separation (weather reanalysis vs. farm parameters vs. modeled outcomes)
    prov = sim1["provenance"]
    assert prov["weather_data"]["origin"] == "weather_model_reanalysis"
    assert prov["farm_parameters"]["origin"] == "measured"
    assert prov["modeled_outcomes"]["origin"] == "calculated_modeled_screening"

    # Real-farm specialist review gate preserved when drainage or recent lab ECe is missing
    gov = sim1["governance"]
    assert gov["specialist_review_required"] is True
    assert gov["actionable"] is False
    assert "missing_recent_soil_ece" in gov["blocking_reasons"]
    assert "missing_drainage_evidence" in gov["blocking_reasons"]


def test_historical_fastapi_endpoints_and_visual_farm_timeline_contract():
    with tempfile.TemporaryDirectory() as tmp:
        orig_db = os.environ.get("OASISGUARD_DATABASE_PATH")
        os.environ["OASISGUARD_DATABASE_PATH"] = f"{tmp}/hist_api.db"
        get_settings.cache_clear()
        from app.main import create_app

        app = create_app()
        client = TestClient(app)
        try:
            # 1. GET /api/v1/historical/weather
            w_res = client.get("/api/v1/historical/weather?limit=10")
            assert w_res.status_code == 200
            wb = w_res.json()
            assert wb["archive_id"] == "al_dhafra_liwa_2025"
            assert wb["day_count"] == 365
            assert len(wb["days"]) == 10
            assert "CC BY 4.0" in wb["attribution"]
            assert wb["data_origin"] == "weather_model_reanalysis"

            # 2. POST /api/v1/historical/simulate (structured payload for future visual farm)
            s_res = client.post(
                "/api/v1/historical/simulate",
                json={
                    "area_m2": 1000.0,
                    "tree_count": 50,
                    "kc": 0.9,
                    "efficiency_percent": 85.0,
                    "baseline_daily_liters": 8000.0,
                    "ecw_ds_m": 2.5,
                    "irrigation_method": "drip",
                    "farm_parameters_origin": "synthetic_demonstration",
                    "mc_samples": 200,
                    "seed": 42,
                    "include_daily_timeline": True,
                    "include_visual_farm_frames": True,
                },
            )
            assert s_res.status_code == 200
            sb = s_res.json()
            assert sb["weather_summary"]["evaluated_days"] == 365
            assert sb["disclosures"]["steady_state_not_transient_trajectory"] is True
            assert len(sb["daily_timeline"]) == 365
            vf_frames = sb["visual_farm_frames"]
            assert len(vf_frames) == 365
            frame0 = vf_frames[0]
            assert frame0["conceptual_illustration"] is True
            assert frame0["dynamic_soil_simulation"] is False
            assert len(frame0["baseline_root_zone_layers"]) == 4
            assert len(frame0["uncertainty_aware_root_zone_layers"]) == 4
        finally:
            app.state.repository.close()
            if orig_db is None:
                os.environ.pop("OASISGUARD_DATABASE_PATH", None)
            else:
                os.environ["OASISGUARD_DATABASE_PATH"] = orig_db
            get_settings.cache_clear()
