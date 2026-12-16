"""Phase B: Reproducible, vectorized NumPy Monte Carlo uncertainty analysis and robust water-salinity screening.

All uncertainty bands and constraint satisfaction fractions are computed from assumed,
uncalibrated screening parameter distributions under the deterministic FAO-56 / FAO-29
steady-state model. They are NOT empirically validated field probabilities, and they NEVER
relax deterministic specialist-review gates or missing-evidence restrictions.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from ..models import IrrigationMethod

ASSUMED_PROBABILITY_DISCLAIMER = (
    "Constraint satisfaction fractions and uncertainty bands are computed from assumed, "
    "uncalibrated screening distributions in a steady-state model. They are NOT empirically "
    "validated field probabilities and never override agronomic specialist-review gates."
)

GUARDRAIL_PRESERVATION_NOTE = (
    "Assumed Monte Carlo constraint satisfaction rates never relax deterministic specialist-review "
    "gates. Missing recent soil ECe, unconfirmed subsurface drainage, elevated measured ECe, "
    "uncalibrated bulk sensors, and baseline salinity trade-offs retain mandatory review requirements."
)


@dataclass(frozen=True)
class UncertaintyConfig:
    """Explicit, uncalibrated screening uncertainty assumptions for Monte Carlo evaluation."""

    n_samples: int = 1000
    seed: int = 42
    ecw_rel_std: float = 0.15
    et0_rel_std: float = 0.12
    kc_half_width: float = 0.10
    eff_minus: float = 7.5
    eff_plus: float = 5.0
    min_satisfaction_fraction: float = 0.85
    max_water_failure_fraction: float = 0.05
    target_ece_ds_m: Optional[float] = None


def describe_distribution_assumptions(
    ecw: float,
    et0_mm: float,
    kc: float,
    efficiency: float,
    config: UncertaintyConfig,
) -> List[Dict[str, Any]]:
    """Explicitly document every assumed uncertainty range and distribution (uncalibrated)."""
    eff_lo = max(35.0, efficiency - config.eff_minus)
    eff_hi = min(98.0, efficiency + config.eff_plus)
    kc_lo = max(0.05, kc - config.kc_half_width)
    kc_hi = min(1.50, kc + config.kc_half_width)
    return [
        {
            "parameter": "ecw_ds_m",
            "nominal": round(float(ecw), 3),
            "distribution": "truncated_normal",
            "spread": f"±{config.ecw_rel_std * 100:.0f}% relative SD, clipped to [0, {max(0.0, 2.5 * ecw):.2f}] dS/m",
            "field_calibrated": False,
            "note": "Assumed screening spread for irrigation-water salinity drift/sampling error; not field-calibrated.",
        },
        {
            "parameter": "et0_mm_per_day",
            "nominal": round(float(et0_mm), 3),
            "distribution": "truncated_normal",
            "spread": f"±{config.et0_rel_std * 100:.0f}% relative SD, clipped to [0, {max(0.0, 2.5 * et0_mm):.2f}] mm/day",
            "field_calibrated": False,
            "note": "Assumed screening spread for weather-model / microclimate ET0 error; not field-calibrated.",
        },
        {
            "parameter": "kc",
            "nominal": round(float(kc), 3),
            "distribution": "uniform",
            "spread": f"[{kc_lo:.2f}, {kc_hi:.2f}] (nominal ±{config.kc_half_width:.2f})",
            "field_calibrated": False,
            "note": "Assumed screening interval for uncalibrated single crop coefficient Kc across cultivar/canopy.",
        },
        {
            "parameter": "application_efficiency_percent",
            "nominal": round(float(efficiency), 2),
            "distribution": "uniform_asymmetric",
            "spread": f"[{eff_lo:.1f}%, {eff_hi:.1f}%] (-{config.eff_minus:.1f}% / +{config.eff_plus:.1f}%)",
            "field_calibrated": False,
            "note": "Assumed asymmetric interval reflecting unmeasured distribution uniformity and emitter clogging.",
        },
    ]


def sample_uncertainty_conditions(
    ecw: float,
    et0_mm: float,
    kc: float,
    efficiency: float,
    config: UncertaintyConfig,
) -> Dict[str, np.ndarray]:
    """
    Generate reproducible, shared NumPy sample arrays for ECw, ET0, Kc, and application
    efficiency so all fixed irrigation candidates are evaluated under identical conditions
    (Common Random Numbers).
    """
    if config.n_samples < 10:
        raise ValueError("n_samples must be at least 10.")
    if ecw < 0 or et0_mm < 0 or kc < 0 or not (0 < efficiency <= 100):
        raise ValueError("Invalid nominal agronomic inputs for uncertainty sampling.")

    rng = np.random.default_rng(int(config.seed))
    n = int(config.n_samples)

    if ecw > 0 and config.ecw_rel_std > 0:
        ecw_s = np.clip(rng.normal(ecw, ecw * config.ecw_rel_std, size=n), 0.0, 2.5 * ecw)
    else:
        ecw_s = np.full(n, float(ecw), dtype=np.float64)

    if et0_mm > 0 and config.et0_rel_std > 0:
        et0_s = np.clip(rng.normal(et0_mm, et0_mm * config.et0_rel_std, size=n), 0.0, 2.5 * et0_mm)
    else:
        et0_s = np.full(n, float(et0_mm), dtype=np.float64)

    kc_lo = max(0.05, kc - config.kc_half_width)
    kc_hi = min(1.50, kc + config.kc_half_width)
    if kc > 0 and kc_hi > kc_lo:
        kc_s = rng.uniform(kc_lo, kc_hi, size=n)
    else:
        kc_s = np.full(n, float(kc), dtype=np.float64)

    eff_lo = max(35.0, efficiency - config.eff_minus)
    eff_hi = min(98.0, efficiency + config.eff_plus)
    if eff_hi > eff_lo:
        eff_s = rng.uniform(eff_lo, eff_hi, size=n)
    else:
        eff_s = np.full(n, float(efficiency), dtype=np.float64)

    return {
        "ecw": ecw_s.astype(np.float64),
        "et0": et0_s.astype(np.float64),
        "kc": kc_s.astype(np.float64),
        "efficiency": eff_s.astype(np.float64),
    }


def _vectorized_steady_state_ece(ecw: np.ndarray, lf: np.ndarray) -> np.ndarray:
    """
    Exact vectorized FAO-29 Rev. 1 Table 3 40-30-20-10 steady-state ECe (dS/m).
    Matches steady_state_ece(ecw, lf) to floating-point precision:
      - lf > 1e-9 -> ecw * mean_{u in {0,0.4,0.7,0.9,1.0}}(1 / (1 - u*(1 - lf))) / 2
      - lf <= 1e-9 and ecw > 0 -> +inf (zero drainage with saline water)
      - lf <= 1e-9 and ecw == 0 -> 0.0
    """
    valid_lf = lf > 1e-9
    lf_safe = np.where(valid_lf, lf, 1.0)
    one_m = 1.0 - lf_safe
    x_factor = (
        1.0
        + 1.0 / (1.0 - 0.4 * one_m)
        + 1.0 / (1.0 - 0.7 * one_m)
        + 1.0 / (1.0 - 0.9 * one_m)
        + 1.0 / lf_safe
    ) * 0.1
    return np.where(
        valid_lf,
        ecw * x_factor,
        np.where(ecw > 0.0, np.inf, 0.0),
    )


def _vectorized_leaching_requirement(
    ecw: np.ndarray,
    method: IrrigationMethod,
    ece_t: float,
    ece_max: float,
) -> np.ndarray:
    """Vectorized FAO-29 minimum LR per sample; returns +inf when infeasible (LR >= 1 or denom <= 0)."""
    if method in (IrrigationMethod.drip, IrrigationMethod.bubbler):
        lr = ecw / (2.0 * ece_max)
        return np.where((lr >= 0.0) & (lr < 1.0), lr, np.inf)
    denom = 5.0 * ece_t - ecw
    with np.errstate(divide="ignore", invalid="ignore"):
        lr = np.where(denom > 0.0, ecw / denom, np.inf)
    return np.where((lr >= 0.0) & (lr < 1.0), lr, np.inf)


def _safe_quantiles(arr: np.ndarray) -> tuple[Optional[float], Optional[float], Optional[float]]:
    """Conditional finite-sample quantiles (used for bounded LF and explicit finite-only disclosure)."""
    finite = arr[np.isfinite(arr)]
    if finite.size == 0:
        return None, None, None
    p05, p50, p95 = np.quantile(finite, [0.05, 0.50, 0.95])
    return float(p05), float(p50), float(p95)


def _full_sample_ece_quantiles(arr: np.ndarray) -> Dict[str, Any]:
    """
    Compute full-sample order-statistic quantiles retaining +inf (zero-drainage with ECw > 0)
    at the upper tail so unbounded tail risk is never hidden, while keeping outputs strictly
    valid RFC 8259 JSON (None + explicit *_unbounded boolean flags instead of Infinity).
    """
    n = int(arr.size)
    if n == 0:
        return {
            "p05": None, "p50": None, "p95": None,
            "p05_unbounded": False, "p50_unbounded": False, "p95_unbounded": False,
            "finite_only_p05": None, "finite_only_p50": None, "finite_only_p95": None,
            "non_finite_fraction": 1.0,
            "note": "No Monte Carlo samples evaluated.",
        }

    # Replace NaN (should not occur) defensively; preserve +inf in sorted order
    sorted_vals = np.sort(arr)
    finite_mask = np.isfinite(sorted_vals)
    finite_count = int(np.sum(finite_mask))
    non_finite_frac = 1.0 - (finite_count / n)

    def _q_at(prob: float) -> tuple[Optional[float], bool]:
        idx = min(n - 1, max(0, int(np.ceil(prob * n)) - 1))
        val = float(sorted_vals[idx])
        if np.isfinite(val):
            # When the upper bracket is also finite, match linear interpolation closely
            hi_idx = min(n - 1, idx + 1)
            if np.isfinite(float(sorted_vals[hi_idx])):
                pos = prob * (n - 1)
                lo = int(np.floor(pos))
                hi = int(np.ceil(pos))
                if np.isfinite(float(sorted_vals[lo])) and np.isfinite(float(sorted_vals[hi])):
                    interp = float(sorted_vals[lo]) * (1.0 - (pos - lo)) + float(sorted_vals[hi]) * (pos - lo)
                    return interp, False
            return val, False
        return None, True

    p05, p05_unb = _q_at(0.05)
    p50, p50_unb = _q_at(0.50)
    p95, p95_unb = _q_at(0.95)
    f05, f50, f95 = _safe_quantiles(sorted_vals)

    if non_finite_frac <= 0.0:
        note = "All Monte Carlo samples produced finite steady-state ECe_ss values."
    else:
        note = (
            f"{non_finite_frac * 100:.1f}% of Monte Carlo samples had zero modeled drainage (LF=0 with ECw>0), "
            "yielding unbounded steady-state ECe_ss (+inf). Unbounded full-sample percentiles are returned as null "
            "with *_unbounded=true; finite_only_* values are strictly conditional on the remaining finite subset."
        )

    return {
        "p05": p05, "p50": p50, "p95": p95,
        "p05_unbounded": p05_unb, "p50_unbounded": p50_unb, "p95_unbounded": p95_unb,
        "finite_only_p05": f05, "finite_only_p50": f50, "finite_only_p95": f95,
        "non_finite_fraction": non_finite_frac,
        "note": note,
    }


def run_monte_carlo_uncertainty(
    *,
    ecw: Optional[float],
    et0_mm: float,
    kc: float,
    effective_rain_mm: float,
    efficiency: float,
    area_m2: float,
    method: IrrigationMethod | str,
    thresholds: Dict[str, Any],
    fixed_candidates: Sequence[Dict[str, Any]],
    deterministic_selection: Dict[str, Any],
    baseline_assessment: Dict[str, Any],
    tree_count: Optional[int] = None,
    baseline_liters: float = 0.0,
    config: Optional[UncertaintyConfig] = None,
    samples_override: Optional[Dict[str, np.ndarray]] = None,
) -> Dict[str, Any]:
    """
    Evaluate fixed irrigation candidates under shared sampled ECw, ET0, Kc, and efficiency
    conditions using vectorized NumPy arrays.

    Strictly separates:
      - `min_water_robust_alternative`: modeled feasibility under assumed distributions, and
      - `specialist_review_required` / `actionable`: deterministic safety and evidence gates
        that are NEVER relaxed by assumed Monte Carlo satisfaction rates.
    """
    cfg = config or UncertaintyConfig()
    ece_t = float(thresholds["ece_t"].value)
    ece_90 = float(thresholds["ece_90"].value)
    ece_max = float(thresholds["ece_max"].value)
    target_ece = float(cfg.target_ece_ds_m if cfg.target_ece_ds_m is not None else ece_t)
    resolved_method = method if isinstance(method, IrrigationMethod) else IrrigationMethod(method)

    base_missing = list((baseline_assessment.get("risk") or {}).get("missing_evidence") or [])
    det_status = deterministic_selection.get("recommendation_status", "none_feasible")
    missing_real_farm = list(deterministic_selection.get("missing_real_farm_evidence") or [])
    det_requires_review = (det_status != "actionable") or bool(missing_real_farm)

    if ecw is None or area_m2 <= 0 or (et0_mm * kc - effective_rain_mm) <= 0 or not fixed_candidates:
        return {
            "enabled": True,
            "available": False,
            "reason": "Positive nominal net crop demand, irrigation-water ECw, and at least one fixed candidate are required.",
            "config": asdict(cfg),
            "target_ece_ds_m": target_ece,
            "distribution_assumptions": [],
            "candidates": [],
            "min_water_robust_alternative": None,
            "modeled_robust_feasible": False,
            "deterministic_recommendation_status": det_status,
            "specialist_review_required": True,
            "actionable": False,
            "blocking_reasons": sorted(set(base_missing + missing_real_farm + ["uncertainty_unavailable"])),
            "probability_disclaimer": ASSUMED_PROBABILITY_DISCLAIMER,
            "guardrail_note": GUARDRAIL_PRESERVATION_NOTE,
        }

    samples = (
        samples_override
        if samples_override is not None
        else sample_uncertainty_conditions(ecw, et0_mm, kc, efficiency, cfg)
    )
    ecw_s = samples["ecw"][np.newaxis, :]          # (1, N)
    et0_s = samples["et0"][np.newaxis, :]          # (1, N)
    kc_s = samples["kc"][np.newaxis, :]            # (1, N)
    eff_s = samples["efficiency"][np.newaxis, :]   # (1, N)

    net_demand_l = np.maximum(0.0, et0_s * kc_s - max(0.0, float(effective_rain_mm))) * float(area_m2)  # (1, N)
    lr_s = _vectorized_leaching_requirement(ecw_s, resolved_method, ece_t, ece_max)                    # (1, N)

    vols = np.array([max(0.0, float(c["daily_liters"])) for c in fixed_candidates], dtype=np.float64)[:, np.newaxis]  # (C, 1)
    infiltrated_l = vols * (eff_s / 100.0)  # (C, N)

    pos_demand = net_demand_l > 0.0
    water_fail = pos_demand & ((infiltrated_l + 1e-9) < net_demand_l)

    with np.errstate(divide="ignore", invalid="ignore"):
        raw_lf = np.where((infiltrated_l > 0.0) & pos_demand, (infiltrated_l - net_demand_l) / infiltrated_l, 0.0)
    lf = np.where(raw_lf > 1e-9, raw_lf, 0.0)

    ece_ss = _vectorized_steady_state_ece(ecw_s, lf)

    # Under zero demand (rain >= ETc), no irrigation leaching failure is triggered for that sample
    sal_exceed_target = pos_demand & ((~np.isfinite(ece_ss)) | (ece_ss >= target_ece))
    sal_exceed_90 = pos_demand & ((~np.isfinite(ece_ss)) | (ece_ss >= ece_90))
    lr_shortfall = pos_demand & ((~np.isfinite(lr_s)) | ((lf + 1e-9) < lr_s))

    satisfies_all = (~water_fail) & (~sal_exceed_target) & (~lr_shortfall)

    sat_fracs = np.mean(satisfies_all, axis=1)
    wf_fracs = np.mean(water_fail, axis=1)
    sal_fracs = np.mean(sal_exceed_target, axis=1)
    sal90_fracs = np.mean(sal_exceed_90, axis=1)
    lr_fail_fracs = np.mean(lr_shortfall, axis=1)
    finite_ece_fracs = np.mean(np.isfinite(ece_ss), axis=1)

    evaluated_rows: List[Dict[str, Any]] = []
    baseline_p50_ece: Optional[float] = None

    for idx, cand in enumerate(fixed_candidates):
        vol = float(vols[idx, 0])
        sat_frac = float(sat_fracs[idx])
        wf_frac = float(wf_fracs[idx])
        sal_frac = float(sal_fracs[idx])
        sal90_frac = float(sal90_fracs[idx])
        lr_fail_frac = float(lr_fail_fracs[idx])
        finite_ece_frac = float(finite_ece_fracs[idx])

        ece_q = _full_sample_ece_quantiles(ece_ss[idx])
        ece_p05, ece_p50, ece_p95 = ece_q["p05"], ece_q["p50"], ece_q["p95"]
        lf_p05, lf_p50, lf_p95 = _safe_quantiles(lf[idx])

        if cand.get("option_id") == "S0":
            baseline_p50_ece = ece_p50

        meets_model = (
            (vol > 0.0)
            and (sat_frac >= cfg.min_satisfaction_fraction - 1e-12)
            and (wf_frac <= cfg.max_water_failure_fraction + 1e-12)
        )
        saving_pct = ((baseline_liters - vol) / baseline_liters * 100.0) if baseline_liters > 0 else None

        evaluated_rows.append(
            {
                "option_id": str(cand["option_id"]),
                "source": str(cand.get("source", "candidate")),
                "daily_liters": vol,
                "per_palm_liters": (vol / tree_count) if tree_count and tree_count > 0 else None,
                "water_saving_pct": saving_pct,
                "constraint_satisfaction_fraction": round(sat_frac, 4),
                "water_demand_failure_fraction": round(wf_frac, 4),
                "salinity_exceedance_fraction": round(sal_frac, 4),
                "severe_salinity_exceedance_fraction": round(sal90_frac, 4),
                "lr_shortfall_fraction": round(lr_fail_frac, 4),
                "finite_ece_fraction": round(finite_ece_frac, 4),
                "non_finite_ece_fraction": round(ece_q["non_finite_fraction"], 4),
                "ece_ss_p05_ds_m": round(ece_p05, 3) if ece_p05 is not None else None,
                "ece_ss_p50_ds_m": round(ece_p50, 3) if ece_p50 is not None else None,
                "ece_ss_p95_ds_m": round(ece_p95, 3) if ece_p95 is not None else None,
                "ece_ss_p05_unbounded": ece_q["p05_unbounded"],
                "ece_ss_p50_unbounded": ece_q["p50_unbounded"],
                "ece_ss_p95_unbounded": ece_q["p95_unbounded"],
                "ece_ss_finite_only_p05_ds_m": round(ece_q["finite_only_p05"], 3) if ece_q["finite_only_p05"] is not None else None,
                "ece_ss_finite_only_p50_ds_m": round(ece_q["finite_only_p50"], 3) if ece_q["finite_only_p50"] is not None else None,
                "ece_ss_finite_only_p95_ds_m": round(ece_q["finite_only_p95"], 3) if ece_q["finite_only_p95"] is not None else None,
                "ece_quantiles_note": ece_q["note"],
                "lf_p05": round(lf_p05, 4) if lf_p05 is not None else None,
                "lf_p50": round(lf_p50, 4) if lf_p50 is not None else None,
                "lf_p95": round(lf_p95, 4) if lf_p95 is not None else None,
                "meets_modeled_constraints": meets_model,
            }
        )

    # Identify minimum-water fixed candidate (excluding S0 baseline itself) meeting assumed model constraints
    robust_pool = [
        r for r in evaluated_rows
        if r["meets_modeled_constraints"] and r["option_id"] != "S0"
    ]
    robust_pool.sort(key=lambda r: (round(r["daily_liters"], 4), 0 if r["source"] == "candidate" else 1))
    min_water_robust = dict(robust_pool[0]) if robust_pool else None

    blocking_reasons: List[str] = []
    if det_status != "actionable":
        blocking_reasons.append(f"deterministic_status:{det_status}")
    for key in missing_real_farm:
        if key not in blocking_reasons:
            blocking_reasons.append(key)
    for key in base_missing:
        if key in {"missing_ecw", "stale_ece_readings", "missing_ece_timestamp", "future_ece_timestamp", "uncalibrated_ec_bulk"}:
            if key not in blocking_reasons:
                blocking_reasons.append(key)
    base_rule_keys = {
        rk.get("key")
        for rk in ((baseline_assessment.get("risk") or {}).get("fired_rule_keys") or [])
        if isinstance(rk, dict)
    }
    if base_rule_keys & {"rule_measured_ece_high", "rule_undated_ece_high", "rule_ece_trend_high", "rule_measured_ece_moderate"}:
        blocking_reasons.append("elevated_measured_soil_ece")
    if (baseline_assessment.get("risk") or {}).get("level") == "insufficient_evidence":
        blocking_reasons.append("insufficient_baseline_evidence")

    if min_water_robust is not None and baseline_liters > 0 and min_water_robust["daily_liters"] < baseline_liters:
        rob_p50 = min_water_robust.get("ece_ss_p50_ds_m")
        if baseline_p50_ece is not None and (rob_p50 is None or rob_p50 > baseline_p50_ece + 1e-6):
            blocking_reasons.append("water_reduction_raises_median_modeled_ece")

    # CRITICAL GUARDRAIL: Monte Carlo satisfaction NEVER overrides deterministic review requirements.
    specialist_review_required = (
        det_requires_review
        or bool(blocking_reasons)
        or (min_water_robust is None)
    )
    is_actionable = (
        (min_water_robust is not None)
        and (not specialist_review_required)
        and (det_status == "actionable")
    )

    if min_water_robust is not None:
        min_water_robust["specialist_review_required"] = specialist_review_required
        min_water_robust["actionable"] = is_actionable

    return {
        "enabled": True,
        "available": True,
        "reason": None,
        "config": asdict(cfg),
        "target_ece_ds_m": target_ece,
        "shared_sample_summary": {
            "n_samples": int(cfg.n_samples),
            "seed": int(cfg.seed),
            "ecw_p05_p50_p95": [round(float(x), 3) for x in np.quantile(samples["ecw"], [0.05, 0.50, 0.95])],
            "et0_p05_p50_p95": [round(float(x), 3) for x in np.quantile(samples["et0"], [0.05, 0.50, 0.95])],
            "kc_p05_p50_p95": [round(float(x), 3) for x in np.quantile(samples["kc"], [0.05, 0.50, 0.95])],
            "eff_p05_p50_p95": [round(float(x), 2) for x in np.quantile(samples["efficiency"], [0.05, 0.50, 0.95])],
        },
        "distribution_assumptions": describe_distribution_assumptions(ecw, et0_mm, kc, efficiency, cfg),
        "candidates": evaluated_rows,
        "min_water_robust_alternative": min_water_robust,
        "modeled_robust_feasible": min_water_robust is not None,
        "deterministic_recommendation_status": det_status,
        "specialist_review_required": specialist_review_required,
        "actionable": is_actionable,
        "blocking_reasons": blocking_reasons,
        "probability_disclaimer": ASSUMED_PROBABILITY_DISCLAIMER,
        "guardrail_note": GUARDRAIL_PRESERVATION_NOTE,
    }


def evaluate_historical_day_mc_fast(
    *,
    ecw: float,
    et0_mm: float,
    kc: float,
    effective_rain_mm: float,
    efficiency: float,
    area_m2: float,
    method: IrrigationMethod,
    ece_t: float,
    ece_max: float,
    fixed_candidates: Sequence[Dict[str, Any]],
    config: UncertaintyConfig,
    need_rob_quantiles: bool = False,
) -> Dict[str, Any]:
    """
    Exact vectorized Monte Carlo evaluation for a single historical day.

    Uses the EXACT same `sample_uncertainty_conditions`, vectorized FAO-29 formulas,
    rounding, and tie-breaking rules as `run_monte_carlo_uncertainty`, while avoiding
    unused per-candidate quantile sorts (23/24 candidates) and dictionary allocations.
    """
    if ecw is None or area_m2 <= 0 or (et0_mm * kc - effective_rain_mm) <= 0 or not fixed_candidates:
        return {"s0": None, "s1": None, "min_water_robust": None}

    samples = sample_uncertainty_conditions(ecw, et0_mm, kc, efficiency, config)
    ecw_s = samples["ecw"][np.newaxis, :]
    et0_s = samples["et0"][np.newaxis, :]
    kc_s = samples["kc"][np.newaxis, :]
    eff_s = samples["efficiency"][np.newaxis, :]

    net_demand_l = np.maximum(0.0, et0_s * kc_s - max(0.0, float(effective_rain_mm))) * float(area_m2)
    lr_s = _vectorized_leaching_requirement(ecw_s, method, ece_t, ece_max)

    vols = np.array([max(0.0, float(c["daily_liters"])) for c in fixed_candidates], dtype=np.float64)[:, np.newaxis]
    infiltrated_l = vols * (eff_s / 100.0)

    pos_demand = net_demand_l > 0.0
    water_fail = pos_demand & ((infiltrated_l + 1e-9) < net_demand_l)

    with np.errstate(divide="ignore", invalid="ignore"):
        raw_lf = np.where((infiltrated_l > 0.0) & pos_demand, (infiltrated_l - net_demand_l) / infiltrated_l, 0.0)
    lf = np.where(raw_lf > 1e-9, raw_lf, 0.0)

    ece_ss = _vectorized_steady_state_ece(ecw_s, lf)

    target_ece = float(config.target_ece_ds_m if config.target_ece_ds_m is not None else ece_t)
    sal_exceed_target = pos_demand & ((~np.isfinite(ece_ss)) | (ece_ss >= target_ece))
    lr_shortfall = pos_demand & ((~np.isfinite(lr_s)) | ((lf + 1e-9) < lr_s))
    satisfies_all = (~water_fail) & (~sal_exceed_target) & (~lr_shortfall)

    sat_fracs = np.mean(satisfies_all, axis=1)
    wf_fracs = np.mean(water_fail, axis=1)
    sal_fracs = np.mean(sal_exceed_target, axis=1)

    s0_out = None
    s1_out = None
    best_rob_idx: Optional[int] = None
    best_rob_key: Optional[tuple[float, int]] = None

    min_sat = config.min_satisfaction_fraction - 1e-12
    max_wf = config.max_water_failure_fraction + 1e-12

    for idx, cand in enumerate(fixed_candidates):
        opt_id = str(cand["option_id"])
        vol = float(vols[idx, 0])
        sat_f = float(sat_fracs[idx])
        wf_f = float(wf_fracs[idx])
        sal_f = float(sal_fracs[idx])
        meets = (vol > 0.0) and (sat_f >= min_sat) and (wf_f <= max_wf)

        if opt_id == "S0":
            s0_out = {
                "constraint_satisfaction_fraction": round(sat_f, 4),
                "water_demand_failure_fraction": round(wf_f, 4),
                "salinity_exceedance_fraction": round(sal_f, 4),
                "meets_modeled_constraints": meets,
            }
        elif opt_id == "S1":
            s1_out = {
                "constraint_satisfaction_fraction": round(sat_f, 4),
                "water_demand_failure_fraction": round(wf_f, 4),
                "salinity_exceedance_fraction": round(sal_f, 4),
                "meets_modeled_constraints": meets,
            }

        if meets and opt_id != "S0":
            src_rank = 0 if str(cand.get("source", "candidate")) == "candidate" else 1
            key = (round(vol, 4), src_rank)
            if best_rob_key is None or key < best_rob_key:
                best_rob_key = key
                best_rob_idx = idx

    rob_out = None
    if best_rob_idx is not None:
        cand = fixed_candidates[best_rob_idx]
        ece_p50 = None
        ece_p95 = None
        if need_rob_quantiles:
            ece_q = _full_sample_ece_quantiles(ece_ss[best_rob_idx])
            ece_p50 = round(ece_q["p50"], 3) if ece_q["p50"] is not None else None
            ece_p95 = round(ece_q["p95"], 3) if ece_q["p95"] is not None else None
        rob_out = {
            "option_id": str(cand["option_id"]),
            "source": str(cand.get("source", "candidate")),
            "daily_liters": float(vols[best_rob_idx, 0]),
            "constraint_satisfaction_fraction": round(float(sat_fracs[best_rob_idx]), 4),
            "water_demand_failure_fraction": round(float(wf_fracs[best_rob_idx]), 4),
            "salinity_exceedance_fraction": round(float(sal_fracs[best_rob_idx]), 4),
            "ece_ss_p50_ds_m": ece_p50,
            "ece_ss_p95_ds_m": ece_p95,
            "meets_modeled_constraints": True,
        }

    return {"s0": s0_out, "s1": s1_out, "min_water_robust": rob_out}
