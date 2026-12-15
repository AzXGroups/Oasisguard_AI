"""Phase C: Measurement Intelligence via Common-Random-Numbers decision sensitivity.

Quantifies how eliminating screening uncertainty in each input (ECw, ET0, Kc, application
efficiency) changes modeled candidate feasibility, minimum-water robust volume, and ECe
uncertainty band width — strictly calculated from the Phase B Monte Carlo engine, never
hardcoded.

Does NOT claim formal Expected Value of Perfect Information (EVPI), because no empirical
prior, observation noise model, or economic decision utility function is calibrated.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from ..models import IrrigationMethod
from .uncertainty import (
    UncertaintyConfig,
    run_monte_carlo_uncertainty,
    sample_uncertainty_conditions,
)

NON_EVPI_DISCLAIMER = (
    "Ranked by calculated decision sensitivity under assumed screening distributions "
    "(Common Random Numbers). This is NOT a formal Expected Value of Perfect Information (EVPI) "
    "calculation because no field-calibrated prior, observation model, or farm utility function is assumed."
)

_PARAMETER_META: Dict[str, Dict[str, str]] = {
    "ecw": {
        "parameter": "ecw_ds_m",
        "label_en": "Irrigation-Water Salinity (ECw)",
        "label_ar": "ملوحة مياه الري (ECw)",
        "method_en": "Measure well or irrigation-line water EC with a temperature-compensated handheld EC meter.",
        "method_ar": "قس ملوحة مياه البئر أو خط الري بجهاز قياس ملوحة يدوي مصحح حرارياً إلى 25°م.",
        "farmer_plain_en": (
            "Check your irrigation water salt level (ECw) with a simple handheld water EC meter. "
            "Water salt has the largest modeled impact on how much extra rinsing water your palms need."
        ),
        "farmer_plain_ar": (
            "افحص ملوحة مياه الري (ECw) بجهاز قياس يدوي بسيط؛ فملوحة المياه هي الأكثر تأثيراً "
            "على كمية المياه الإضافية اللازمة لغسل الأملاح بعيداً عن جذور النخيل."
        ),
    },
    "et0": {
        "parameter": "et0_mm_per_day",
        "label_en": "Local Weather / Reference ET₀",
        "label_ar": "الطقس المحلي والبخر المرجعي (ET₀)",
        "method_en": "Use live Open-Meteo local coordinates or an on-farm weather station (temperature, humidity, wind).",
        "method_ar": "استخدم بيانات Open-Meteo المباشرة لإحداثيات مزرعتك أو محطة طقس محلية.",
        "farmer_plain_en": (
            "Update today's local weather forecast for your exact farm location. "
            "Heat and dry wind strongly affect how much water your date palms lose each day."
        ),
        "farmer_plain_ar": (
            "حدّث بيانات الطقس المحلية لإحداثيات مزرعتك؛ فالحرارة والرياح الجافة تؤثران "
            "مباشرة في كمية المياه التي يفقدها النخيل يومياً."
        ),
    },
    "kc": {
        "parameter": "kc",
        "label_en": "Date Palm Crop Coefficient (Kc)",
        "label_ar": "معامل محصول النخيل (Kc)",
        "method_en": "Confirm palm age, canopy size, and seasonal growth stage with an agronomist to refine Kc.",
        "method_ar": "تأكد من عمر النخيل وحجم المجموع الخضري ومرحلة الموسم مع مهندس زراعي لضبط Kc.",
        "farmer_plain_en": (
            "Review your palm size and season with an agricultural advisor so the crop water factor matches your orchard."
        ),
        "farmer_plain_ar": (
            "راجع عمر وحجم النخيل وموسم النمو مع مهندس زراعي لضبط معامل المحصول بما يناسب مزرعتك."
        ),
    },
    "efficiency": {
        "parameter": "application_efficiency_percent",
        "label_en": "Drip Application Efficiency & Uniformity",
        "label_ar": "كفاءة وتجانس شبكة الري بالتنقيط",
        "method_en": "Run a catch-can emitter flow check or read an inline flow meter to measure real delivery efficiency.",
        "method_ar": "أجرِ فحص تصرف النقاطات بالكؤوس أو راجع عداد التدفق لقياس كفاءة الإيصال الفعلية.",
        "farmer_plain_en": (
            "Check emitter flow and clogged drip lines across a few palms. "
            "Knowing how evenly water reaches the roots makes daily watering estimates much more reliable."
        ),
        "farmer_plain_ar": (
            "افحص تصرف النقاطات وانسداد خطوط التنقيط حول عدة نخلات؛ فمعرفة كفاءة وصول المياه "
            "للجذور تجعل تقدير الري اليومي أكثر دقة وموثوقية."
        ),
    },
}

_BLOCKING_GAP_META: Dict[str, Dict[str, str]] = {
    "missing_ecw": {
        "title_en": "Measure Irrigation-Water Salinity (ECw)",
        "title_ar": "قياس ملوحة مياه الري (ECw)",
        "plain_en": (
            "First priority: measure the salt level of your irrigation water (ECw). "
            "Without water salinity, OasisGuard cannot check whether your watering flushes salt safely past palm roots."
        ),
        "plain_ar": (
            "الأولوية الأولى: قياس ملوحة مياه الري (ECw)؛ فبدون معرفة ملوحة المياه لا يمكن للنظام "
            "التحقق مما إذا كان الري يغسل الأملاح بأمان بعيداً عن الجذور."
        ),
    },
    "missing_recent_soil_ece": {
        "title_en": "Dated Laboratory Soil Salinity Test (ECe)",
        "title_ar": "فحص مخبري حديث ومؤرخ لملوحة التربة (ECe)",
        "plain_en": (
            "First priority for your farm: take a dated laboratory soil-paste test (ECe) from the root zone. "
            "Real-farm watering reductions stay withheld until actual soil salt is confirmed."
        ),
        "plain_ar": (
            "الأولوية الأولى لمزرعتك: إجراء فحص مخبري حديث ومؤرخ لملوحة التربة (ECe) من منطقة الجذور؛ "
            "حيث تبقى توصيات خفض الري محجوبة للمزارع الحقيقية حتى تأكيد ملوحة التربة الفعلية."
        ),
    },
    "missing_ece_timestamp": {
        "title_en": "Record Soil Sample Date (ECe)",
        "title_ar": "تسجيل تاريخ عينة فحص التربة (ECe)",
        "plain_en": (
            "Add the sampling date for your soil laboratory test so OasisGuard can verify the reading is recent (within 30 days)."
        ),
        "plain_ar": (
            "أضف تاريخ أخذ عينة فحص التربة المخبري ليتمكن النظام من التحقق من حداثة القراءة (خلال 30 يوماً)."
        ),
    },
    "stale_ece_readings": {
        "title_en": "Refresh Older Soil Salinity Lab Test (ECe)",
        "title_ar": "تحديث فحص ملوحة التربة المخبري القديم (ECe)",
        "plain_en": (
            "Your last soil salinity test is older than 30 days. Collect a fresh root-zone soil sample before reducing irrigation."
        ),
        "plain_ar": (
            "آخر فحص لملوحة التربة أقدم من 30 يوماً؛ يُنصح بأخذ عينة تربة جديدة من منطقة الجذور قبل خفض الري."
        ),
    },
    "missing_drainage_evidence": {
        "title_en": "Confirm Field Drainage Conditions",
        "title_ar": "تأكيد حالة الصرف الميداني",
        "plain_en": (
            "Confirm that water drains freely below the palm root zone (no waterlogging or hardpan) before cutting irrigation volume."
        ),
        "plain_ar": (
            "تأكد من تصريف المياه بحرية أسفل منطقة الجذور (دون تغدق أو طبقة صماء) قبل تقليل كمية الري."
        ),
    },
    "uncalibrated_ec_bulk": {
        "title_en": "Calibrate Soil Sensor Against Lab ECe",
        "title_ar": "معايرة مستشعر التربة مقابل فحص ECe المخبري",
        "plain_en": (
            "Raw soil probe readings cannot replace a lab soil-paste test (ECe) until calibrated for your soil texture and moisture."
        ),
        "plain_ar": (
            "قراءة المستشعر الخام للتربة لا تغني عن فحص العجينة المشبعة المخبري (ECe) إلا بعد معايرتها لنوع تربتك ورطوبتها."
        ),
    },
}


def _select_reference_candidate_id(mc_result: Dict[str, Any]) -> Optional[str]:
    cands = mc_result.get("candidates") or []
    by_id = {c["option_id"]: c for c in cands if isinstance(c, dict) and c.get("option_id")}
    if "S2_target" in by_id:
        return "S2_target"
    rob = mc_result.get("min_water_robust_alternative")
    if isinstance(rob, dict) and rob.get("option_id") in by_id:
        return str(rob["option_id"])
    if "S0" in by_id and by_id["S0"].get("daily_liters", 0) > 0:
        return "S0"
    frontier = [c for c in cands if c.get("source") == "frontier"]
    if frontier:
        return str(frontier[len(frontier) // 2]["option_id"])
    return str(cands[0]["option_id"]) if cands else None


def _band_width(row: Optional[Dict[str, Any]]) -> Optional[float]:
    if not row:
        return None
    p05 = row.get("ece_ss_p05_ds_m")
    p95 = row.get("ece_ss_p95_ds_m")
    if p05 is None or p95 is None:
        return None
    return max(0.0, float(p95) - float(p05))


def run_measurement_intelligence(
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
    baseline_mc: Optional[Dict[str, Any]],
    tree_count: Optional[int] = None,
    baseline_liters: float = 0.0,
    config: Optional[UncertaintyConfig] = None,
) -> Dict[str, Any]:
    """
    Calculate per-input decision sensitivity using identical Common Random Numbers samples
    and rank the highest-impact measurements without hardcoded priorities.
    """
    cfg = config or UncertaintyConfig()

    # 1. Identify actual blocking evidence gaps (ordered by operational blocking priority)
    base_missing = set((baseline_assessment.get("risk") or {}).get("missing_evidence") or [])
    real_farm_missing = set(deterministic_selection.get("missing_real_farm_evidence") or [])
    is_real_farm = not bool(deterministic_selection.get("is_synthetic_demo", True))

    gap_keys_ordered: List[str] = []
    if "missing_ecw" in base_missing:
        gap_keys_ordered.append("missing_ecw")
    if "uncalibrated_ec_bulk" in base_missing:
        gap_keys_ordered.append("uncalibrated_ec_bulk")
    if "missing_ece_timestamp" in base_missing:
        gap_keys_ordered.append("missing_ece_timestamp")
    if "stale_ece_readings" in base_missing:
        gap_keys_ordered.append("stale_ece_readings")
    if is_real_farm and "missing_recent_soil_ece" in real_farm_missing:
        gap_keys_ordered.append("missing_recent_soil_ece")
    if is_real_farm and "missing_drainage_evidence" in real_farm_missing:
        gap_keys_ordered.append("missing_drainage_evidence")

    blocking_gaps = [
        {
            "gap_id": g,
            **_BLOCKING_GAP_META[g],
        }
        for g in gap_keys_ordered
        if g in _BLOCKING_GAP_META
    ]

    # 2. Calculate continuous parameter decision sensitivity when Monte Carlo is available
    sensitivity_ranking: List[Dict[str, Any]] = []
    ref_cand_id: Optional[str] = None

    if (
        ecw is not None
        and baseline_mc is not None
        and baseline_mc.get("available")
        and area_m2 > 0
        and (et0_mm * kc - effective_rain_mm) > 0
        and fixed_candidates
    ):
        base_samples = sample_uncertainty_conditions(ecw, et0_mm, kc, efficiency, cfg)
        base_eval = run_monte_carlo_uncertainty(
            ecw=ecw,
            et0_mm=et0_mm,
            kc=kc,
            effective_rain_mm=effective_rain_mm,
            efficiency=efficiency,
            area_m2=area_m2,
            method=method,
            thresholds=thresholds,
            fixed_candidates=fixed_candidates,
            deterministic_selection=deterministic_selection,
            baseline_assessment=baseline_assessment,
            tree_count=tree_count,
            baseline_liters=baseline_liters,
            config=cfg,
            samples_override=base_samples,
        )
        ref_cand_id = _select_reference_candidate_id(base_eval)
        base_by_id = {c["option_id"]: c for c in (base_eval.get("candidates") or [])}
        base_ref = base_by_id.get(ref_cand_id) if ref_cand_id else None
        base_ref_sat = float(base_ref["constraint_satisfaction_fraction"]) if base_ref else 0.0
        base_ref_width = _band_width(base_ref)
        base_rob = base_eval.get("min_water_robust_alternative")
        base_rob_l = float(base_rob["daily_liters"]) if base_rob else None

        nominals = {
            "ecw": float(ecw),
            "et0": float(et0_mm),
            "kc": float(kc),
            "efficiency": float(efficiency),
        }

        raw_rows: List[Dict[str, Any]] = []
        n = len(base_samples["ecw"])

        for sample_key, nominal_val in nominals.items():
            cf_samples = dict(base_samples)
            cf_samples[sample_key] = np.full(n, nominal_val, dtype=np.float64)

            cf_eval = run_monte_carlo_uncertainty(
                ecw=ecw,
                et0_mm=et0_mm,
                kc=kc,
                effective_rain_mm=effective_rain_mm,
                efficiency=efficiency,
                area_m2=area_m2,
                method=method,
                thresholds=thresholds,
                fixed_candidates=fixed_candidates,
                deterministic_selection=deterministic_selection,
                baseline_assessment=baseline_assessment,
                tree_count=tree_count,
                baseline_liters=baseline_liters,
                config=cfg,
                samples_override=cf_samples,
            )
            cf_by_id = {c["option_id"]: c for c in (cf_eval.get("candidates") or [])}
            cf_ref = cf_by_id.get(ref_cand_id) if ref_cand_id else None
            cf_ref_sat = float(cf_ref["constraint_satisfaction_fraction"]) if cf_ref else 0.0
            cf_ref_width = _band_width(cf_ref)
            cf_rob = cf_eval.get("min_water_robust_alternative")
            cf_rob_l = float(cf_rob["daily_liters"]) if cf_rob else None

            sat_gain_pct = round((cf_ref_sat - base_ref_sat) * 100.0, 2)
            width_reduction = (
                round(base_ref_width - cf_ref_width, 3)
                if (base_ref_width is not None and cf_ref_width is not None)
                else 0.0
            )
            feasibility_unlocked = (base_rob_l is None) and (cf_rob_l is not None)
            if base_rob_l is not None and cf_rob_l is not None:
                vol_reduction_l = round(base_rob_l - cf_rob_l, 1)
            else:
                vol_reduction_l = 0.0

            # Strictly calculated composite sensitivity score (zero hardcoded parameter biases)
            score = (
                (100.0 if feasibility_unlocked else 0.0)
                + max(0.0, vol_reduction_l) / 50.0
                + max(0.0, sat_gain_pct) * 1.5
                + max(0.0, width_reduction) * 10.0
            )
            meta = _PARAMETER_META[sample_key]
            raw_rows.append(
                {
                    "sample_key": sample_key,
                    "parameter": meta["parameter"],
                    "label_en": meta["label_en"],
                    "label_ar": meta["label_ar"],
                    "measurement_method_en": meta["method_en"],
                    "measurement_method_ar": meta["method_ar"],
                    "farmer_plain_en": meta["farmer_plain_en"],
                    "farmer_plain_ar": meta["farmer_plain_ar"],
                    "decision_sensitivity_score": round(score, 2),
                    "feasibility_unlocked": feasibility_unlocked,
                    "robust_volume_reduction_l": vol_reduction_l,
                    "satisfaction_gain_pct": sat_gain_pct,
                    "ece_band_width_reduction_ds_m": width_reduction,
                    "cf_min_water_robust_l": round(cf_rob_l, 1) if cf_rob_l is not None else None,
                }
            )

        raw_rows.sort(key=lambda r: (-r["decision_sensitivity_score"], r["parameter"]))
        for idx, row in enumerate(raw_rows, start=1):
            row["rank"] = idx
            sensitivity_ranking.append(row)

    # 3. Highest-priority farmer-facing recommendation (blocking evidence gap first, else top calculated sensitivity)
    if blocking_gaps:
        top_gap = blocking_gaps[0]
        top_priority = {
            "source": "blocking_evidence_gap",
            "id": top_gap["gap_id"],
            "title_en": top_gap["title_en"],
            "title_ar": top_gap["title_ar"],
            "plain_en": top_gap["plain_en"],
            "plain_ar": top_gap["plain_ar"],
        }
    elif sensitivity_ranking:
        top_param = sensitivity_ranking[0]
        top_priority = {
            "source": "calculated_decision_sensitivity",
            "id": top_param["parameter"],
            "title_en": top_param["label_en"],
            "title_ar": top_param["label_ar"],
            "plain_en": top_param["farmer_plain_en"],
            "plain_ar": top_param["farmer_plain_ar"],
            "decision_sensitivity_score": top_param["decision_sensitivity_score"],
            "robust_volume_reduction_l": top_param["robust_volume_reduction_l"],
            "satisfaction_gain_pct": top_param["satisfaction_gain_pct"],
            "ece_band_width_reduction_ds_m": top_param["ece_band_width_reduction_ds_m"],
        }
    else:
        top_priority = {
            "source": "general_guidance",
            "id": "missing_core_inputs",
            "title_en": "Confirm Irrigation Water Salinity & Daily Volume",
            "title_ar": "تأكيد ملوحة مياه الري والكمية اليومية",
            "plain_en": "Enter irrigation-water salinity (ECw) and daily watering volume to rank which measurement helps most.",
            "plain_ar": "أدخل ملوحة مياه الري (ECw) وكمية الري اليومية لترتيب أكثر القياسات فائدة لقرارك.",
        }

    return {
        "available": bool(sensitivity_ranking or blocking_gaps),
        "formal_evpi_claimed": False,
        "methodology_disclaimer": NON_EVPI_DISCLAIMER,
        "reference_candidate_id": ref_cand_id,
        "blocking_evidence_gaps": blocking_gaps,
        "parameter_sensitivity_ranking": sensitivity_ranking,
        "top_priority_measurement": top_priority,
    }
