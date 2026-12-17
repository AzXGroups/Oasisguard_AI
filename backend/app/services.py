"""Compose irrigation demand and salinity screening for one scenario."""

from datetime import datetime, timedelta, timezone

from app.domain.irrigation import (
    et0_sensitivity,
    leaching_fraction,
)
from app.domain.salinity import MeasurementKind, assess_salinity as legacy_assess_salinity
from app.schemas import AnalysisRequest, Origin
from oasisguard.agronomy.leaching import (
    LOCALIZED_DRIP_LIMITATION,
    YIELD_POTENTIAL_DISCLAIMER,
    build_yield_potential_comparisons,
    reference_leaching_comparison,
)
from oasisguard.config import load_thresholds
from oasisguard.decision.frontier import evaluate_tradeoff_frontier
from oasisguard.decision.scenarios import (
    assess_baseline_schedule,
    build_candidates,
    build_target_inversion_candidate,
    compare_scenarios,
    select_recommendations,
)
from oasisguard.decision.measurement_intelligence import run_measurement_intelligence
from oasisguard.decision.uncertainty import UncertaintyConfig, run_monte_carlo_uncertainty
from oasisguard.models import ECType, IrrigationMethod, ProvenanceTag, SalinityReading


def _round(value: float | None, digits: int) -> float | None:
    if value is None:
        return None
    return round(float(value), digits)


def _normalize_optional_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _salinity_timestamp_status(
    request: AnalysisRequest,
    recency_window_days: float,
    reference_now: datetime,
) -> str:
    if not request.salinity:
        return "not_applicable"
    ts = _normalize_optional_utc(request.salinity.measured_at)
    if ts is None:
        return "missing"
    if ts > reference_now + timedelta(minutes=5):
        return "future"
    if (reference_now - ts) <= timedelta(days=float(recency_window_days)):
        return "recent"
    return "stale"


def _salinity_readings_from_request(request: AnalysisRequest) -> list[SalinityReading]:
    if not request.salinity:
        return []
    kind = request.salinity.kind
    prov = (
        ProvenanceTag.demo_synthetic
        if request.salinity.origin.value in ("synthetic_demonstration", "simulated_telemetry")
        else ProvenanceTag.grower_manual
    )
    # Preserve actual measurement timestamp; NEVER fabricate datetime.now() for undated readings.
    actual_ts = _normalize_optional_utc(request.salinity.measured_at)
    if kind is MeasurementKind.ece:
        return [
            SalinityReading(
                reading_id="input-ece-1",
                farm_id=request.scenario_id or "active-farm",
                timestamp=actual_ts,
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
                timestamp=actual_ts,
                ec_value_ds_m=request.salinity.value_ds_m,
                ec_type=ECType.EC_bulk,
                provenance=prov,
                is_simulated=(prov == ProvenanceTag.demo_synthetic),
            )
        ]
    return []


def _build_rainfall_provenance(request: AnalysisRequest, thresholds: dict) -> dict:
    eff_rain = float(request.effective_rain_mm_per_day)
    rain_threshold = float(thresholds["effective_rain_threshold"].value)
    below_screening_threshold = 0.0 < eff_rain < rain_threshold

    if eff_rain == 0.0:
        note = (
            "No effective rainfall deducted (0.0 mm/day). Weather-model precipitation is never "
            "automatically treated as effective rainfall."
        )
    elif request.rain_origin is Origin.weather_model:
        note = (
            "Effective rainfall was attributed to weather-model data; model precipitation is not "
            "field-verified effective rainfall (runoff/infiltration losses are uncalibrated)."
        )
    elif below_screening_threshold:
        note = (
            f"User-supplied effective rainfall ({eff_rain:.2f} mm/day) is below the unverified "
            f"local screening threshold ({rain_threshold:.1f} mm/day); confirm site infiltration before relying on it."
        )
    else:
        note = (
            f"User-supplied effective rainfall ({eff_rain:.2f} mm/day, origin: {request.rain_origin.value}). "
            "Weather-model precipitation is not automatically converted to effective rainfall."
        )

    return {
        "effective_rain_mm_per_day": eff_rain,
        "rain_origin": request.rain_origin.value,
        "effective_rain_threshold_mm": rain_threshold,
        "below_screening_threshold": below_screening_threshold,
        "weather_model_precip_auto_subtracted": False,
        "note": note,
    }


def run_analysis(request: AnalysisRequest) -> dict:
    thresholds = load_thresholds()
    reference_now = datetime.now(timezone.utc)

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
        salinity_block["measured_at"] = (
            _normalize_optional_utc(request.salinity.measured_at).isoformat()
            if request.salinity.measured_at is not None
            else None
        )
        salinity_block["timestamp_status"] = _salinity_timestamp_status(
            request, thresholds["recency_window_days"].value, reference_now
        )

    net_demand_l = max(
        0.0,
        request.et0_mm_per_day * request.kc - request.effective_rain_mm_per_day,
    ) * request.area_m2

    farm_profile = {
        "area_m2": request.area_m2,
        "tree_count": request.tree_count,
        "net_demand_l": net_demand_l,
        "irrigation_efficiency": request.efficiency_percent,
        "efficiency_percent": request.efficiency_percent,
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

    baseline_missing = baseline_assessment["risk"].get("missing_evidence") or []
    has_recent_ece = "missing_recent_ece" not in baseline_missing

    selection = select_recommendations(
        comparisons_v04,
        frontier_data or [],
        baseline_assessment,
        net_demand_l,
        request.efficiency_percent,
        ecw_value,
        scenario_origin=request.scenario_origin.value,
        has_recent_ece=has_recent_ece,
        drainage_evidence_confirmed=request.drainage_evidence_confirmed,
    )

    ref_leaching = (
        reference_leaching_comparison(ecw_value, thresholds)
        if ecw_value is not None
        else None
    )
    target_inv_raw = build_target_inversion_candidate(
        farm_profile=farm_profile,
        net_demand_l=net_demand_l,
        efficiency=request.efficiency_percent,
        ecw=ecw_value,
        thresholds=thresholds,
    )
    target_inversion = {k: v for k, v in target_inv_raw.items() if k != "schedule"}
    yield_potential_comparisons = build_yield_potential_comparisons(
        ecw=ecw_value,
        net_demand_l=net_demand_l,
        efficiency=request.efficiency_percent,
        thresholds=thresholds,
        method=request.irrigation_method,
        tree_count=request.tree_count,
        baseline_liters=s0.daily_liters,
    )

    mc_uncertainty = None
    mc_req = request.uncertainty
    if mc_req is None or mc_req.enabled:
        mc_cfg = (
            UncertaintyConfig(
                n_samples=mc_req.n_samples,
                seed=mc_req.seed,
                ecw_rel_std=mc_req.ecw_rel_std,
                et0_rel_std=mc_req.et0_rel_std,
                kc_half_width=mc_req.kc_half_width,
                eff_minus=mc_req.eff_minus,
                eff_plus=mc_req.eff_plus,
                min_satisfaction_fraction=mc_req.min_satisfaction_fraction,
                max_water_failure_fraction=mc_req.max_water_failure_fraction,
            )
            if mc_req is not None
            else UncertaintyConfig()
        )
        fixed_mc_candidates: list[dict] = [
            {"option_id": c.schedule_id, "source": "candidate", "daily_liters": c.daily_liters}
            for c in candidates
            if c.daily_liters > 0
        ]
        for pt in frontier_data or []:
            fixed_mc_candidates.append(
                {
                    "option_id": pt["option_id"],
                    "source": "frontier",
                    "daily_liters": pt["daily_liters"],
                }
            )
        mc_uncertainty = run_monte_carlo_uncertainty(
            ecw=ecw_value,
            et0_mm=request.et0_mm_per_day,
            kc=request.kc,
            effective_rain_mm=request.effective_rain_mm_per_day,
            efficiency=request.efficiency_percent,
            area_m2=request.area_m2,
            method=request.irrigation_method,
            thresholds=thresholds,
            fixed_candidates=fixed_mc_candidates,
            deterministic_selection=selection,
            baseline_assessment=baseline_assessment,
            tree_count=request.tree_count,
            baseline_liters=s0.daily_liters,
            config=mc_cfg,
        )

    measurement_intel = run_measurement_intelligence(
        ecw=ecw_value,
        et0_mm=request.et0_mm_per_day,
        kc=request.kc,
        effective_rain_mm=request.effective_rain_mm_per_day,
        efficiency=request.efficiency_percent,
        area_m2=request.area_m2,
        method=request.irrigation_method,
        thresholds=thresholds,
        fixed_candidates=fixed_mc_candidates if (mc_req is None or mc_req.enabled) else [],
        deterministic_selection=selection,
        baseline_assessment=baseline_assessment,
        baseline_mc=mc_uncertainty,
        tree_count=request.tree_count,
        baseline_liters=s0.daily_liters,
        config=mc_cfg if (mc_req is None or mc_req.enabled) else UncertaintyConfig(),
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
    rainfall_prov = _build_rainfall_provenance(request, thresholds)

    is_simulated_telemetry = (
        request.scenario_origin is Origin.simulated_telemetry
        or request.reported_irrigation_origin is Origin.simulated_telemetry
        or (request.salinity is not None and request.salinity.origin is Origin.simulated_telemetry)
    )

    limitations = [
        "Not verified water savings",
        "Screening-level steady-state soil salinity assumed (FAO-29 40-30-20-10 uptake profile).",
        "Actual root-zone drainage, soil heterogeneity, and yield impact remain unmeasured.",
        YIELD_POTENTIAL_DISCLAIMER,
    ]
    if is_simulated_telemetry:
        limitations.insert(
            0,
            "SIMULATED TELEMETRY: Inputs originate from the deterministic ESP32 Virtual Field Station simulator, "
            "not physical field sensors or real hardware. Bulk soil EC is never treated as laboratory ECe.",
        )
    if request.irrigation_method in (IrrigationMethod.drip, IrrigationMethod.bubbler):
        limitations.append(LOCALIZED_DRIP_LIMITATION)

    return {
        "v04_optimization": {
            "irrigation_method": request.irrigation_method.value,
            "baseline_assessment": baseline_assessment,
            "candidates": [c.model_dump() for c in candidates],
            "comparisons": [cmp.model_dump() for cmp in comparisons_v04],
            "frontier": frontier_data,
            "reference_leaching": ref_leaching,
            "target_inversion": target_inversion,
            "yield_potential_comparisons": yield_potential_comparisons,
            "monte_carlo_uncertainty": mc_uncertainty,
            "measurement_intelligence": measurement_intel,
            "localized_drip_limitation": LOCALIZED_DRIP_LIMITATION,
            "advisory_context": selection["advisory_context"],
            "is_synthetic_demo": selection["is_synthetic_demo"],
            "demo_status_note": selection["demo_status_note"],
            "missing_real_farm_evidence": selection["missing_real_farm_evidence"],
            "feasible_alternatives": selection["feasible_alternatives"],
            "best_feasible_alternative": selection["best_feasible_alternative"],
            "actionable_recommendation": selection["actionable_recommendation"],
            "recommendation_status": selection["recommendation_status"],
            "recommended_candidate_id": selection["recommended_candidate_id"],
            "warning": selection["warning"],
        },
        "input_provenance": {
            "scenario_origin": request.scenario_origin.value,
            "is_simulated_telemetry": is_simulated_telemetry,
            "telemetry_label": "SIMULATED TELEMETRY" if is_simulated_telemetry else None,
            "et0_origin": request.et0_origin.value,
            "kc_origin": request.kc_origin.value,
            "efficiency_percent": request.efficiency_percent,
            "reported_irrigation_origin": (
                request.reported_irrigation_origin.value
                if request.reported_irrigation_origin is not None
                else None
            ),
            "rainfall": rainfall_prov,
            "salinity": (
                {
                    "kind": request.salinity.kind.value,
                    "origin": request.salinity.origin.value,
                    "measured_at": salinity_block.get("measured_at") if salinity_block else None,
                    "timestamp_status": salinity_block.get("timestamp_status") if salinity_block else "not_applicable",
                }
                if request.salinity
                else None
            ),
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
        "limitations": limitations,
    }
