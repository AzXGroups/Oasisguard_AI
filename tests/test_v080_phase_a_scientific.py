"""Independent numerical benchmarks, boundary cases, provenance, and safety tests for v0.8 Phase A."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import math

import pytest

from app.copilot import apply_response_guardrails, build_grounded_context
from app.schemas import AnalysisRequest
from app.services import run_analysis
from oasisguard.agronomy.leaching import (
    LOCALIZED_DRIP_LIMITATION,
    build_yield_potential_comparisons,
    fao29_concentration_factor,
    invert_steady_state_ece,
    leaching_requirement,
    maas_hoffman_relative_yield_potential,
    reference_leaching_comparison,
    steady_state_ece,
)
from oasisguard.agronomy.salinity_rules import assess_salt_risk, resolve_application_efficiency
from oasisguard.config import load_thresholds
from oasisguard.decision.frontier import evaluate_tradeoff_frontier
from oasisguard.decision.report import build_report, render_report
from oasisguard.decision.scenarios import build_candidates
from oasisguard.models import ECType, IrrigationMethod, ProvenanceTag, SalinityReading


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


def test_benchmark_ecw_6_drip_s2_yields_12_84_ds_m():
    """
    Independent mathematical cross-check:
      ECw = 6.0 dS/m, drip high-frequency LR = 6 / (2 * 32) = 0.09375.
      40-30-20-10 ratios at u in {0, 0.4, 0.7, 0.9, 1.0}:
        1.0, 1/0.6375, 1/0.365625, 1/0.184375, 1/0.09375
      Mean / 2 = 2.139400289... -> ECe_ss = 6 * X = 12.8364017... ≈ 12.84 dS/m.
    """
    th = load_thresholds()
    lr_drip = leaching_requirement(6.0, IrrigationMethod.drip, th)
    assert math.isclose(lr_drip, 6.0 / 64.0, rel_tol=1e-12)

    manual_ratios = [1.0 / (1.0 - u * (1.0 - lr_drip)) for u in (0.0, 0.4, 0.7, 0.9, 1.0)]
    manual_x = (sum(manual_ratios) / 5.0) / 2.0
    manual_ece = 6.0 * manual_x

    assert math.isclose(fao29_concentration_factor(lr_drip), manual_x, rel_tol=1e-12)
    ece_ss = steady_state_ece(6.0, lr_drip)
    assert ece_ss is not None
    assert math.isclose(ece_ss, manual_ece, rel_tol=1e-12)
    assert abs(ece_ss - 12.84) < 0.01

    # End-to-end through run_analysis: S2 (drip) must match ~12.84 dS/m and reference comparison preserves both formulas
    res = run_analysis(_req(salinity={"kind": "ecw", "value_ds_m": 6.0, "origin": "synthetic_demonstration"}))
    opt = res["v04_optimization"]
    s2_comp = next(c for c in opt["comparisons"] if c["candidate_id"] == "S2")
    assert abs(s2_comp["risk"]["ece_projected_ds_m"] - 12.84) < 0.01
    assert s2_comp["risk"]["level"] == "high"

    ref = opt["reference_leaching"]
    assert math.isclose(ref["conventional_fao29"]["lr"], 6.0 / 14.0, rel_tol=1e-9)
    assert math.isclose(ref["high_frequency_fao29"]["lr"], 6.0 / 64.0, rel_tol=1e-9)
    assert abs(ref["high_frequency_fao29"]["modeled_ece_ss_ds_m"] - 12.84) < 0.01
    assert "40-30-20-10" in ref["localized_drip_limitation"]
    assert any("40-30-20-10" in lim and "drip" in lim.lower() for lim in res["limitations"])


def test_target_inversion_respects_lr_operational_limits_and_infeasibility():
    th = load_thresholds()

    # 1. Feasible inversion for ECw = 2.5, target = 4.0 (strict_below)
    inv_25 = invert_steady_state_ece(2.5, 4.0, min_lf=0.01, max_lf=0.45, min_required_lr=2.5 / 64.0, strict_below=True)
    assert inv_25["feasible"] is True
    assert inv_25["lf_bound_applied"] == "inversion"
    assert 0.14 < inv_25["lf_required"] < 0.16
    assert inv_25["modeled_ece_ss_ds_m"] < 4.0
    assert abs(inv_25["modeled_ece_ss_ds_m"] - 4.0) < 1e-4

    # 2. Respects min_required_lr when LR exceeds the inverted LF (flood_basin ECw=2.0 -> LR=2/18=0.1111)
    lr_conv = leaching_requirement(2.0, IrrigationMethod.flood_basin, th)
    inv_clamped = invert_steady_state_ece(2.0, 4.0, min_lf=0.01, max_lf=0.45, min_required_lr=lr_conv, strict_below=True)
    assert inv_clamped["feasible"] is True
    assert inv_clamped["lf_required"] >= lr_conv - 1e-12
    assert inv_clamped["modeled_ece_ss_ds_m"] <= 4.0

    # 3. Infeasible when ECw = 6.0 dS/m and target = 4.0 dS/m within max_lf = 0.45 (ECe(6, 0.45) ≈ 4.87 > 4.0)
    inv_6 = invert_steady_state_ece(6.0, 4.0, min_lf=0.01, max_lf=0.45, min_required_lr=6.0 / 64.0, strict_below=True)
    assert inv_6["feasible"] is False
    assert inv_6["lf_required"] is None
    assert inv_6["infeasibility_reason"] == "target_infeasible_within_operational_lf_cap"
    assert inv_6["ece_at_max_lf_ds_m"] > 4.0

    # 4. Infeasible when min_required_lr itself exceeds max_operational_lf
    inv_lr_cap = invert_steady_state_ece(4.0, 10.0, min_lf=0.01, max_lf=0.45, min_required_lr=0.50)
    assert inv_lr_cap["feasible"] is False
    assert inv_lr_cap["infeasibility_reason"] == "lr_exceeds_operational_lf_cap"

    # 5. Boundary: ECw = 0.0 succeeds at lower bound; invalid args raise ValueError
    inv_zero = invert_steady_state_ece(0.0, 4.0, min_lf=0.01, max_lf=0.45)
    assert inv_zero["feasible"] is True
    assert inv_zero["lf_required"] == 0.01
    assert inv_zero["modeled_ece_ss_ds_m"] == 0.0
    with pytest.raises(ValueError):
        invert_steady_state_ece(-1.0, 4.0)
    with pytest.raises(ValueError):
        invert_steady_state_ece(2.0, 0.0)

    # 6. End-to-end: S2_target is absent when ECw=6.0 (infeasible for ECe <= 4.0 within LF <= 0.45)
    res_6 = run_analysis(_req(salinity={"kind": "ecw", "value_ds_m": 6.0, "origin": "synthetic_demonstration"}))
    cand_ids = [c["schedule_id"] for c in res_6["v04_optimization"]["candidates"]]
    assert "S2_target" not in cand_ids
    assert res_6["v04_optimization"]["target_inversion"]["feasible"] is False


def test_maas_hoffman_yield_potential_comparisons_keep_exploratory_targets_review_only():
    th = load_thresholds()

    # Exact Maas-Hoffman piecewise-linear checks: a = 4.0, b = 3.6 %/(dS/m)
    assert maas_hoffman_relative_yield_potential(2.5, th) == 100.0
    assert maas_hoffman_relative_yield_potential(4.0, th) == 100.0
    assert math.isclose(maas_hoffman_relative_yield_potential(6.8, th), 89.92, abs_tol=1e-6)
    assert math.isclose(maas_hoffman_relative_yield_potential(10.9, th), 75.16, abs_tol=1e-6)
    assert math.isclose(maas_hoffman_relative_yield_potential(17.9, th), 49.96, abs_tol=1e-6)
    assert maas_hoffman_relative_yield_potential(32.0, th) == 0.0

    # High salinity (ECw = 10.0 dS/m): 4.0 & 6.8 infeasible within LF <= 0.45, 10.9 is invertible
    # YET conservative default target (4.0) must hold -> recommendation_status stays 'none_feasible'!
    res_high = run_analysis(_req(salinity={"kind": "ecw", "value_ds_m": 10.0, "origin": "synthetic_demonstration"}))
    opt = res_high["v04_optimization"]
    yps = opt["yield_potential_comparisons"]
    assert [y["target_ece_ds_m"] for y in yps] == [4.0, 6.8, 10.9]

    tier_100, tier_90, tier_75 = yps
    assert tier_100["is_default_target"] is True
    assert tier_100["exploratory_only"] is False
    assert tier_100["feasible"] is False

    assert tier_90["is_default_target"] is False
    assert tier_90["exploratory_only"] is True
    assert tier_90["expert_review_required"] is True
    assert tier_90["actionable"] is False

    assert tier_75["is_default_target"] is False
    assert tier_75["exploratory_only"] is True
    assert tier_75["feasible"] is True
    assert tier_75["expert_review_required"] is True
    assert tier_75["actionable"] is False
    assert "not an actual crop yield forecast" in tier_75["disclaimer"].lower()

    # Exploratory 10.9 dS/m feasibility MUST NOT relax recommendation gating!
    assert opt["recommendation_status"] == "none_feasible"
    assert opt["recommended_candidate_id"] is None
    assert opt["feasible_alternatives"] == []


def test_efficiency_parameter_consistency_across_modules():
    th = load_thresholds()
    assert resolve_application_efficiency({}, th) == 80.0
    assert resolve_application_efficiency({"efficiency_percent": 90.0}, th) == 90.0
    assert resolve_application_efficiency({"preferred_efficiency_percent": 88.0}, th) == 88.0
    assert resolve_application_efficiency({"irrigation_efficiency": 85.0, "efficiency_percent": 75.0}, th) == 85.0
    assert resolve_application_efficiency({"irrigation_efficiency": 85.0}, th, explicit_efficiency=92.0) == 92.0

    # Previously, frontier computed vol at efficiency=90% while assess_salt_risk fell back to 80% if profile lacked key!
    pts = evaluate_tradeoff_frontier(
        ecw=2.5,
        etc_l=5400.0,
        efficiency=90.0,
        area_m2=1000.0,
        farm_profile={"tree_count": 50},  # intentionally omits irrigation_efficiency
        readings=[],
        thresholds=th,
        lf_range=[0.20],
    )
    assert len(pts) == 1
    pt = pts[0]
    expected_vol = 5400.0 / (0.90 * 0.80)
    assert math.isclose(pt["daily_liters"], expected_vol, rel_tol=1e-9)
    # If assess_salt_risk had mistakenly used 80%, infiltrated would be 6000 < 6750 and LF would be ~0.10 instead of 0.20!
    assert math.isclose(pt["modeled_ece_ss"], steady_state_ece(2.5, 0.20), rel_tol=1e-6)
    assert pt["risk_level"] == "low"


def test_insufficient_evidence_and_actual_timestamp_handling():
    th = load_thresholds()
    now = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)

    # 1. Bug fix: ECw + recent low ECe + missing water balance (applied_l=None) MUST be insufficient_evidence, NEVER low!
    recent_low_ece = [
        SalinityReading(
            reading_id="e1",
            farm_id="f1",
            timestamp=now - timedelta(days=2),
            ec_value_ds_m=2.0,
            ec_type=ECType.ECe,
            provenance=ProvenanceTag.measured_lab,
        )
    ]
    res_no_wb = assess_salt_risk({"irrigation_efficiency": 85.0}, recent_low_ece, 2.0, None, None, th, now=now)
    assert res_no_wb.level == "insufficient_evidence"
    assert res_no_wb.expert_review_required is True
    assert "missing_water_balance" in res_no_wb.missing_evidence

    # 2. Recent moderate ECe (5.2 dS/m) without ECw preserves moderate stress warning AND requires expert review
    recent_mod_ece = [
        SalinityReading(
            reading_id="e_mod",
            farm_id="f1",
            timestamp=now - timedelta(days=2),
            ec_value_ds_m=5.2,
            ec_type=ECType.ECe,
            provenance=ProvenanceTag.measured_lab,
        )
    ]
    res_mod = assess_salt_risk({"irrigation_efficiency": 85.0}, recent_mod_ece, None, 8000.0, 5400.0, th, now=now)
    assert res_mod.level == "moderate"
    assert res_mod.expert_review_required is True
    assert "missing_ecw" in res_mod.missing_evidence

    # 3. Undated ECe reading (timestamp=None) MUST NOT be treated as recent!
    undated_low_ece = [
        SalinityReading(
            reading_id="e_nodate",
            farm_id="f1",
            timestamp=None,
            ec_value_ds_m=2.2,
            ec_type=ECType.ECe,
            provenance=ProvenanceTag.measured_lab,
        )
    ]
    res_undated = assess_salt_risk({"irrigation_efficiency": 85.0}, undated_low_ece, None, 8000.0, 5400.0, th, now=now)
    assert res_undated.level == "insufficient_evidence"
    assert res_undated.expert_review_required is True
    assert "missing_ece_timestamp" in res_undated.missing_evidence

    # 4. Undated HIGH ECe (8.5 >= 6.8) still triggers high risk + expert review while flagging missing timestamp
    undated_high_ece = [
        SalinityReading(
            reading_id="e_nodate_hi",
            farm_id="f1",
            timestamp=None,
            ec_value_ds_m=8.5,
            ec_type=ECType.ECe,
            provenance=ProvenanceTag.measured_lab,
        )
    ]
    res_undated_hi = assess_salt_risk({"irrigation_efficiency": 85.0}, undated_high_ece, None, 8000.0, 5400.0, th, now=now)
    assert res_undated_hi.level == "high"
    assert res_undated_hi.expert_review_required is True
    assert "missing_ece_timestamp" in res_undated_hi.missing_evidence

    # 5. Service layer NEVER fabricates datetime.now() when measured_at is omitted, and respects actual dates
    res_api_nodate = run_analysis(
        _req(
            salinity={
                "kind": "ece",
                "value_ds_m": 3.0,
                "origin": "measured",
                "ece_alert_ds_m": 5.0,
            }
        )
    )
    assert res_api_nodate["salinity"]["measured_at"] is None
    assert res_api_nodate["salinity"]["timestamp_status"] == "missing"
    assert "missing_ece_timestamp" in res_api_nodate["v04_optimization"]["baseline_assessment"]["risk"]["missing_evidence"]

    old_ts = (datetime.now(timezone.utc) - timedelta(days=60)).isoformat()
    res_api_stale = run_analysis(
        _req(
            salinity={
                "kind": "ece",
                "value_ds_m": 3.0,
                "origin": "measured",
                "measured_at": old_ts,
                "ece_alert_ds_m": 5.0,
            }
        )
    )
    assert res_api_stale["salinity"]["timestamp_status"] == "stale"
    assert "stale_ece_readings" in res_api_stale["v04_optimization"]["baseline_assessment"]["risk"]["missing_evidence"]

    recent_ts = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    res_api_recent = run_analysis(
        _req(
            salinity={
                "kind": "ece",
                "value_ds_m": 5.2,
                "origin": "measured",
                "measured_at": recent_ts,
                "ece_alert_ds_m": 5.0,
            }
        )
    )
    assert res_api_recent["salinity"]["timestamp_status"] == "recent"
    assert res_api_recent["v04_optimization"]["baseline_assessment"]["risk"]["level"] == "moderate"


def test_rainfall_provenance_and_reproducible_report_and_unit_checks():
    req = _req(effective_rain_mm_per_day=2.5, rain_origin="measured")
    res = run_analysis(req)
    rain_prov = res["input_provenance"]["rainfall"]
    assert rain_prov["rain_origin"] == "measured"
    assert rain_prov["effective_rain_mm_per_day"] == 2.5
    assert rain_prov["below_screening_threshold"] is True
    assert rain_prov["weather_model_precip_auto_subtracted"] is False

    # Unit check: 1 mm * 1 m2 = 1 L; ETc = 6 * 0.9 = 5.4 mm; net = 5.4 - 2.5 = 2.9 mm; gross = 2.9 / 0.85 * 1000
    expected_gross = (2.9 / 0.85) * 1000.0
    assert math.isclose(res["crop"]["gross_volume_l_per_day"], expected_gross, rel_tol=1e-9)

    # Reproducibility: identical inputs yield identical SHA-256 hash and report content
    req_dict = req.model_dump(mode="json")
    profile = {"name": "Test Block", "origin": "measured"}
    b1 = build_report(profile, res, req_dict, lang="en")
    b2 = build_report(profile, res, req_dict, lang="en")
    assert b1.input_hash == b2.input_hash
    md_text = render_report(b1, "md", lang="en").decode("utf-8")
    assert "Maas-Hoffman" in md_text
    assert "Exploratory (review-only)" in md_text
    json_obj = json.loads(render_report(b1, "json", lang="en").decode("utf-8"))
    assert json_obj["input_provenance"]["rainfall"]["rain_origin"] == "measured"


def test_copilot_grounded_context_and_yield_forecast_guardrails():
    req = _req(salinity={"kind": "ecw", "value_ds_m": 6.0, "origin": "synthetic_demonstration"})
    res = run_analysis(req)
    ctx = build_grounded_context(req.model_dump(mode="json"), res)

    assert ctx["reference_leaching"] is not None
    assert ctx["target_inversion"]["feasible"] is False
    assert len(ctx["yield_potential_comparisons"]) == 3
    assert "40-30-20-10" in ctx["localized_drip_limitation"]
    assert "rainfall" in ctx["input_provenance"]

    # Guardrail catches yield-forecast overclaim in English & Arabic
    guarded_en, flags_en = apply_response_guardrails(
        "This schedule provides an actual crop yield forecast of 90%.",
        ctx,
        lang="en",
    )
    assert "banned_overclaim_detected" in flags_en
    assert "Scientific Guardrail Notice" in guarded_en

    guarded_ar, flags_ar = apply_response_guardrails(
        "هذا الجدول يعطي توقع إنتاج فعلي بنسبة 90%.",
        ctx,
        lang="ar",
    )
    assert "banned_overclaim_detected" in flags_ar
    assert "تنبيه الضوابط العلمية" in guarded_ar


def test_real_farm_cannot_be_actionable_without_recent_ece_and_drainage_evidence():
    """
    Critical scientific guardrail:
    - Under identical hydraulic inputs (under-irrigated baseline S0=6000, ECw=1.2, drip),
      a synthetic demonstration run is labeled `synthetic_demonstration` with a demo screening status.
    - A real-farm run (`scenario_origin='measured'`) missing recent soil ECe or drainage evidence
      MUST NEVER be classified as `actionable`.
    """
    demo_res = run_analysis(
        _req(
            scenario_origin="synthetic_demonstration",
            reported_irrigation_l_per_day=6000.0,
            reported_irrigation_origin="synthetic_demonstration",
            salinity={"kind": "ecw", "value_ds_m": 1.2, "origin": "synthetic_demonstration"},
        )
    )
    demo_opt = demo_res["v04_optimization"]
    assert demo_opt["advisory_context"] == "synthetic_demonstration"
    assert demo_opt["is_synthetic_demo"] is True
    assert demo_opt["demo_status_note"] is not None
    assert demo_opt["recommendation_status"] == "actionable"

    # Real-farm run missing recent soil ECe and drainage evidence -> MUST NOT be actionable
    real_res = run_analysis(
        _req(
            scenario_origin="measured",
            reported_irrigation_l_per_day=6000.0,
            reported_irrigation_origin="measured",
            salinity={"kind": "ecw", "value_ds_m": 1.2, "origin": "measured"},
            drainage_evidence_confirmed=False,
        )
    )
    real_opt = real_res["v04_optimization"]
    assert real_opt["advisory_context"] == "real_farm_advisory"
    assert real_opt["is_synthetic_demo"] is False
    assert real_opt["recommendation_status"] == "feasible_requires_review"
    assert real_opt["recommended_candidate_id"] is None
    assert real_opt["actionable_recommendation"] is None
    assert "missing_recent_soil_ece" in real_opt["missing_real_farm_evidence"]
    assert "missing_drainage_evidence" in real_opt["missing_real_farm_evidence"]
    assert all(alt["actionable"] is False and alt["expert_review_required"] is True for alt in real_opt["feasible_alternatives"])

    # Even with drainage confirmed, missing recent soil ECe STILL blocks actionable status
    real_drain_only = run_analysis(
        _req(
            scenario_origin="measured",
            reported_irrigation_l_per_day=6000.0,
            reported_irrigation_origin="measured",
            salinity={"kind": "ecw", "value_ds_m": 1.2, "origin": "measured"},
            drainage_evidence_confirmed=True,
        )
    )
    assert real_drain_only["v04_optimization"]["recommendation_status"] == "feasible_requires_review"
    assert real_drain_only["v04_optimization"]["recommended_candidate_id"] is None
    assert real_drain_only["v04_optimization"]["missing_real_farm_evidence"] == ["missing_recent_soil_ece"]


def test_usability_helpers_explain_water_figures_low_salt_review_and_weather_en_ar():
    from oasisguard.ui_helpers import build_farmer_summary, format_weather_display_rows

    req = _req()
    res = run_analysis(req)
    req_dict = req.model_dump(mode="json")
    profile = {"name": "Normal conditions", "origin": "synthetic_demonstration"}

    for lang in ("en", "ar"):
        summary = build_farmer_summary(res, req_dict, profile, lang=lang)
        assert summary["show_why_review_low_salt"] is True
        assert summary["advisory_context"] == "synthetic_demonstration"
        assert summary["best_alternative_liters"] is not None
        assert "6.0" in summary["weather_summary"]
        rows = format_weather_display_rows(None, req_dict, lang=lang)
        assert len(rows) == 1
        assert "et0_fao_evapotranspiration_mm" not in rows[0]

