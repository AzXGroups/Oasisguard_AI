"""Phase B tests: reproducible vectorized Monte Carlo uncertainty analysis, monotonicity, and guardrail preservation."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math

import numpy as np

from app.copilot import apply_response_guardrails, build_grounded_context
from app.schemas import AnalysisRequest
from app.services import run_analysis
from oasisguard.agronomy.leaching import steady_state_ece
from oasisguard.config import load_thresholds
from oasisguard.decision.report import build_report, render_report
from oasisguard.decision.uncertainty import (
    UncertaintyConfig,
    _vectorized_steady_state_ece,
    run_monte_carlo_uncertainty,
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


def test_monte_carlo_reproducibility_and_vectorized_scalar_equivalence():
    # 1. Bit-for-bit reproducibility for identical inputs and seed
    req = _req(uncertainty={"enabled": True, "n_samples": 1000, "seed": 42})
    r1 = run_analysis(req)["v04_optimization"]["monte_carlo_uncertainty"]
    r2 = run_analysis(req)["v04_optimization"]["monte_carlo_uncertainty"]
    assert r1 == r2
    assert r1["available"] is True
    assert r1["shared_sample_summary"]["n_samples"] == 1000
    assert r1["shared_sample_summary"]["seed"] == 42

    # 2. Vectorized steady-state ECe matches scalar steady_state_ece to machine precision
    ecw_arr = np.array([[2.5, 6.0, 10.0]])
    lf_arr = np.array([[0.09375, 0.20, 0.45]])
    vec = _vectorized_steady_state_ece(ecw_arr, lf_arr)
    for j in range(3):
        scalar = steady_state_ece(float(ecw_arr[0, j]), float(lf_arr[0, j]))
        assert math.isclose(float(vec[0, j]), scalar, rel_tol=1e-12)

    # 3. Zero-spread collapse reproduces deterministic feasibility exactly
    zero_spread = _req(
        uncertainty={
            "enabled": True,
            "n_samples": 200,
            "seed": 7,
            "ecw_rel_std": 0.0,
            "et0_rel_std": 0.0,
            "kc_half_width": 0.0,
            "eff_minus": 0.0,
            "eff_plus": 0.0,
        }
    )
    mc_zero = run_analysis(zero_spread)["v04_optimization"]["monte_carlo_uncertainty"]
    by_id = {c["option_id"]: c for c in mc_zero["candidates"]}
    assert by_id["S0"]["constraint_satisfaction_fraction"] == 1.0
    assert by_id["S1"]["constraint_satisfaction_fraction"] == 0.0
    assert by_id["S2"]["constraint_satisfaction_fraction"] == 0.0
    assert by_id["S2_target"]["constraint_satisfaction_fraction"] == 1.0


def test_shared_samples_yield_monotone_satisfaction_and_configurable_robust_selection():
    res_low_req = run_analysis(
        _req(uncertainty={"enabled": True, "n_samples": 1500, "seed": 42, "min_satisfaction_fraction": 0.70})
    )
    res_high_req = run_analysis(
        _req(uncertainty={"enabled": True, "n_samples": 1500, "seed": 42, "min_satisfaction_fraction": 0.90})
    )
    mc_low = res_low_req["v04_optimization"]["monte_carlo_uncertainty"]
    mc_high = res_high_req["v04_optimization"]["monte_carlo_uncertainty"]

    # Common Random Numbers monotonicity across sorted fixed frontier volumes
    frontier_rows = sorted(
        [c for c in mc_low["candidates"] if c["source"] == "frontier"],
        key=lambda r: r["daily_liters"],
    )
    for a, b in zip(frontier_rows, frontier_rows[1:]):
        assert b["constraint_satisfaction_fraction"] >= a["constraint_satisfaction_fraction"] - 1e-9
        assert b["water_demand_failure_fraction"] <= a["water_demand_failure_fraction"] + 1e-9
        assert b["salinity_exceedance_fraction"] <= a["salinity_exceedance_fraction"] + 1e-9

    # Raising minimum satisfaction target requires >= water volume
    rob_low = mc_low["min_water_robust_alternative"]
    rob_high = mc_high["min_water_robust_alternative"]
    assert rob_low is not None and rob_high is not None
    assert rob_high["daily_liters"] >= rob_low["daily_liters"]
    assert rob_high["constraint_satisfaction_fraction"] >= 0.90

    # Assumed distributions are explicitly documented as NOT field-calibrated
    assumptions = mc_high["distribution_assumptions"]
    assert len(assumptions) == 4
    assert all(a["field_calibrated"] is False for a in assumptions)
    assert "not empirically validated" in mc_high["probability_disclaimer"].lower()

    # High salinity (ECw=10.0) -> no fixed candidate meets ECe < 4.0 under uncertainty
    res_hi_salt = run_analysis(
        _req(salinity={"kind": "ecw", "value_ds_m": 10.0, "origin": "synthetic_demonstration"})
    )
    mc_salt = res_hi_salt["v04_optimization"]["monte_carlo_uncertainty"]
    assert mc_salt["modeled_robust_feasible"] is False
    assert mc_salt["min_water_robust_alternative"] is None
    assert mc_salt["specialist_review_required"] is True
    assert mc_salt["actionable"] is False


def test_monte_carlo_never_relaxes_specialist_review_or_missing_evidence_gates():
    # 1. Real farm missing soil ECe and drainage evidence, even with very low ECw=1.2 and high satisfaction (>=95%)
    res_real = run_analysis(
        _req(
            scenario_origin="measured",
            reported_irrigation_l_per_day=6000.0,
            reported_irrigation_origin="measured",
            salinity={"kind": "ecw", "value_ds_m": 1.2, "origin": "measured"},
            drainage_evidence_confirmed=False,
            uncertainty={"enabled": True, "n_samples": 1000, "seed": 42, "min_satisfaction_fraction": 0.90},
        )
    )
    mc_real = res_real["v04_optimization"]["monte_carlo_uncertainty"]
    assert mc_real["modeled_robust_feasible"] is True
    assert mc_real["min_water_robust_alternative"]["constraint_satisfaction_fraction"] >= 0.90
    # Guardrail preserved: modeled feasibility stays SEPARATE from actionable advice!
    assert mc_real["specialist_review_required"] is True
    assert mc_real["actionable"] is False
    assert mc_real["min_water_robust_alternative"]["actionable"] is False
    assert "missing_recent_soil_ece" in mc_real["blocking_reasons"]
    assert "missing_drainage_evidence" in mc_real["blocking_reasons"]

    # 2. Missing ECw (ECe-only or bulk sensor) -> uncertainty gracefully unavailable & review required
    res_no_ecw = run_analysis(
        _req(
            salinity={
                "kind": "ece",
                "value_ds_m": 7.5,
                "origin": "measured",
                "measured_at": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
                "ece_alert_ds_m": 5.0,
            }
        )
    )
    mc_no_ecw = res_no_ecw["v04_optimization"]["monte_carlo_uncertainty"]
    assert mc_no_ecw["available"] is False
    assert mc_no_ecw["specialist_review_required"] is True
    assert mc_no_ecw["actionable"] is False

    # 3. Direct engine test: elevated measured soil ECe (7.5 dS/m) blocks actionable status even with ECw=1.2 & 95% MC satisfaction
    th = load_thresholds()
    mc_elevated = run_monte_carlo_uncertainty(
        ecw=1.2,
        et0_mm=6.0,
        kc=0.9,
        effective_rain_mm=0.0,
        efficiency=85.0,
        area_m2=1000.0,
        method="drip",
        thresholds=th,
        fixed_candidates=[{"option_id": "Frontier (LF=25%)", "source": "frontier", "daily_liters": 9000.0}],
        deterministic_selection={"recommendation_status": "feasible_requires_review", "missing_real_farm_evidence": []},
        baseline_assessment={
            "risk": {
                "level": "high",
                "missing_evidence": [],
                "fired_rule_keys": [{"key": "rule_measured_ece_high", "params": {"ece": 7.5, "ece_90": 6.8}}],
            }
        },
        config=UncertaintyConfig(n_samples=500, seed=42, min_satisfaction_fraction=0.85),
    )
    assert mc_elevated["modeled_robust_feasible"] is True
    assert mc_elevated["specialist_review_required"] is True
    assert mc_elevated["actionable"] is False
    assert "elevated_measured_soil_ece" in mc_elevated["blocking_reasons"]


def test_phase_b_copilot_probability_guardrails_and_report_integration():
    req = _req()
    res = run_analysis(req)
    req_dict = req.model_dump(mode="json")

    ctx = build_grounded_context(req_dict, res)
    assert ctx["monte_carlo_uncertainty"]["available"] is True
    assert "not empirically validated" in ctx["monte_carlo_uncertainty"]["probability_disclaimer"].lower()

    guarded_en, flags_en = apply_response_guardrails(
        "This schedule has empirically validated probabilities of 92% safety.",
        ctx,
        lang="en",
    )
    assert "banned_overclaim_detected" in flags_en
    assert "Scientific Guardrail Notice" in guarded_en

    guarded_ar, flags_ar = apply_response_guardrails(
        "تظهر النتائج احتمالات حقلية معايرة ميدانياً بنسبة 92%.",
        ctx,
        lang="ar",
    )
    assert "banned_overclaim_detected" in flags_ar

    bundle = build_report({"name": "Demo Block", "origin": "synthetic_demonstration"}, res, req_dict, lang="en")
    md_out = render_report(bundle, "md", lang="en").decode("utf-8")
    assert "Monte Carlo Uncertainty Screening" in md_out
    assert "Not Empirical Probabilities" in md_out
