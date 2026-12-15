import math

from app.schemas import AnalysisRequest
from app.services import run_analysis


def _req(**overrides):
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


def test_unsafe_candidates_never_recommended_and_frontier_evaluated():
    """
    Normal conditions (ECw=2.5, drip, S0=8000):
    - S1 (LF=0) and S2 (drip LR=3.9%, ECe_ss=9.67) are unsafe (high risk) and must NOT be feasible.
    - Frontier evaluation identifies lower-salinity LF >= 15.5% options (~7,500+ L/day).
    - Because cutting water from 8000 L/day raises modeled ECe vs baseline, actionable rec is withheld.
    """
    res = run_analysis(_req())
    opt = res["v04_optimization"]
    feasible_ids = [x["option_id"] for x in opt["feasible_alternatives"]]
    assert "S1" not in feasible_ids
    assert "S2" not in feasible_ids
    assert any(fid.startswith("Frontier") for fid in feasible_ids)
    assert opt["recommendation_status"] == "feasible_requires_review"
    assert opt["recommended_candidate_id"] is None
    assert opt["best_feasible_alternative"]["risk_level"] == "low"
    assert opt["best_feasible_alternative"]["expert_review_required"] is True


def test_high_salinity_withholds_all_recommendations_and_frontier():
    res = run_analysis(_req(salinity={"kind": "ecw", "value_ds_m": 10.0, "origin": "synthetic_demonstration"}))
    opt = res["v04_optimization"]
    assert opt["feasible_alternatives"] == []
    assert opt["best_feasible_alternative"] is None
    assert opt["actionable_recommendation"] is None
    assert opt["recommended_candidate_id"] is None
    assert opt["recommendation_status"] == "none_feasible"


def test_actionable_frontier_recommendation_when_baseline_under_irrigated():
    """
    When baseline (S0=6000 L/day) under-irrigates (high risk, zero drainage) and ECw=1.2 with drip:
    - S1 (6353 L/day) and S2 (6474 L/day) are both high risk under 40-30-20-10 screening.
    - v0.8 Phase A update: S2_target (exact numerical inversion for ECe_ss < 4.0 dS/m, LF ≈ 4.84%,
      ~6676 L/day) is strictly lower volume and more exact than the coarse 20-point grid
      Frontier (LF=5%, ~6687 L/day), while Frontier options also remain feasible.
    """
    res = run_analysis(
        _req(
            reported_irrigation_l_per_day=6000.0,
            salinity={"kind": "ecw", "value_ds_m": 1.2, "origin": "synthetic_demonstration"},
        )
    )
    opt = res["v04_optimization"]
    assert opt["baseline_assessment"]["risk"]["level"] == "high"
    assert opt["recommendation_status"] == "actionable"
    assert opt["recommended_candidate_id"] == "S2_target"
    assert any(x["option_id"].startswith("Frontier") for x in opt["feasible_alternatives"])
    assert opt["actionable_recommendation"]["risk_level"] == "low"
    assert opt["actionable_recommendation"]["expert_review_required"] is False
    assert opt["actionable_recommendation"]["daily_liters"] > 6352.9


def test_baseline_modeled_salinity_and_assumptions():
    # Sufficient inputs: S0 = 8000 L/d, eff = 85% -> infiltrated = 6800, net = 5400 -> LF = 1400/6800 = 0.20588
    res = run_analysis(_req())
    b = res["v04_optimization"]["baseline_assessment"]
    assert b["sufficient_inputs"] is True
    assert math.isclose(b["risk"]["lf"], 1400.0 / 6800.0, rel_tol=1e-6)
    assert 3.0 < b["risk"]["ece_projected_ds_m"] < 3.6
    assert b["risk"]["level"] == "low"
    assert len(b["assumptions"]) >= 2

    # Insufficient inputs when ECw is missing (e.g., bulk_sensor)
    res_bulk = run_analysis(
        _req(salinity={"kind": "bulk_sensor", "value_ds_m": 3.5, "origin": "synthetic_demonstration"})
    )
    b_bulk = res_bulk["v04_optimization"]["baseline_assessment"]
    assert b_bulk["sufficient_inputs"] is False
    assert b_bulk["risk"]["ece_projected_ds_m"] is None
    assert res_bulk["v04_optimization"]["recommendation_status"] == "none_feasible"
    assert res_bulk["v04_optimization"]["recommended_candidate_id"] is None


def test_zero_crop_demand_withholds_recommendation():
    # Effective rain >= ETc -> net crop demand = 0 -> no irrigation/leaching option recommended
    res = run_analysis(_req(effective_rain_mm_per_day=10.0))
    opt = res["v04_optimization"]
    assert opt["feasible_alternatives"] == []
    assert opt["recommended_candidate_id"] is None
    assert opt["recommendation_status"] == "none_feasible"
