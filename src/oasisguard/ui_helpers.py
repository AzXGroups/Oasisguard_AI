"""Pure-Python Farmer Mode presentation helpers enforcing scientific guardrails."""

from __future__ import annotations

import hashlib
import json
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
    et0_in = float(inputs.get("et0_mm_per_day") or 0.0)
    rain_in = float(inputs.get("effective_rain_mm_per_day") or 0.0)
    weather_summary = (
        t(
            "farmer.weather_live_summary",
            lang=lang,
            tmax=f"{today_weather.get('temperature_2m_max_c', '—')}",
            tmin=f"{today_weather.get('temperature_2m_min_c', '—')}",
            rain=f"{today_weather.get('precipitation_sum_mm', 0)}",
        )
        if today_weather and today_weather.get("temperature_2m_max_c") is not None
        else t(
            "farmer.weather_preset_summary",
            lang=lang,
            et0=f"{et0_in:.1f}",
            rain=f"{rain_in:.1f}",
        )
    )

    is_demo = (
        opt.get("is_synthetic_demo")
        if opt.get("is_synthetic_demo") is not None
        else profile.get("origin", inputs.get("scenario_origin")) == "synthetic_demonstration"
    )
    advisory_context = opt.get(
        "advisory_context",
        "synthetic_demonstration" if is_demo else "real_farm_advisory",
    )
    best_alt_liters = float(ref_option["daily_liters"]) if ref_option and ref_option.get("daily_liters") is not None else None
    show_why_review_low_salt = (salinity_level == "low") and (rec_status == "feasible_requires_review")

    return {
        "farm_name": profile.get("name", t("farmer.demo_farm_name", lang=lang)),
        "is_demo": is_demo,
        "advisory_context": advisory_context,
        "status_context_badge": t(
            "farmer.demo_status_badge" if is_demo else "farmer.real_farm_status_badge",
            lang=lang,
        ),
        "data_source_label": t(
            "provenance." + str(weather_info.get("provenance") or profile.get("origin") or "synthetic_demonstration"),
            lang=lang,
        ),
        "weather_summary": weather_summary,
        "daily_water_liters": gross_l,
        "per_palm_liters": per_palm_l,
        "baseline_liters": baseline_l,
        "best_alternative_liters": best_alt_liters,
        "salinity_level": salinity_level,
        "salinity_label": t(f"farmer.salinity_badge.{salinity_level}", lang=lang),
        "salinity_explanation": salinity_text,
        "modeled_saving_l": modeled_saving_l,
        "modeled_saving_pct": modeled_saving_pct,
        "recommendation_status": rec_status,
        "is_recommended": is_recommended,
        "show_why_review_low_salt": show_why_review_low_salt,
        "guidance_tone": guidance_tone,
        "guidance_title": guidance_title,
        "guidance_body": guidance_body,
    }


def format_weather_display_rows(
    weather_meta: Dict[str, Any] | None,
    inputs: Dict[str, Any],
    lang: Literal["en", "ar"] = "en",
) -> list[dict[str, Any]]:
    """Format live or sample weather data into clean, human-readable localized columns."""
    days = (weather_meta or {}).get("days") or []
    col_date = t("farmer.weather_col_date", lang=lang)
    col_et0 = t("farmer.weather_col_et0", lang=lang)
    col_tmax = t("farmer.weather_col_tmax", lang=lang)
    col_tmin = t("farmer.weather_col_tmin", lang=lang)
    col_rain = t("farmer.weather_col_rain", lang=lang)

    if days:
        return [
            {
                col_date: d.get("date", "—"),
                col_et0: round(float(d["et0_fao_evapotranspiration_mm"]), 2)
                if d.get("et0_fao_evapotranspiration_mm") is not None
                else "—",
                col_tmax: d.get("temperature_2m_max_c", "—"),
                col_tmin: d.get("temperature_2m_min_c", "—"),
                col_rain: d.get("precipitation_sum_mm", 0.0)
                if d.get("precipitation_sum_mm") is not None
                else "—",
            }
            for d in days
        ]
    return [
        {
            col_date: "Sample / Manual" if lang == "en" else "عيّنة / إدخال يدوي",
            col_et0: round(float(inputs.get("et0_mm_per_day") or 0.0), 2),
            col_tmax: "—",
            col_tmin: "—",
            col_rain: round(float(inputs.get("effective_rain_mm_per_day") or 0.0), 2),
        }
    ]


def compute_copilot_context_fingerprint(
    workspace: str,
    source_mode: str,
    state_tag: str,
    lang: str,
    analysis_payload: dict[str, Any],
    weather_provenance: str | None = None,
) -> str:
    """Deterministic fingerprint of the active farm/scenario/inputs/language/workspace for stale-context prevention."""
    canonical = json.dumps(
        {
            "workspace": workspace,
            "source_mode": source_mode,
            "state_tag": state_tag,
            "lang": lang,
            "weather_provenance": weather_provenance or "",
            "analysis": analysis_payload,
        },
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def sync_copilot_context(
    state: MutableMapping[str, Any],
    messages_key: str,
    fingerprint_key: str,
    new_fingerprint: str,
) -> bool:
    """Reset chat history whenever the active farm, scenario, inputs, language, or workspace changes.

    Returns True when stale history was cleared due to a context change.
    """
    prev_fp = state.get(fingerprint_key)
    state[fingerprint_key] = new_fingerprint
    if prev_fp is not None and prev_fp != new_fingerprint and state.get(messages_key):
        state[messages_key] = []
        return True
    if messages_key not in state:
        state[messages_key] = []
    return False


def build_dashboard_context(
    workspace: str,
    active_page: str,
    source_mode: str,
    active_scenario: str,
    salinity_level: str,
    salinity_label: str,
    salinity_reading: dict[str, Any] | None = None,
    modeled_baseline_ece: float | None = None,
) -> dict[str, Any]:
    """Build structured active dashboard UI state sent to OasisGuard Copilot."""
    color_map = {
        "low": "green",
        "moderate": "amber",
        "high": "red",
        "insufficient_evidence": "gray",
    }
    return {
        "workspace": workspace,
        "active_page": active_page,
        "source_mode": source_mode,
        "active_scenario": active_scenario,
        "salinity_indicator": {
            "level": salinity_level,
            "color": color_map.get(salinity_level, "gray"),
            "label": salinity_label,
            "active_reading_kind": (salinity_reading or {}).get("kind"),
            "active_reading_ds_m": (salinity_reading or {}).get("value_ds_m"),
            "modeled_baseline_ece_ds_m": modeled_baseline_ece,
        },
    }


def validate_feedback_submission(
    participant_role: str | None,
    device_type: str | None,
    ease_of_use: int | None,
    task_completion: str | None,
    clarity_of_results: int | None,
    assistant_used: str | None,
    assistant_quality: int | None,
    what_was_useful: str,
    no_issues_encountered: bool,
    encountered_issues: str,
    improvement_suggestions: str,
    workspace: str,
    lang: str,
) -> tuple[dict[str, Any] | None, list[str]]:
    """Validate that the user explicitly selected all required feedback responses and wrote a brief takeaway."""
    missing: list[str] = []
    if not participant_role:
        missing.append("participant_role")
    if not device_type:
        missing.append("device_type")
    if ease_of_use not in {1, 2, 3, 4, 5}:
        missing.append("ease_of_use")
    if not task_completion:
        missing.append("task_completion")
    if clarity_of_results not in {1, 2, 3, 4, 5}:
        missing.append("clarity_of_results")
    if assistant_used not in {"yes", "no"}:
        missing.append("assistant_used")
    elif assistant_used == "yes" and assistant_quality not in {1, 2, 3, 4, 5}:
        missing.append("assistant_quality")
    useful_clean = (what_was_useful or "").strip()
    if len(useful_clean) < 5:
        missing.append("what_was_useful")

    if missing:
        return None, missing

    issues_clean = (encountered_issues or "").strip()
    if no_issues_encountered and not issues_clean:
        issues_clean = "No issues encountered"

    return {
        "participant_role": participant_role,
        "device_type": device_type,
        "ease_of_use": int(ease_of_use),
        "task_completion": task_completion,
        "clarity_of_results": int(clarity_of_results),
        "assistant_used": assistant_used,
        "assistant_quality": int(assistant_quality) if assistant_used == "yes" else None,
        "what_was_useful": useful_clean,
        "no_issues_encountered": bool(no_issues_encountered),
        "encountered_issues": issues_clean,
        "improvement_suggestions": (improvement_suggestions or "").strip(),
        "workspace": workspace,
        "lang": lang,
    }, []
