"""Phase 8 Regression Tests — Historical Optimization Parity, Cache Safety & Staging Hardening."""

from __future__ import annotations

from pathlib import Path
import time

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app
from oasisguard.config import load_thresholds
from oasisguard.decision.frontier import evaluate_tradeoff_frontier
from oasisguard.decision.historical_simulation import (
    HistoricalSimulationConfig,
    _run_historical_simulation_cached,
    run_historical_simulation,
)
from oasisguard.decision.scenarios import assess_baseline_schedule, build_candidates, compare_scenarios, select_recommendations
from oasisguard.decision.uncertainty import (
    UncertaintyConfig,
    evaluate_historical_day_mc_fast,
    run_monte_carlo_uncertainty,
)
from oasisguard.models import IrrigationMethod

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_phase8_fast_mc_exact_parity_with_full_phase_b_model():
    """Fast vectorized historical MC helper must match full Phase B run_monte_carlo_uncertainty identically."""
    thresholds = load_thresholds()
    ece_t = float(thresholds["ece_t"].value)
    ece_max = float(thresholds["ece_max"].value)
    mc_cfg = UncertaintyConfig(n_samples=400, seed=42, min_satisfaction_fraction=0.85)

    for et0_mm in (2.8, 6.0, 9.4):
        net_demand_l = et0_mm * 0.9 * 1000.0
        fp = {
            "area_m2": 1000.0,
            "tree_count": 50,
            "net_demand_l": net_demand_l,
            "irrigation_efficiency": 85.0,
            "efficiency_percent": 85.0,
            "baseline_daily_liters": 12000.0,
            "irrigation_method": IrrigationMethod.drip,
        }
        cands = build_candidates(fp, et0_mm, 0.9, 0.0, 85.0, 2.5, thresholds)
        s0_cand = next(c for c in cands if c.schedule_id == "S0")
        base_a = assess_baseline_schedule(s0_cand, fp, [], 2.5, thresholds)
        comps = [compare_scenarios(s0_cand, c, fp, [], 2.5, thresholds) for c in cands if c.schedule_id != "S0"]
        frontier = evaluate_tradeoff_frontier(
            2.5, net_demand_l, 85.0, 1000.0, fp, [], thresholds,
            baseline_liters=12000.0, baseline_ece_ss=base_a["risk"].get("ece_projected_ds_m"),
        )
        sel = select_recommendations(
            comps, frontier, base_a, net_demand_l, 85.0, 2.5,
            scenario_origin="synthetic_demonstration", has_recent_ece=False, drainage_evidence_confirmed=False,
        )
        fixed_mc = [{"option_id": c.schedule_id, "source": "candidate", "daily_liters": c.daily_liters} for c in cands if c.daily_liters > 0]
        fixed_mc.extend({"option_id": pt["option_id"], "source": "frontier", "daily_liters": pt["daily_liters"]} for pt in frontier)

        full_res = run_monte_carlo_uncertainty(
            ecw=2.5, et0_mm=et0_mm, kc=0.9, effective_rain_mm=0.0, efficiency=85.0, area_m2=1000.0,
            method=IrrigationMethod.drip, thresholds=thresholds, fixed_candidates=fixed_mc,
            deterministic_selection=sel, baseline_assessment=base_a, tree_count=50,
            baseline_liters=12000.0, config=mc_cfg,
        )
        fast_res = evaluate_historical_day_mc_fast(
            ecw=2.5, et0_mm=et0_mm, kc=0.9, effective_rain_mm=0.0, efficiency=85.0, area_m2=1000.0,
            method=IrrigationMethod.drip, ece_t=ece_t, ece_max=ece_max,
            fixed_candidates=fixed_mc, config=mc_cfg, need_rob_quantiles=True,
        )

        full_by_id = {c["option_id"]: c for c in full_res["candidates"]}
        assert fast_res["s0"]["constraint_satisfaction_fraction"] == full_by_id["S0"]["constraint_satisfaction_fraction"]
        assert fast_res["s1"]["constraint_satisfaction_fraction"] == full_by_id["S1"]["constraint_satisfaction_fraction"]
        assert fast_res["min_water_robust"]["option_id"] == full_res["min_water_robust_alternative"]["option_id"]
        assert abs(fast_res["min_water_robust"]["daily_liters"] - full_res["min_water_robust_alternative"]["daily_liters"]) < 1e-9
        assert fast_res["min_water_robust"]["ece_ss_p50_ds_m"] == full_res["min_water_robust_alternative"]["ece_ss_p50_ds_m"]
        assert fast_res["min_water_robust"]["ece_ss_p95_ds_m"] == full_res["min_water_robust_alternative"]["ece_ss_p95_ds_m"]


def test_phase8_historical_cold_speed_benchmark_parity_and_cache_isolation():
    """Cold 365-day simulation completes fast (<3s local) with exact benchmarks, and cache returns isolated copies."""
    _run_historical_simulation_cached.cache_clear()
    cfg = HistoricalSimulationConfig(baseline_daily_liters=12000.0, mc_samples=400, include_daily_timeline=False)

    t0 = time.perf_counter()
    cold = run_historical_simulation(config=cfg)
    cold_dt = time.perf_counter() - t0

    assert cold_dt < 3.0, f"Cold 365-day historical simulation too slow: {cold_dt:.2f}s"
    assert cold["policies"]["fixed_baseline"]["annual_volume_m3"] == 4380.0
    assert abs(cold["policies"]["crop_only"]["annual_volume_m3"] - 2690.036) < 0.01
    assert abs(cold["policies"]["uncertainty_aware"]["annual_volume_m3"] - 3744.373) < 0.01
    assert cold["policies"]["uncertainty_aware"]["water_difference_vs_baseline_pct"] == 14.51
    assert cold["governance"]["actionable"] is False

    # Mutate returned dict to prove deep-copy isolation protects the LRU cache
    cold["policies"]["fixed_baseline"]["annual_volume_m3"] = -999.0

    t1 = time.perf_counter()
    warm = run_historical_simulation(config=cfg)
    warm_dt = time.perf_counter() - t1

    assert warm_dt < 0.15, f"Cached historical simulation too slow: {warm_dt:.3f}s"
    assert warm["policies"]["fixed_baseline"]["annual_volume_m3"] == 4380.0


def test_phase8_async_historical_endpoint_and_staging_hardening_assets(tmp_path, monkeypatch):
    """Async /api/v1/historical/simulate endpoint works cleanly and staging startup forwards Render proxy headers."""
    monkeypatch.setenv("OASISGUARD_DATABASE_PATH", str(tmp_path / "phase8.db"))
    monkeypatch.setenv("OASISGUARD_PUBLIC_DEMO_MODE", "true")
    monkeypatch.setenv("OASISGUARD_INTERNAL_API_TOKEN", "phase8-token")
    monkeypatch.setenv("OASISGUARD_SESSION_SECRET", "phase8-secret")
    monkeypatch.setenv("RENDER_GIT_COMMIT", "86d58951804f2bca624ad02737548d296c18631f")
    get_settings.cache_clear()
    app = create_app()
    client = TestClient(app)
    health_body = client.get("/api/v1/health").json()
    meta_body = client.get("/api/v1/meta").json()
    assert health_body["git_commit"] == "86d5895"
    assert meta_body["git_commit"] == "86d5895"
    resp = client.post(
        "/api/v1/historical/simulate",
        json={
            "area_m2": 1000,
            "tree_count": 50,
            "kc": 0.9,
            "efficiency_percent": 85.0,
            "baseline_daily_liters": 12000.0,
            "ecw_ds_m": 2.5,
            "mc_samples": 400,
            "include_daily_timeline": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["weather_summary"]["is_complete_year"] is True
    assert body["governance"]["actionable"] is False
    assert abs(body["policies"]["uncertainty_aware"]["annual_volume_m3"] - 3744.373) < 0.01

    start_sh = (REPO_ROOT / "scripts" / "start_cloud.sh").read_text(encoding="utf-8")
    assert '--forwarded-allow-ips "*"' in start_sh

    app_js = (REPO_ROOT / "backend" / "app" / "static" / "app.js").read_text(encoding="utf-8")
    assert "function renderSafeMarkdown(" in app_js
    assert "analysisSeq" in app_js and "histSimSeq" in app_js
    assert (REPO_ROOT / "scripts" / "smoke_staging.py").exists()
    assert (REPO_ROOT / "docs" / "PHYSICAL_DEVICE_CHECKLIST.md").exists()
