from typing import Dict, List, Optional
import numpy as np
import pandas as pd

from ..agronomy.leaching import steady_state_ece
from ..agronomy.salinity_rules import assess_salt_risk, resolve_application_efficiency


def calculate_tradeoff_frontier(
    ecw: float,
    etc_l: float,
    efficiency: float,
    area_m2: float,
    lf_range: List[float] = None,
) -> pd.DataFrame:
    """
    Generate a frontier of Water Volume vs. Modeled ECe.
    """
    if lf_range is None:
        lf_range = list(np.linspace(0.05, 0.45, 20))

    data = []
    eff_dec = efficiency / 100.0

    for lf in lf_range:
        vol = etc_l / (eff_dec * (1.0 - lf))
        ece_ss = steady_state_ece(ecw, lf)
        data.append(
            {
                "leaching_fraction": float(lf),
                "daily_liters": float(vol),
                "modeled_ece_ss": float(ece_ss) if ece_ss is not None else None,
            }
        )

    return pd.DataFrame(data)


def evaluate_tradeoff_frontier(
    ecw: float,
    etc_l: float,
    efficiency: float,
    area_m2: float,
    farm_profile: Dict,
    readings: List,
    thresholds: Dict,
    baseline_liters: float = 0.0,
    baseline_ece_ss: Optional[float] = None,
    lf_range: List[float] = None,
) -> List[Dict]:
    """
    Evaluate each point on the leaching frontier against crop water demand,
    salinity risk rubric, H2 trade-off rules, and expert_review_required gating.
    Uses a synchronized application efficiency across volume calculation and salt-risk screening.
    """
    resolved_eff = resolve_application_efficiency(
        farm_profile, thresholds, explicit_efficiency=efficiency
    )
    synced_profile = dict(farm_profile or {})
    synced_profile["irrigation_efficiency"] = resolved_eff
    synced_profile["efficiency_percent"] = resolved_eff

    max_lf = float(thresholds["max_operational_lf"].value) if "max_operational_lf" in thresholds else 0.45
    if lf_range is None:
        lf_range = list(np.linspace(0.05, max_lf, 20))

    df = calculate_tradeoff_frontier(ecw, etc_l, resolved_eff, area_m2, lf_range=lf_range)
    trees = synced_profile.get("tree_count")
    eff_dec = resolved_eff / 100.0
    evaluated: List[Dict] = []

    for row in df.to_dict(orient="records"):
        lf = float(row["leaching_fraction"])
        vol = float(row["daily_liters"])
        infiltrated = vol * eff_dec

        risk = assess_salt_risk(
            synced_profile,
            readings,
            ecw,
            vol,
            etc_l,
            thresholds,
        )

        # H2 check against grower baseline when baseline > 0
        if baseline_liters > 0 and vol < baseline_liters:
            raises_salt = (
                (risk.ece_projected_ds_m is None and baseline_ece_ss is not None)
                or (
                    risk.ece_projected_ds_m is not None
                    and baseline_ece_ss is not None
                    and risk.ece_projected_ds_m > baseline_ece_ss + 1e-6
                )
            )
            if raises_salt:
                risk.expert_review_required = True
                msg = "Water reduction increases modeled root-zone ECe compared to the baseline schedule."
                if msg not in risk.fired_rules:
                    risk.fired_rules.append(msg)
                    risk.fired_rule_keys.append({"key": "rule_tradeoff_warning", "params": {}})

        meets_demand = (etc_l > 0) and ((infiltrated + 1e-6) >= etc_l)
        feasible = (risk.level == "low") and meets_demand
        actionable = feasible and (not risk.expert_review_required)
        saving_pct = ((baseline_liters - vol) / baseline_liters * 100.0) if baseline_liters > 0 else None

        evaluated.append(
            {
                "option_id": f"Frontier (LF={lf * 100:.0f}%)",
                "source": "frontier",
                "leaching_fraction": lf,
                "daily_liters": vol,
                "per_palm_liters": (vol / trees) if trees and trees > 0 else None,
                "water_saving_pct": saving_pct,
                "modeled_ece_ss": risk.ece_projected_ds_m,
                "risk_level": risk.level.value if hasattr(risk.level, "value") else str(risk.level),
                "feasible": feasible,
                "expert_review_required": risk.expert_review_required,
                "actionable": actionable,
                "fired_rules": risk.fired_rules,
                "fired_rule_keys": risk.fired_rule_keys,
            }
        )

    return evaluated
