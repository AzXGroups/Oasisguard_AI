"""Compose irrigation demand and salinity screening for one scenario."""

from datetime import datetime, timezone

from app.domain.irrigation import (
    et0_sensitivity,
    leaching_fraction,
)
from app.domain.salinity import MeasurementKind, assess_salinity as legacy_assess_salinity
from app.schemas import AnalysisRequest
from oasisguard.config import load_thresholds
from oasisguard.decision.frontier import evaluate_tradeoff_frontier
from oasisguard.decision.scenarios import (
    assess_baseline_schedule,
    build_candidates,
    compare_scenarios,
    select_recommendations,
)
from oasisguard.models import ECType, ProvenanceTag, SalinityReading


def _round(value: float | None, digits: int) -> float | None:
    if value is None:
        return None
    return round(float(value), digits)


def _salinity_readings_from_request(request: AnalysisRequest) -> list[SalinityReading]:
    if not request.salinity:
        return []
    kind = request.salinity.kind
    prov = (
        ProvenanceTag.demo_synthetic
        if request.salinity.origin.value == "synthetic_demonstration"
        else ProvenanceTag.grower_manual
    )
    now = datetime.now(timezone.utc)
    if kind is MeasurementKind.ece:
        return [
            SalinityReading(
                reading_id="input-ece-1",
                farm_id=request.scenario_id or "active-farm",
                timestamp=now,
                ec_value_ds_m=request.salinity.value_ds_m,
                ec_type=ECType.ECe,
                provenance=prov,
                is_simulated=(prov == ProvenanceTag.demo_synthetic),
            )
        ]
    if kind is MeasurementKind.bulk_sensor:
        return [
            SalinityReading(
                reading_id="input-bulk-1",
                farm_id=request.scenario_id or "active-farm",
                timestamp=now,
                ec_value_ds_m=request.salinity.value_ds_m,
                ec_type=ECType.EC_bulk,
                provenance=prov,
                is_simulated=(prov == ProvenanceTag.demo_synthetic),
            )
        ]
    return []


def run_analysis(request: AnalysisRequest) -> dict:
    thresholds = load_thresholds()

    salinity_block = None
    if request.salinity:
        salinity_block = legacy_assess_salinity(
            kind=MeasurementKind(request.salinity.kind),
            value_ds_m=request.salinity.value_ds_m,
            ece_alert_ds_m=request.salinity.ece_alert_ds_m,
            ecw_alert_ds_m=request.salinity.ecw_alert_ds_m,
            previous_ece_ds_m=request.salinity.previous_ece_ds_m,
            caution_on_ece_increase=request.salinity.caution_on_ece_increase,
        )
        if salinity_block.get("trend_ds_m") is not None:
            salinity_block["trend_ds_m"] = round(salinity_block["trend_ds_m"], 2)

    net_demand_l = max(
        0.0,
        request.et0_mm_per_day * request.kc - request.effective_rain_mm_per_day,
    ) * request.area_m2

    farm_profile = {
        "area_m2": request.area_m2,
        "tree_count": request.tree_count,
        "net_demand_l": net_demand_l,
        "irrigation_efficiency": request.efficiency_percent,
        "baseline_daily_liters": request.reported_irrigation_l_per_day or 0.0,
        "irrigation_method": request.irrigation_method,
    }

    ecw_value = (
        request.salinity.value_ds_m
        if request.salinity and request.salinity.kind is MeasurementKind.ecw
        else (request.leaching.ecw_ds_m if request.leaching else None)
    )

    candidates = build_candidates(
        farm_profile,
        request.et0_mm_per_day,
        request.kc,
        request.effective_rain_mm_per_day,
        request.efficiency_percent,
        ecw_value,
        thresholds,
    )

    etc_val = request.et0_mm_per_day * request.kc
    net_val = max(0.0, etc_val - request.effective_rain_mm_per_day)
    gross_val = net_val / (request.efficiency_percent / 100.0)
    crop_volume_val = gross_val * request.area_m2

    s0 = next(c for c in candidates if c.schedule_id == "S0")
    readings = _salinity_readings_from_request(request)

    baseline_assessment = assess_baseline_schedule(
        s0,
        farm_profile,
        readings,
        ecw_value,
        thresholds,
    )

    comparisons_v04 = []
    for c in candidates:
        if c.schedule_id != "S0":
            comparisons_v04.append(
                compare_scenarios(
                    s0,
                    c,
                    farm_profile,
                    readings,
                    ecw_value,
                    thresholds,
                )
            )

    frontier_data = None
    if ecw_value is not None and farm_profile["net_demand_l"] > 0:
        etc_l = farm_profile["net_demand_l"]
        baseline_ece_ss = baseline_assessment["risk"].get("ece_projected_ds_m")
        frontier_data = evaluate_tradeoff_frontier(
            ecw_value,
            etc_l,
            request.efficiency_percent,
            request.area_m2,
            farm_profile,
            readings,
            thresholds,
            baseline_liters=s0.daily_liters,
            baseline_ece_ss=baseline_ece_ss,
        )

    selection = select_recommendations(
        comparisons_v04,
        frontier_data or [],
        baseline_assessment,
        net_demand_l,
        request.efficiency_percent,
        ecw_value,
    )

    s2 = next((c for c in candidates if c.schedule_id == "S2"), None)
    explicit_leach = None
    if request.leaching and net_val > 0:
        lr = leaching_fraction(
            request.leaching.ecw_ds_m,
            request.leaching.target_ece_ds_m,
            request.leaching.method,
        )
        explicit_leach = crop_volume_val / (1 - lr)

    saving_pct = None
    if s0.daily_liters > 0:
        saving_pct = round((s0.daily_liters - crop_volume_val) / s0.daily_liters * 100.0, 2)

    sensitivity_rows = et0_sensitivity(
        request.et0_mm_per_day,
        request.kc,
        request.effective_rain_mm_per_day,
        request.efficiency_percent,
        request.area_m2,
    )

    leaching_vol = explicit_leach if explicit_leach is not None else (s2.daily_liters if s2 else None)

    return {
        "v04_optimization": {
            "irrigation_method": request.irrigation_method.value,
            "baseline_assessment": baseline_assessment,
            "candidates": [c.model_dump() for c in candidates],
            "comparisons": [cmp.model_dump() for cmp in comparisons_v04],
            "frontier": frontier_data,
            "feasible_alternatives": selection["feasible_alternatives"],
            "best_feasible_alternative": selection["best_feasible_alternative"],
            "actionable_recommendation": selection["actionable_recommendation"],
            "recommendation_status": selection["recommendation_status"],
            "recommended_candidate_id": selection["recommended_candidate_id"],
            "warning": selection["warning"],
        },
        "crop": {
            "origin": "calculated",
            "gross_volume_l_per_day": crop_volume_val,
            "etc_mm_per_day": etc_val,
            "net_depth_mm_per_day": net_val,
        },
        "et0_sensitivity": sensitivity_rows,
        "leaching": {
            "applied": net_val > 0,
            "gross_volume_l": leaching_vol,
        }
        if (s2 or request.leaching) and net_val > 0
        else {"applied": False, "gross_volume_l": None},
        "salinity": salinity_block,
        "strategies": [
            {
                "strategy": "reported_application",
                "volume_l": request.reported_irrigation_l_per_day,
                "kind": "reported",
            },
            {
                "strategy": "crop_demand_only",
                "volume_l": crop_volume_val,
                "kind": "calculated",
            },
        ],
        "comparisons": [
            {
                "against": "crop_demand_only",
                "modeled_volume_l": crop_volume_val,
                "reported_minus_modeled_l": (
                    None
                    if request.reported_irrigation_l_per_day is None
                    else request.reported_irrigation_l_per_day - crop_volume_val
                ),
                "reported_minus_modeled_percent": saving_pct,
                "interpretation": "not verified water savings",
            }
        ],
        "soil_health_review": (
            "review required"
            if net_val > 0
            and leaching_vol is not None
            and (request.reported_irrigation_l_per_day or 0.0) < leaching_vol
            else None
        ),
        "limitations": [
            "Not verified water savings",
            "Screening-level steady-state soil salinity assumed (FAO-29 40-30-20-10 uptake profile).",
            "Actual root-zone drainage, soil heterogeneity, and yield impact remain unmeasured.",
        ],
    }
