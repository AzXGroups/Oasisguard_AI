from typing import Any, Dict, List, Optional
from ..models import IrrigationMethod

LOCALIZED_DRIP_LIMITATION = (
    "Applying the 1-D uniform 40-30-20-10 root-zone water-uptake profile (FAO-29 Table 3) "
    "to localized high-frequency drip irrigation is a conservative screening approximation. "
    "Drip emitters maintain high moisture near the wetted-bulb core and push salts toward the "
    "wetted perimeter, whereas the uniform 40-30-20-10 closure averages salinity across all depth "
    "quarters; consequently, the high-frequency drip LR = ECw / (2 × ECe_max) yields a higher "
    "modeled ECe under the uniform closure and requires site-specific agronomic verification."
)

YIELD_POTENTIAL_DISCLAIMER = (
    "Theoretical Maas-Hoffman (1977) / FAO-29 Table 4 relative yield-potential screening "
    "comparison only — NOT an actual crop yield forecast or verified farm productivity estimate."
)


def leaching_requirement(ecw: float, method: IrrigationMethod | str, thresholds: Dict) -> float:
    """
    Minimum leaching requirement (LR) based on FAO-29 Rev. 1 (Ayers & Westcot, 1985).
    - High-frequency (drip / bubbler): LR = ECw / (2 * max_ECe)
    - Conventional surface / sprinkler (40-30-20-10 uptake): LR = ECw / (5 * ECe_t - ECw)
    """
    if ecw < 0:
        raise ValueError("ECw must be nonnegative")

    resolved_method = method if isinstance(method, IrrigationMethod) else IrrigationMethod(method)
    ece_t = thresholds["ece_t"].value
    ece_max = thresholds["ece_max"].value

    if resolved_method in (IrrigationMethod.drip, IrrigationMethod.bubbler):
        # High-frequency localized irrigation formula (FAO-29 / Keller & Bliesner 1990)
        lr = ecw / (2.0 * ece_max)
    else:
        # Conventional surface/sprinkler 40-30-20-10 uptake formula (Rhoades 1974 / FAO-29)
        denominator = 5.0 * ece_t - ecw
        if denominator <= 0:
            raise ValueError("Infeasible leaching denominator")
        lr = ecw / denominator

    if not 0 <= lr < 1:
        raise ValueError("Infeasible leaching fraction")
    return lr


def fao29_concentration_factor(lf: float) -> Optional[float]:
    """
    FAO-29 Rev. 1 (1985) Table 3 concentration factor X = ECe / ECw under
    steady-state 40-30-20-10 root-zone water extraction.
    Soil-water concentration factors at 0%, 40%, 70%, 90%, 100% cumulative uptake
    are averaged across the 5 depth boundaries and halved for saturated-paste conversion
    (ECe ≈ 0.5 * ECsw).
    """
    if lf is None or lf <= 0 or lf > 1.0:
        return None
    uptake_fractions = (0.0, 0.4, 0.7, 0.9, 1.0)
    soil_water_ratios = [1.0 / (1.0 - u * (1.0 - lf)) for u in uptake_fractions]
    return (sum(soil_water_ratios) / len(soil_water_ratios)) / 2.0


def steady_state_ece(ecw: float, lf: float) -> Optional[float]:
    """
    Screening-level steady-state root-zone ECe estimate (dS/m) using the
    FAO-29 Rev. 1 (1985) Table 3 40-30-20-10 concentration-factor derivation.
    Returns None when leaching fraction lf <= 0 (undefined without drainage).
    """
    if ecw < 0:
        raise ValueError("ECw must be nonnegative")
    factor = fao29_concentration_factor(lf)
    if factor is None:
        return None
    return ecw * factor


def reference_leaching_comparison(ecw: float, thresholds: Dict) -> Dict[str, Any]:
    """
    Compare conventional (40-30-20-10) and high-frequency (localized drip) FAO-29
    leaching formulas side-by-side alongside their modeled steady-state ECe under the
    uniform 40-30-20-10 closure.
    """
    if ecw < 0:
        raise ValueError("ECw must be nonnegative")

    conv_lr: Optional[float] = None
    conv_ece_ss: Optional[float] = None
    conv_error: Optional[str] = None
    try:
        conv_lr = leaching_requirement(ecw, IrrigationMethod.flood_basin, thresholds)
        conv_ece_ss = steady_state_ece(ecw, conv_lr) if conv_lr > 0 else None
    except ValueError as exc:
        conv_error = str(exc)

    hf_lr: Optional[float] = None
    hf_ece_ss: Optional[float] = None
    hf_error: Optional[str] = None
    try:
        hf_lr = leaching_requirement(ecw, IrrigationMethod.drip, thresholds)
        hf_ece_ss = steady_state_ece(ecw, hf_lr) if hf_lr > 0 else None
    except ValueError as exc:
        hf_error = str(exc)

    return {
        "ecw_ds_m": float(ecw),
        "conventional_fao29": {
            "formula": "LR = ECw / (5 × ECe_t − ECw)",
            "lr": conv_lr,
            "modeled_ece_ss_ds_m": conv_ece_ss,
            "feasible": conv_lr is not None,
            "infeasibility_reason": conv_error,
        },
        "high_frequency_fao29": {
            "formula": "LR = ECw / (2 × ECe_max)",
            "lr": hf_lr,
            "modeled_ece_ss_ds_m": hf_ece_ss,
            "feasible": hf_lr is not None,
            "infeasibility_reason": hf_error,
        },
        "localized_drip_limitation": LOCALIZED_DRIP_LIMITATION,
    }


def invert_steady_state_ece(
    ecw: float,
    target_ece: float,
    min_lf: float = 0.01,
    max_lf: float = 0.45,
    min_required_lr: Optional[float] = None,
    strict_below: bool = False,
    tol: float = 1e-9,
) -> Dict[str, Any]:
    """
    Numerically invert steady_state_ece(ecw, lf) <= target_ece via exact monotone
    bisection on [max(min_lf, min_required_lr), max_lf].

    Respects:
      - minimum leaching requirement (`min_required_lr`),
      - operational leaching bounds (`min_lf`, `max_lf`), and
      - explicit infeasibility when the target cannot be achieved within operational limits.
    """
    if ecw < 0:
        raise ValueError("ECw must be nonnegative")
    if target_ece <= 0:
        raise ValueError("Target ECe must be strictly positive")
    if not (0.0 < min_lf <= max_lf < 1.0):
        raise ValueError("Operational leaching bounds must satisfy 0 < min_lf <= max_lf < 1")

    effective_target = target_ece - 1e-6 if strict_below else target_ece
    if effective_target <= 0:
        raise ValueError("Effective target ECe must remain positive")

    ece_at_max = steady_state_ece(ecw, max_lf)

    if min_required_lr is not None:
        if min_required_lr < 0 or min_required_lr >= 1.0:
            return {
                "feasible": False,
                "target_ece_ds_m": float(target_ece),
                "ecw_ds_m": float(ecw),
                "lf_required": None,
                "modeled_ece_ss_ds_m": None,
                "min_required_lr": float(min_required_lr),
                "lf_bound_applied": None,
                "min_operational_lf": float(min_lf),
                "max_operational_lf": float(max_lf),
                "ece_at_max_lf_ds_m": ece_at_max,
                "infeasibility_reason": "lr_exceeds_unity",
            }
        if min_required_lr > max_lf + 1e-12:
            return {
                "feasible": False,
                "target_ece_ds_m": float(target_ece),
                "ecw_ds_m": float(ecw),
                "lf_required": None,
                "modeled_ece_ss_ds_m": None,
                "min_required_lr": float(min_required_lr),
                "lf_bound_applied": None,
                "min_operational_lf": float(min_lf),
                "max_operational_lf": float(max_lf),
                "ece_at_max_lf_ds_m": ece_at_max,
                "infeasibility_reason": "lr_exceeds_operational_lf_cap",
            }

    lower_lf = max(min_lf, float(min_required_lr or 0.0))
    bound_label = (
        "min_required_lr"
        if (min_required_lr is not None and min_required_lr > min_lf)
        else "min_operational_lf"
    )

    if ecw == 0.0:
        return {
            "feasible": True,
            "target_ece_ds_m": float(target_ece),
            "ecw_ds_m": 0.0,
            "lf_required": float(lower_lf),
            "modeled_ece_ss_ds_m": 0.0,
            "min_required_lr": float(min_required_lr) if min_required_lr is not None else None,
            "lf_bound_applied": bound_label,
            "min_operational_lf": float(min_lf),
            "max_operational_lf": float(max_lf),
            "ece_at_max_lf_ds_m": 0.0,
            "infeasibility_reason": None,
        }

    # Since steady_state_ece(ecw, lf) is strictly decreasing in lf,
    # target is infeasible on [lower_lf, max_lf] iff f(max_lf) > effective_target.
    if ece_at_max is None or ece_at_max > effective_target + tol:
        return {
            "feasible": False,
            "target_ece_ds_m": float(target_ece),
            "ecw_ds_m": float(ecw),
            "lf_required": None,
            "modeled_ece_ss_ds_m": None,
            "min_required_lr": float(min_required_lr) if min_required_lr is not None else None,
            "lf_bound_applied": None,
            "min_operational_lf": float(min_lf),
            "max_operational_lf": float(max_lf),
            "ece_at_max_lf_ds_m": ece_at_max,
            "infeasibility_reason": "target_infeasible_within_operational_lf_cap",
        }

    ece_at_lower = steady_state_ece(ecw, lower_lf)
    if ece_at_lower is not None and ece_at_lower <= effective_target:
        return {
            "feasible": True,
            "target_ece_ds_m": float(target_ece),
            "ecw_ds_m": float(ecw),
            "lf_required": float(lower_lf),
            "modeled_ece_ss_ds_m": float(ece_at_lower),
            "min_required_lr": float(min_required_lr) if min_required_lr is not None else None,
            "lf_bound_applied": bound_label,
            "min_operational_lf": float(min_lf),
            "max_operational_lf": float(max_lf),
            "ece_at_max_lf_ds_m": ece_at_max,
            "infeasibility_reason": None,
        }

    lo = lower_lf
    hi = max_lf
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        val = steady_state_ece(ecw, mid)
        if val is not None and val <= effective_target:
            hi = mid
        else:
            lo = mid
        if (hi - lo) <= 1e-12:
            break

    solved_lf = float(hi)
    solved_ece = steady_state_ece(ecw, solved_lf)
    return {
        "feasible": True,
        "target_ece_ds_m": float(target_ece),
        "ecw_ds_m": float(ecw),
        "lf_required": solved_lf,
        "modeled_ece_ss_ds_m": float(solved_ece) if solved_ece is not None else None,
        "min_required_lr": float(min_required_lr) if min_required_lr is not None else None,
        "lf_bound_applied": "inversion",
        "min_operational_lf": float(min_lf),
        "max_operational_lf": float(max_lf),
        "ece_at_max_lf_ds_m": ece_at_max,
        "infeasibility_reason": None,
    }


def maas_hoffman_relative_yield_potential(ece_ds_m: float, thresholds: Dict) -> float:
    """
    Theoretical Maas & Hoffman (1977) / FAO-29 Table 4 relative yield potential (%):
        Yr = max(0, min(100, 100 - b * (ECe - ECe_t)))
    For date palm: ECe_t = 4.0 dS/m, b = 3.6 %/(dS/m).
    Returned as screening context ONLY — never an actual crop yield forecast.
    """
    if ece_ds_m < 0:
        raise ValueError("ECe must be nonnegative")
    ece_t = thresholds["ece_t"].value
    slope_b = thresholds["salt_slope_b"].value
    if ece_ds_m <= ece_t:
        return 100.0
    yr = 100.0 - slope_b * (ece_ds_m - ece_t)
    return max(0.0, min(100.0, float(yr)))


def build_yield_potential_comparisons(
    ecw: Optional[float],
    net_demand_l: float,
    efficiency: float,
    thresholds: Dict,
    method: IrrigationMethod | str = IrrigationMethod.drip,
    tree_count: Optional[int] = None,
    baseline_liters: float = 0.0,
) -> List[Dict[str, Any]]:
    """
    Generate theoretical Maas-Hoffman (1977) relative yield-potential screening comparisons
    at 4.0 dS/m (100%, conservative default target), 6.8 dS/m (90%, exploratory review-only),
    and 10.9 dS/m (75%, exploratory review-only).

    Alternative yield-loss targets (6.8 and 10.9 dS/m) are NEVER actionable and always
    carry `exploratory_only=True` and `expert_review_required=True`.
    """
    min_lf = thresholds["min_operational_lf"].value if "min_operational_lf" in thresholds else 0.01
    max_lf = thresholds["max_operational_lf"].value if "max_operational_lf" in thresholds else 0.45

    tiers = [
        {
            "tier_id": "target_100pct",
            "label": "100% theoretical yield-potential threshold (conservative default)",
            "target_ece_ds_m": float(thresholds["ece_t"].value),
            "fao29_table4_yield_pct": 100,
            "is_default_target": True,
            "exploratory_only": False,
        },
        {
            "tier_id": "target_90pct",
            "label": "90% theoretical yield-potential threshold (exploratory, review-only)",
            "target_ece_ds_m": float(thresholds["ece_90"].value),
            "fao29_table4_yield_pct": 90,
            "is_default_target": False,
            "exploratory_only": True,
        },
        {
            "tier_id": "target_75pct",
            "label": "75% theoretical yield-potential threshold (exploratory, review-only)",
            "target_ece_ds_m": float(thresholds["ece_75"].value),
            "fao29_table4_yield_pct": 75,
            "is_default_target": False,
            "exploratory_only": True,
        },
    ]

    min_lr: Optional[float] = None
    lr_infeasible = False
    if ecw is not None:
        try:
            min_lr = leaching_requirement(ecw, method, thresholds)
        except ValueError:
            lr_infeasible = True

    eff_dec = efficiency / 100.0
    rows: List[Dict[str, Any]] = []
    for tier in tiers:
        target_ece = tier["target_ece_ds_m"]
        yr_exact = maas_hoffman_relative_yield_potential(target_ece, thresholds)

        if ecw is None or net_demand_l <= 0 or eff_dec <= 0:
            rows.append(
                {
                    **tier,
                    "maas_hoffman_relative_yield_pct": round(yr_exact, 2),
                    "feasible": False,
                    "lf_required": None,
                    "daily_liters": None,
                    "per_palm_liters": None,
                    "water_saving_pct": None,
                    "modeled_ece_ss_ds_m": None,
                    "infeasibility_reason": "missing_ecw_or_zero_net_demand",
                    "expert_review_required": True,
                    "actionable": False,
                    "disclaimer": YIELD_POTENTIAL_DISCLAIMER,
                }
            )
            continue

        if lr_infeasible:
            rows.append(
                {
                    **tier,
                    "maas_hoffman_relative_yield_pct": round(yr_exact, 2),
                    "feasible": False,
                    "lf_required": None,
                    "daily_liters": None,
                    "per_palm_liters": None,
                    "water_saving_pct": None,
                    "modeled_ece_ss_ds_m": None,
                    "infeasibility_reason": "method_lr_infeasible",
                    "expert_review_required": True,
                    "actionable": False,
                    "disclaimer": YIELD_POTENTIAL_DISCLAIMER,
                }
            )
            continue

        inv = invert_steady_state_ece(
            ecw=ecw,
            target_ece=target_ece,
            min_lf=min_lf,
            max_lf=max_lf,
            min_required_lr=min_lr,
            strict_below=tier["is_default_target"],
        )
        if inv["feasible"] and inv["lf_required"] is not None:
            lf_req = float(inv["lf_required"])
            daily_l = float(net_demand_l / (eff_dec * (1.0 - lf_req)))
            per_palm = (daily_l / tree_count) if tree_count and tree_count > 0 else None
            saving_pct = ((baseline_liters - daily_l) / baseline_liters * 100.0) if baseline_liters > 0 else None
            modeled_ece = inv["modeled_ece_ss_ds_m"]
        else:
            lf_req = None
            daily_l = None
            per_palm = None
            saving_pct = None
            modeled_ece = None

        rows.append(
            {
                **tier,
                "maas_hoffman_relative_yield_pct": round(yr_exact, 2),
                "feasible": bool(inv["feasible"]),
                "lf_required": lf_req,
                "daily_liters": daily_l,
                "per_palm_liters": per_palm,
                "water_saving_pct": saving_pct,
                "modeled_ece_ss_ds_m": modeled_ece,
                "ece_at_max_lf_ds_m": inv.get("ece_at_max_lf_ds_m"),
                "infeasibility_reason": inv.get("infeasibility_reason"),
                # Exploratory yield-loss targets (6.8 and 10.9 dS/m) are ALWAYS review-only and NEVER actionable.
                "expert_review_required": True if tier["exploratory_only"] or not inv["feasible"] else None,
                "actionable": False if tier["exploratory_only"] else None,
                "disclaimer": YIELD_POTENTIAL_DISCLAIMER,
            }
        )

    return rows
