"""Pure-Python Farmer Mode presentation helpers enforcing scientific guardrails."""

from __future__ import annotations

from typing import Any, Dict, Literal, MutableMapping, Sequence

from oasisguard.i18n import t


def navigate_workspace_page(
    state: MutableMapping[str, Any],
    nav_key: str,
    target_page: str,
    valid_pages: Sequence[str],
) -> bool:
    """Safely update a Streamlit radio navigation key to a valid target page."""
    if target_page not in valid_pages:
        return False
    state[nav_key] = target_page
    return True


def build_farmer_summary(
    analysis_result: Dict[str, Any],
    inputs: Dict[str, Any],
    profile: Dict[str, Any],
    weather_meta: Dict[str, Any] | None = None,
    lang: Literal["en", "ar"] = "en",
) -> Dict[str, Any]:
    """
    Translate deterministic engine outputs into plain-language Farmer Mode cards.
    Strictly preserves all recommendation_status and expert_review_required guardrails:
    never labels a schedule safe or recommended unless recommendation_status == 'actionable'.
    """
    opt = analysis_result.get("v04_optimization") or {}
    crop = analysis_result.get("crop") or {}
    baseline = opt.get("baseline_assessment") or {}
    baseline_risk = baseline.get("risk") or {}

    raw_lvl = baseline_risk.get("level", "insufficient_evidence")
    salinity_level = raw_lvl.value if hasattr(raw_lvl, "value") else str(raw_lvl)
    rec_status = opt.get("recommendation_status", "none_feasible")
    actionable = opt.get("actionable_recommendation")
    best_feasible = opt.get("best_feasible_alternative")

    gross_l = float(crop.get("gross_volume_l_per_day") or 0.0)
    trees = int(inputs.get("tree_count") or 1)
    per_palm_l = gross_l / max(1, trees)
    baseline_l = float(inputs.get("reported_irrigation_l_per_day") or 0.0)

    # Modeled water difference is shown ONLY when a low-risk alternative exists and uses less water than baseline
    modeled_saving_l: float | None = None
    modeled_saving_pct: float | None = None
    ref_option = actionable or best_feasible
    if ref_option and baseline_l > 0 and ref_option.get("daily_liters", baseline_l) < baseline_l:
        modeled_saving_l = baseline_l - float(ref_option["daily_liters"])
        modeled_saving_pct = (modeled_saving_l / baseline_l) * 100.0

    # Strict guardrail: NEVER label safe/recommended unless deterministic engine permits ('actionable')
    if rec_status == "actionable" and actionable:
        guidance_tone = "success"
        guidance_title = t("farmer.guidance_actionable_title", lang=lang)
        guidance_body = t(
            "farmer.guidance_actionable_body",
            lang=lang,
            liters=f"{actionable['daily_liters']:,.0f}",
            per_palm=f"{(actionable['daily_liters'] / max(1, trees)):,.0f}",
        )
        is_recommended = True
    elif rec_status == "feasible_requires_review" and best_feasible:
        guidance_tone = "warning"
        guidance_title = t("farmer.guidance_review_title", lang=lang)
        guidance_body = t(
            "farmer.guidance_review_body",
            lang=lang,
            liters=f"{best_feasible['daily_liters']:,.0f}",
        )
        is_recommended = False
    else:
        guidance_tone = "error"
        guidance_title = t("farmer.guidance_withheld_title", lang=lang)
        guidance_body = t("farmer.guidance_withheld_body", lang=lang)
        is_recommended = False

    salinity_text = t(f"farmer.salinity_explain.{salinity_level}", lang=lang)
    weather_info = weather_meta or {}
    days = weather_info.get("days") or []
    today_weather = days[0] if days else {}
    weather_summary = (
        t(
            "farmer.weather_live_summary",
            lang=lang,
            tmax=f"{today_weather.get('temperature_2m_max_c', '—')}",
            tmin=f"{today_weather.get('temperature_2m_min_c', '—')}",
            rain=f"{today_weather.get('precipitation_sum_mm', 0)}",
        )
        if today_weather and today_weather.get("temperature_2m_max_c") is not None
        else t("farmer.weather_preset_summary", lang=lang)
    )

    is_demo = profile.get("origin", inputs.get("scenario_origin")) == "synthetic_demonstration"
    return {
        "farm_name": profile.get("name", t("farmer.demo_farm_name", lang=lang)),
        "is_demo": is_demo,
        "data_source_label": t(
            "provenance." + str(weather_info.get("provenance") or profile.get("origin") or "synthetic_demonstration"),
            lang=lang,
        ),
        "weather_summary": weather_summary,
        "daily_water_liters": gross_l,
        "per_palm_liters": per_palm_l,
        "baseline_liters": baseline_l,
        "salinity_level": salinity_level,
        "salinity_label": t(f"farmer.salinity_badge.{salinity_level}", lang=lang),
        "salinity_explanation": salinity_text,
        "modeled_saving_l": modeled_saving_l,
        "modeled_saving_pct": modeled_saving_pct,
        "recommendation_status": rec_status,
        "is_recommended": is_recommended,
        "guidance_tone": guidance_tone,
        "guidance_title": guidance_title,
        "guidance_body": guidance_body,
    }
