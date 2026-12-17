from typing import Any, Dict, List, Optional
from ..agronomy.leaching import (
    LOCALIZED_DRIP_LIMITATION,
    invert_steady_state_ece,
    leaching_requirement,
    steady_state_ece,
)
from ..agronomy.salinity_rules import assess_salt_risk, resolve_application_efficiency
from ..models import IrrigationMethod, ProvenanceTag, ScenarioComparison, Schedule


def build_target_inversion_candidate(
    farm_profile: Dict,
    net_demand_l: float,
    efficiency: float,
    ecw: Optional[float],
    thresholds: Dict,
    target_ece: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Numerically invert steady_state_ece(ecw, lf) < target_ece (default conservative
    agronomic target ECe_t = 4.0 dS/m) while respecting the irrigation method's FAO-29
    minimum LR and operational leaching bounds [min_operational_lf, max_operational_lf].
    """
    resolved_eff = resolve_application_efficiency(
        farm_profile, thresholds, explicit_efficiency=efficiency
    )
    resolved_target = float(target_ece if target_ece is not None else thresholds["ece_t"].value)
    min_lf = float(thresholds["min_operational_lf"].value) if "min_operational_lf" in thresholds else 0.01
    max_lf = float(thresholds["max_operational_lf"].value) if "max_operational_lf" in thresholds else 0.45
    method = farm_profile.get("irrigation_method", IrrigationMethod.drip)
    resolved_method = method if isinstance(method, IrrigationMethod) else IrrigationMethod(method)

    if ecw is None or net_demand_l <= 0:
        return {
            "feasible": False,
            "target_ece_ds_m": resolved_target,
            "ecw_ds_m": ecw,
            "lf_required": None,
            "daily_liters": None,
            "modeled_ece_ss_ds_m": None,
            "min_required_lr": None,
            "min_operational_lf": min_lf,
            "max_operational_lf": max_lf,
            "infeasibility_reason": "missing_ecw_or_zero_net_demand",
            "schedule": None,
        }

    try:
        min_lr = leaching_requirement(ecw, resolved_method, thresholds)
    except ValueError:
        return {
            "feasible": False,
            "target_ece_ds_m": resolved_target,
            "ecw_ds_m": float(ecw),
            "lf_required": None,
            "daily_liters": None,
            "modeled_ece_ss_ds_m": None,
            "min_required_lr": None,
            "min_operational_lf": min_lf,
            "max_operational_lf": max_lf,
            "infeasibility_reason": "method_lr_infeasible",
            "schedule": None,
        }

    inv = invert_steady_state_ece(
        ecw=ecw,
        target_ece=resolved_target,
        min_lf=min_lf,
        max_lf=max_lf,
        min_required_lr=min_lr,
        strict_below=True,
    )

    if not inv["feasible"] or inv["lf_required"] is None:
        return {
            **inv,
            "daily_liters": None,
            "schedule": None,
        }

    lf_req = float(inv["lf_required"])
    vol_target = float(net_demand_l / ((resolved_eff / 100.0) * (1.0 - lf_req)))
    schedule = Schedule(
        schedule_id="S2_target",
        name_key="Target-inverted ECe <= 4.0 dS/m candidate",
        daily_liters=vol_target,
        lr_used=min_lr,
        lf_assumed=lf_req,
        provenance=ProvenanceTag.modeled_rule,
    )
    return {
        **inv,
        "daily_liters": vol_target,
        "schedule": schedule,
    }


def build_candidates(
    farm_profile: Dict,
    et0_mm: float,
    kc: float,
    rain_mm: float,
    efficiency: float,
    ecw: Optional[float],
    thresholds: Dict,
) -> List[Schedule]:
    """
    Build S0 (Baseline), S1 (ET-matched), S2 (FAO-29 reference leaching),
    and S2_target (numerical inversion of steady-state ECe closure to ECe_t = 4.0 dS/m
    when operationally feasible within LR and max_operational_lf bounds).
    """
    area = farm_profile.get("area_m2", 1000.0)
    baseline_l = farm_profile.get("baseline_daily_liters", 0.0)
    resolved_eff = resolve_application_efficiency(
        farm_profile, thresholds, explicit_efficiency=efficiency
    )

    etc_mm = et0_mm * kc
    pe_mm = max(0.0, rain_mm)
    net_mm = max(0.0, etc_mm - pe_mm)
    net_demand_l = net_mm * area

    gross_mm_s1 = net_mm / (resolved_eff / 100.0)
    vol_s1 = gross_mm_s1 * area

    candidates = [
        Schedule(
            schedule_id="S0",
            name_key="Grower Baseline",
            daily_liters=baseline_l,
            lr_used=0.0,
            lf_assumed=0.0,
            provenance=ProvenanceTag.grower_manual,
        ),
        Schedule(
            schedule_id="S1",
            name_key="ET-Matched (No Leaching)",
            daily_liters=vol_s1,
            lr_used=0.0,
            lf_assumed=0.0,
            provenance=ProvenanceTag.modeled_rule,
        ),
    ]

    if ecw is not None:
        method = farm_profile.get("irrigation_method", IrrigationMethod.drip)
        try:
            lr = leaching_requirement(ecw, method, thresholds)
            gross_mm_s2 = net_mm / ((resolved_eff / 100.0) * (1.0 - lr))
            vol_s2 = gross_mm_s2 * area
            candidates.append(
                Schedule(
                    schedule_id="S2",
                    name_key="FAO-29 reference leaching candidate",
                    daily_liters=vol_s2,
                    lr_used=lr,
                    lf_assumed=lr,
                    provenance=ProvenanceTag.modeled_rule,
                )
            )
        except ValueError:
            pass

        inv_res = build_target_inversion_candidate(
            farm_profile=farm_profile,
            net_demand_l=net_demand_l,
            efficiency=resolved_eff,
            ecw=ecw,
            thresholds=thresholds,
        )
        if inv_res.get("feasible") and inv_res.get("schedule") is not None:
            candidates.append(inv_res["schedule"])

    return candidates


def assess_baseline_schedule(
    baseline: Schedule,
    farm_profile: Dict,
    readings: List,
    ecw: Optional[float],
    thresholds: Dict,
) -> Dict:
    """
    Calculate modeled leaching fraction and steady-state ECe for the grower baseline (S0)
    when sufficient water, crop-demand, and salinity inputs exist, explicitly exposing assumptions.
    """
    trees = farm_profile.get("tree_count")
    efficiency = resolve_application_efficiency(farm_profile, thresholds)
    synced_profile = dict(farm_profile or {})
    synced_profile["irrigation_efficiency"] = efficiency
    etc_l = synced_profile.get("net_demand_l", 0.0)

    assumptions = [
        "Baseline modeled salinity assumes steady-state salt equilibrium (FAO-29 40-30-20-10 uptake).",
        f"Assumed application efficiency: {efficiency:.1f}% separates application losses from root-zone infiltration.",
        "Actual subsurface drainage below the root zone is unmeasured.",
    ]

    if baseline.daily_liters <= 0 or etc_l <= 0:
        risk = assess_salt_risk(
            synced_profile,
            readings,
            ecw if baseline.daily_liters > 0 else None,
            baseline.daily_liters if baseline.daily_liters > 0 else None,
            etc_l if etc_l > 0 else None,
            thresholds,
        )
        return {
            "schedule_id": baseline.schedule_id,
            "daily_liters": baseline.daily_liters,
            "per_palm_liters": (baseline.daily_liters / trees) if trees and trees > 0 else None,
            "risk": risk.model_dump(),
            "assumptions": assumptions,
            "sufficient_inputs": False,
        }

    risk = assess_salt_risk(
        synced_profile,
        readings,
        ecw,
        baseline.daily_liters,
        etc_l,
        thresholds,
    )
    sufficient = (ecw is not None) and (etc_l > 0) and (baseline.daily_liters > 0)
    return {
        "schedule_id": baseline.schedule_id,
        "daily_liters": baseline.daily_liters,
        "per_palm_liters": (baseline.daily_liters / trees) if trees and trees > 0 else None,
        "risk": risk.model_dump(),
        "assumptions": assumptions,
        "sufficient_inputs": sufficient,
    }


def compare_scenarios(
    baseline: Schedule,
    candidate: Schedule,
    farm_profile: Dict,
    readings: List,
    ecw: Optional[float],
    thresholds: Dict,
) -> ScenarioComparison:
    """
    Compare a candidate schedule against a baseline, enforcing H2 water-salinity trade-off checks
    and exposing unverified constants, assumptions, and limitations.
    """
    trees = farm_profile.get("tree_count")
    efficiency = resolve_application_efficiency(farm_profile, thresholds)
    synced_profile = dict(farm_profile or {})
    synced_profile["irrigation_efficiency"] = efficiency
    etc_l = synced_profile.get(
        "net_demand_l",
        candidate.daily_liters * (1.0 - candidate.lf_assumed) * (efficiency / 100.0),
    )

    risk = assess_salt_risk(
        synced_profile,
        readings,
        ecw,
        candidate.daily_liters,
        etc_l,
        thresholds,
    )

    if ecw is not None and etc_l > 0 and baseline.daily_liters > 0 and candidate.daily_liters < baseline.daily_liters:
        baseline_inf = baseline.daily_liters * (efficiency / 100.0)
        if baseline_inf > etc_l:
            baseline_lf = (baseline_inf - etc_l) / baseline_inf
            baseline_ece_ss = steady_state_ece(ecw, baseline_lf)
        else:
            baseline_ece_ss = None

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

    unverified = [key for key, entry in thresholds.items() if not entry.verified]

    saving_pct = None
    if baseline.daily_liters > 0:
        saving_pct = (baseline.daily_liters - candidate.daily_liters) / baseline.daily_liters * 100.0

    method = synced_profile.get("irrigation_method", IrrigationMethod.drip)
    resolved_method = method if isinstance(method, IrrigationMethod) else IrrigationMethod(method)
    limitations = [
        "Not a validated yield prediction or verified water savings.",
        "Steady-state screening does not capture transient salt dynamics or soil texture heterogeneity.",
        "Actual drainage below the root zone is unmeasured.",
    ]
    if resolved_method in (IrrigationMethod.drip, IrrigationMethod.bubbler):
        limitations.append(LOCALIZED_DRIP_LIMITATION)

    return ScenarioComparison(
        baseline_id=baseline.schedule_id,
        candidate_id=candidate.schedule_id,
        daily_liters_baseline=baseline.daily_liters,
        daily_liters_candidate=candidate.daily_liters,
        water_saving_pct=saving_pct,
        risk=risk,
        per_palm_liters=candidate.daily_liters / trees if trees and trees > 0 else None,
        unverified_constants=unverified,
        assumptions=[
            "Steady-state soil salinity assumed (FAO-29 40-30-20-10 root-zone profile).",
            "FAO-56 single crop coefficient model (ETc = Kc * ET0).",
            f"Assumed application efficiency: {efficiency:.1f}% (separates losses from infiltrated water).",
        ],
        limitations=limitations,
    )


def select_recommendations(
    comparisons: List[ScenarioComparison],
    frontier_evaluated: List[Dict],
    baseline_assessment: Dict,
    net_demand_l: float,
    efficiency: float,
    ecw: Optional[float],
    scenario_origin: str = "synthetic_demonstration",
    has_recent_ece: bool = False,
    drainage_evidence_confirmed: bool = False,
) -> Dict:
    """
    Evaluate feasible irrigation alternatives across BOTH named candidates (S1/S2/S2_target)
    and the trade-off frontier, respecting expert_review_required, crop demand,
    salinity constraints, and evidence requirements.

    Strictly separates synthetic demonstration screening statuses from real-farm advisory
    statuses: for non-synthetic (real-farm) runs, no irrigation alternative may be
    classified as `actionable` when recent laboratory soil ECe or field drainage evidence
    is missing.
    """
    baseline_risk = baseline_assessment.get("risk", {})
    baseline_level = baseline_risk.get("level")
    baseline_liters = float(baseline_assessment.get("daily_liters") or 0.0)
    eff_dec = efficiency / 100.0

    is_simulated_telemetry = str(scenario_origin) == "simulated_telemetry"
    is_synthetic_demo = str(scenario_origin) in ("synthetic_demonstration", "simulated_telemetry")
    advisory_context = (
        "simulated_telemetry"
        if is_simulated_telemetry
        else ("synthetic_demonstration" if is_synthetic_demo else "real_farm_advisory")
    )

    missing_real_farm_evidence: List[str] = []
    if not is_synthetic_demo:
        if not has_recent_ece:
            missing_real_farm_evidence.append("missing_recent_soil_ece")
        if not drainage_evidence_confirmed:
            missing_real_farm_evidence.append("missing_drainage_evidence")
    real_farm_evidence_blocked = (not is_synthetic_demo) and bool(missing_real_farm_evidence)

    demo_status_note = (
        "SIMULATED TELEMETRY screening status only — generated by the Virtual Field Station ESP32 prototype, not physical sensors or a real-farm irrigation prescription."
        if is_simulated_telemetry
        else (
            "Synthetic demonstration screening status only — not a real-farm irrigation prescription."
            if is_synthetic_demo
            else None
        )
    )

    # If core crop-demand or irrigation-water salinity evidence is missing, withhold all options
    if net_demand_l <= 0 or ecw is None:
        return {
            "advisory_context": advisory_context,
            "is_synthetic_demo": is_synthetic_demo,
            "demo_status_note": demo_status_note,
            "missing_real_farm_evidence": missing_real_farm_evidence,
            "feasible_alternatives": [],
            "best_feasible_alternative": None,
            "actionable_recommendation": None,
            "recommendation_status": "none_feasible",
            "recommended_candidate_id": None,
            "warning": (
                "No feasible irrigation alternative evaluated: positive net crop demand and irrigation-water ECw are required."
            ),
        }

    feasible: List[Dict] = []
    seen_ids = set()

    for comp in comparisons:
        infiltrated = comp.daily_liters_candidate * eff_dec
        meets_demand = (infiltrated + 1e-6) >= net_demand_l
        lvl = comp.risk.level.value if hasattr(comp.risk.level, "value") else str(comp.risk.level)
        is_feasible = (lvl == "low") and meets_demand
        if is_feasible:
            # Real farms missing recent soil ECe or drainage evidence CANNOT be actionable.
            review_req = (
                comp.risk.expert_review_required
                or (baseline_liters <= 0)
                or real_farm_evidence_blocked
            )
            # If baseline is already low risk, adding more water than baseline is not an actionable improvement
            is_actionable = (not review_req) and not (
                baseline_level == "low" and comp.daily_liters_candidate > baseline_liters + 1e-6
            )
            entry = {
                "option_id": comp.candidate_id,
                "source": "candidate",
                "leaching_fraction": comp.risk.lf,
                "daily_liters": comp.daily_liters_candidate,
                "per_palm_liters": comp.per_palm_liters,
                "water_saving_pct": comp.water_saving_pct,
                "modeled_ece_ss": comp.risk.ece_projected_ds_m,
                "risk_level": lvl,
                "expert_review_required": review_req,
                "actionable": is_actionable,
                "fired_rules": list(comp.risk.fired_rules),
                "fired_rule_keys": list(comp.risk.fired_rule_keys),
            }
            if real_farm_evidence_blocked:
                block_msg = (
                    "Real-farm actionable approval withheld: recent soil ECe measurement and/or "
                    "confirmed subsurface drainage evidence are missing."
                )
                if block_msg not in entry["fired_rules"]:
                    entry["fired_rules"].append(block_msg)
                    entry["fired_rule_keys"].append({"key": "rule_real_farm_evidence_required", "params": {}})
            feasible.append(entry)
            seen_ids.add(entry["option_id"])

    for f_pt in frontier_evaluated:
        if not f_pt.get("feasible"):
            continue
        review_req = (
            bool(f_pt.get("expert_review_required"))
            or (baseline_liters <= 0)
            or real_farm_evidence_blocked
        )
        is_actionable = (not review_req) and not (
            baseline_level == "low" and f_pt["daily_liters"] > baseline_liters + 1e-6
        )
        entry = dict(f_pt)
        entry["expert_review_required"] = review_req
        entry["actionable"] = is_actionable
        if real_farm_evidence_blocked:
            fr = list(entry.get("fired_rules") or [])
            fk = list(entry.get("fired_rule_keys") or [])
            block_msg = (
                "Real-farm actionable approval withheld: recent soil ECe measurement and/or "
                "confirmed subsurface drainage evidence are missing."
            )
            if block_msg not in fr:
                fr.append(block_msg)
                fk.append({"key": "rule_real_farm_evidence_required", "params": {}})
            entry["fired_rules"] = fr
            entry["fired_rule_keys"] = fk
        if entry["option_id"] not in seen_ids:
            feasible.append(entry)
            seen_ids.add(entry["option_id"])

    feasible.sort(key=lambda x: (round(x["daily_liters"], 4), 0 if x["source"] == "candidate" else 1))
    best_feasible = feasible[0] if feasible else None

    actionable_list = [x for x in feasible if x["actionable"]]
    # Prefer named candidates (e.g. S2 / S2_target) over frontier points at identical volume
    actionable_list.sort(key=lambda x: (round(x["daily_liters"], 4), 0 if x["source"] == "candidate" else 1))
    actionable = actionable_list[0] if actionable_list else None

    if actionable is not None:
        return {
            "advisory_context": advisory_context,
            "is_synthetic_demo": is_synthetic_demo,
            "demo_status_note": demo_status_note,
            "missing_real_farm_evidence": missing_real_farm_evidence,
            "feasible_alternatives": feasible,
            "best_feasible_alternative": best_feasible,
            "actionable_recommendation": actionable,
            "recommendation_status": "actionable",
            "recommended_candidate_id": actionable["option_id"],
            "warning": None,
        }

    if best_feasible is not None:
        warn_msg = (
            "Potentially feasible modeled alternatives exist, but real-farm actionable approval is "
            "withheld until recent laboratory soil ECe and field drainage conditions are confirmed."
            if real_farm_evidence_blocked
            else (
                "Potentially feasible modeled alternatives exist on the trade-off frontier, "
                "but an actionable recommendation is withheld pending agronomic review."
            )
        )
        return {
            "advisory_context": advisory_context,
            "is_synthetic_demo": is_synthetic_demo,
            "demo_status_note": demo_status_note,
            "missing_real_farm_evidence": missing_real_farm_evidence,
            "feasible_alternatives": feasible,
            "best_feasible_alternative": best_feasible,
            "actionable_recommendation": None,
            "recommendation_status": "feasible_requires_review",
            "recommended_candidate_id": None,
            "warning": warn_msg,
        }

    return {
        "advisory_context": advisory_context,
        "is_synthetic_demo": is_synthetic_demo,
        "demo_status_note": demo_status_note,
        "missing_real_farm_evidence": missing_real_farm_evidence,
        "feasible_alternatives": [],
        "best_feasible_alternative": None,
        "actionable_recommendation": None,
        "recommendation_status": "none_feasible",
        "recommended_candidate_id": None,
        "warning": "No feasible low-risk irrigation alternative identified; seek agronomic review.",
    }
