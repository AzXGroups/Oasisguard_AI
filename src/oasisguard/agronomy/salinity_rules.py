from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from ..models import ECType, IrrigationMethod, SalinityReading, SaltRiskAssessment, SaltRiskLevel
from .leaching import leaching_requirement, steady_state_ece


def resolve_application_efficiency(
    farm_profile: Optional[Dict],
    thresholds: Dict,
    explicit_efficiency: Optional[float] = None,
) -> float:
    """
    Canonical application efficiency (%) resolution across all agronomic and decision modules.
    Checks in strict precedence order:
      1. explicit_efficiency (when passed directly by caller)
      2. farm_profile['irrigation_efficiency']
      3. farm_profile['efficiency_percent']
      4. farm_profile['preferred_efficiency_percent']
      5. thresholds['default_application_efficiency'].value
    """
    profile = farm_profile or {}
    candidates = (
        explicit_efficiency,
        profile.get("irrigation_efficiency"),
        profile.get("efficiency_percent"),
        profile.get("preferred_efficiency_percent"),
        thresholds["default_application_efficiency"].value,
    )
    for raw in candidates:
        if raw is not None:
            eff = float(raw)
            if not (0.0 < eff <= 100.0):
                raise ValueError(f"Application efficiency must be in (0, 100], got {eff}.")
            return eff
    return float(thresholds["default_application_efficiency"].value)


def _normalize_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _timestamp_status(
    reading: SalinityReading,
    window_days: float,
    reference_now: datetime,
) -> str:
    """Classify a reading's timestamp as 'recent', 'stale', 'missing', or 'future'."""
    ts = reading.timestamp
    if ts is None:
        return "missing"
    ts_utc = _normalize_utc(ts)
    ref_utc = _normalize_utc(reference_now)
    if ts_utc > ref_utc + timedelta(minutes=5):
        return "future"
    if (ref_utc - ts_utc) <= timedelta(days=float(window_days)):
        return "recent"
    return "stale"


def _is_recent(reading: SalinityReading, window_days: float, reference_now: datetime) -> bool:
    """Return True ONLY when reading has a valid non-future timestamp within recency_window_days."""
    return _timestamp_status(reading, window_days, reference_now) == "recent"


def assess_salt_risk(
    farm_profile: Dict,
    readings: List[SalinityReading],
    ecw: Optional[float],
    applied_l: Optional[float],
    etc_l: Optional[float],
    thresholds: Dict,
    now: Optional[datetime] = None,
) -> SaltRiskAssessment:
    """
    4-level deterministic salinity risk rubric (insufficient_evidence, high, moderate, low).
    Strictly separates ECw, ECe, and uncalibrated EC_bulk.
    Enforces actual measurement timestamp verification and withholds low-risk endorsement
    whenever evidence, timestamps, water-balance inputs, or leaching constraints are insufficient.
    """
    assessment = SaltRiskAssessment(level=SaltRiskLevel.insufficient_evidence)

    ece_t = thresholds["ece_t"].value
    ece_90 = thresholds["ece_90"].value
    ecw_t = thresholds["ecw_threshold"].value
    recency_window = thresholds["recency_window_days"].value
    trend_limit = thresholds["ece_trend_limit_ds_m"].value if "ece_trend_limit_ds_m" in thresholds else 0.5
    reference_now = _normalize_utc(now or datetime.now(timezone.utc))

    all_ece = [r for r in readings if r.ec_type == ECType.ECe]
    missing_ts_ece = [r for r in all_ece if _timestamp_status(r, recency_window, reference_now) == "missing"]
    future_ts_ece = [r for r in all_ece if _timestamp_status(r, recency_window, reference_now) == "future"]
    stale_ece = [r for r in all_ece if _timestamp_status(r, recency_window, reference_now) == "stale"]
    recent_ece = sorted(
        [r for r in all_ece if _is_recent(r, recency_window, reference_now)],
        key=lambda r: _normalize_utc(r.timestamp),  # type: ignore[arg-type]
    )
    uncalibrated_bulk = [r for r in readings if r.ec_type == ECType.EC_bulk and not r.calibration_note]

    has_ecw = ecw is not None
    has_ece = len(recent_ece) > 0

    if missing_ts_ece:
        assessment.missing_evidence.append("missing_ece_timestamp")
    if future_ts_ece:
        assessment.missing_evidence.append("future_ece_timestamp")
    if stale_ece and not recent_ece:
        assessment.missing_evidence.append("stale_ece_readings")
    if not has_ecw:
        assessment.missing_evidence.append("missing_ecw")
    if not has_ece:
        assessment.missing_evidence.append("missing_recent_ece")
    if uncalibrated_bulk:
        assessment.missing_evidence.append("uncalibrated_ec_bulk")

    water_balance_available = (
        applied_l is not None and applied_l > 0 and etc_l is not None and etc_l > 0
    )
    if not water_balance_available:
        assessment.missing_evidence.append("missing_water_balance")

    if recent_ece:
        assessment.evidence_used.extend([r.reading_id for r in recent_ece])
    if has_ecw:
        assessment.evidence_used.append("ecw_input")

    # Safety check: if an undated ECe reading itself is >= ece_90, never silently ignore it
    undated_high_ece = [r for r in missing_ts_ece if r.ec_value_ds_m >= ece_90]

    if not has_ecw and not has_ece:
        if undated_high_ece:
            val = undated_high_ece[-1].ec_value_ds_m
            assessment.level = SaltRiskLevel.high
            assessment.fired_rules.append(
                f"Undated soil ECe reading ({val:.1f} dS/m) is at or above the 90% threshold ({ece_90:.1f} dS/m); measurement date is missing."
            )
            assessment.fired_rule_keys.append(
                {"key": "rule_undated_ece_high", "params": {"ece": round(val, 2), "ece_90": round(ece_90, 2)}}
            )
            assessment.expert_review_required = True
            return assessment

        if missing_ts_ece:
            msg = "Soil ECe reading has no measurement timestamp; recency cannot be verified without a sampling date."
            key = "rule_missing_ece_timestamp"
        elif uncalibrated_bulk:
            msg = "Only uncalibrated bulk EC readings are available; cannot evaluate root-zone ECe."
            key = "rule_bulk_only_uncalibrated"
        else:
            msg = "No ECw and no recent ECe available."
            key = "rule_no_ecw_no_ece"
        assessment.fired_rules.append(msg)
        assessment.fired_rule_keys.append({"key": key, "params": {}})
        assessment.expert_review_required = True
        return assessment

    risk_level = SaltRiskLevel.low
    rules: List[str] = []
    rule_keys: List[Dict[str, object]] = []

    efficiency = resolve_application_efficiency(farm_profile, thresholds)
    infiltrated_l = applied_l * efficiency / 100.0 if applied_l is not None else None

    lf: Optional[float] = None
    if infiltrated_l is not None and infiltrated_l > 0 and etc_l is not None and etc_l > 0:
        raw_lf = max(0.0, (infiltrated_l - etc_l) / infiltrated_l)
        lf = 0.0 if raw_lf <= 1e-9 else raw_lf
        assessment.lf = lf

    ece_ss: Optional[float] = None
    if has_ecw and lf is not None:
        ece_ss = steady_state_ece(ecw, lf)
        assessment.ece_projected_ds_m = ece_ss

    lr: Optional[float] = None
    lr_infeasible = False
    if has_ecw:
        method = farm_profile.get("irrigation_method", IrrigationMethod.drip)
        try:
            lr = leaching_requirement(ecw, method, thresholds)
            assessment.lr = lr
        except ValueError:
            lr_infeasible = True

    latest_ece_val = recent_ece[-1].ec_value_ds_m if recent_ece else None
    ece_rise = (recent_ece[-1].ec_value_ds_m - recent_ece[0].ec_value_ds_m) if len(recent_ece) >= 3 else None

    # 1. High-risk evaluation
    if lr_infeasible:
        risk_level = SaltRiskLevel.high
        rules.append(
            f"Irrigation water ECw ({ecw:.1f} dS/m) exceeds the feasible leaching limit for the selected irrigation method."
        )
        rule_keys.append({"key": "rule_lr_infeasible", "params": {"ecw": round(ecw, 2)}})
    elif has_ecw and ecw > 0 and lf is not None and lf <= 1e-9:
        risk_level = SaltRiskLevel.high
        rules.append("No modeled drainage for saline irrigation water.")
        rule_keys.append({"key": "rule_no_drainage", "params": {"ecw": round(ecw, 2)}})
    elif ece_ss is not None and ece_ss >= ece_90:
        risk_level = SaltRiskLevel.high
        rules.append(f"Projected steady-state ECe ({ece_ss:.1f}) >= 90% yield threshold ({ece_90:.1f}).")
        rule_keys.append(
            {"key": "rule_ece_ss_high", "params": {"ece_ss": round(ece_ss, 2), "ece_90": round(ece_90, 2)}}
        )
    elif latest_ece_val is not None and latest_ece_val >= ece_90:
        risk_level = SaltRiskLevel.high
        rules.append(f"Measured ECe ({latest_ece_val:.1f} dS/m) >= 90% yield threshold ({ece_90:.1f}).")
        rule_keys.append(
            {"key": "rule_measured_ece_high", "params": {"ece": round(latest_ece_val, 2), "ece_90": round(ece_90, 2)}}
        )
    elif undated_high_ece:
        val = undated_high_ece[-1].ec_value_ds_m
        risk_level = SaltRiskLevel.high
        rules.append(
            f"Undated soil ECe reading ({val:.1f} dS/m) is at or above the 90% threshold ({ece_90:.1f} dS/m); measurement date is missing."
        )
        rule_keys.append(
            {"key": "rule_undated_ece_high", "params": {"ece": round(val, 2), "ece_90": round(ece_90, 2)}}
        )
    elif ece_rise is not None and ece_rise > trend_limit:
        risk_level = SaltRiskLevel.high
        rules.append(f"Recent ECe readings rose by {ece_rise:.2f} dS/m (> {trend_limit:.2f} dS/m screening limit).")
        rule_keys.append(
            {"key": "rule_ece_trend_high", "params": {"rise": round(ece_rise, 2), "limit": round(trend_limit, 2)}}
        )
    elif has_ecw and lr is not None and lf is not None and (lf + 1e-9) < lr and ecw > ecw_t:
        risk_level = SaltRiskLevel.high
        rules.append(f"Achieved leaching fraction ({lf:.2f}) < required ({lr:.2f}) with saline water.")
        rule_keys.append({"key": "rule_lf_below_lr_saline", "params": {"lf": round(lf, 3), "lr": round(lr, 3)}})

    # 2. Moderate-risk evaluation
    elif ece_ss is not None and ece_t <= ece_ss < ece_90:
        risk_level = SaltRiskLevel.moderate
        rules.append(f"Projected ECe ({ece_ss:.1f}) in stress range [{ece_t:.1f}, {ece_90:.1f}].")
        rule_keys.append(
            {
                "key": "rule_ece_ss_moderate",
                "params": {"ece_ss": round(ece_ss, 2), "ece_t": round(ece_t, 2), "ece_90": round(ece_90, 2)},
            }
        )
    elif latest_ece_val is not None and ece_t <= latest_ece_val < ece_90:
        risk_level = SaltRiskLevel.moderate
        rules.append(f"Measured ECe ({latest_ece_val:.1f} dS/m) in stress range [{ece_t:.1f}, {ece_90:.1f}].")
        rule_keys.append(
            {
                "key": "rule_measured_ece_moderate",
                "params": {"ece": round(latest_ece_val, 2), "ece_t": round(ece_t, 2), "ece_90": round(ece_90, 2)},
            }
        )
    elif lf is not None and lr is not None and (lf + 1e-9) < lr:
        risk_level = SaltRiskLevel.moderate
        rules.append(f"Leaching fraction ({lf:.2f}) is below requirement ({lr:.2f}).")
        rule_keys.append({"key": "rule_lf_below_lr", "params": {"lf": round(lf, 3), "lr": round(lr, 3)}})

    # 3. Evidence completeness gate: NEVER issue 'low' risk when steady-state ECe or water balance is missing
    if ece_ss is None:
        if risk_level == SaltRiskLevel.low:
            risk_level = SaltRiskLevel.insufficient_evidence
            if has_ece and not has_ecw:
                rules.append("Measured ECe available, but ECw is missing to evaluate leaching adequacy.")
                rule_keys.append({"key": "rule_ece_only_no_ecw", "params": {}})
            elif not water_balance_available:
                rules.append("Applied irrigation or crop water demand is missing; cannot compute leaching fraction or steady-state ECe.")
                rule_keys.append({"key": "rule_missing_water_balance", "params": {}})
            else:
                rules.append("No defensible steady-state estimate available.")
                rule_keys.append({"key": "rule_no_steady_state", "params": {}})
        elif risk_level == SaltRiskLevel.moderate:
            # Preserve measured moderate salinity warning (never hide stress), but require review due to missing leaching evidence
            assessment.expert_review_required = True
            if has_ece and not has_ecw:
                rules.append("Measured ECe available, but ECw is missing to evaluate leaching adequacy.")
                rule_keys.append({"key": "rule_ece_only_no_ecw", "params": {}})
            elif not water_balance_available:
                rules.append("Applied irrigation or crop water demand is missing; cannot compute leaching fraction or steady-state ECe.")
                rule_keys.append({"key": "rule_missing_water_balance", "params": {}})

    if risk_level == SaltRiskLevel.low and not rules:
        rules.append("Projected root-zone ECe is below crop threshold and achieved leaching meets requirement.")
        rule_keys.append({"key": "rule_low_risk_met", "params": {}})

    assessment.level = risk_level
    assessment.fired_rules = rules
    assessment.fired_rule_keys = rule_keys
    if risk_level in (SaltRiskLevel.high, SaltRiskLevel.insufficient_evidence):
        assessment.expert_review_required = True

    return assessment
