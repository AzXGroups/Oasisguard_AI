"""Deterministic, hash-stamped scenario comparison report generator (MD, HTML, JSON, CSV)."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import html
import io
import json
from typing import Any, Dict, List, Literal

from pydantic import BaseModel

from oasisguard._version import __version__ as APP_VERSION
from oasisguard.i18n import t


SCHEMA_VERSION = "1.0"


class ReportBundle(BaseModel):
    generated_at: str
    app_version: str
    schema_version: str
    input_hash: str
    lang: str
    profile: Dict[str, Any]
    inputs: Dict[str, Any]
    weather_meta: Dict[str, Any]
    recommendation_status: str = "none_feasible"
    recommended_candidate_id: str | None
    best_feasible_alternative: Dict[str, Any] | None = None
    baseline_assessment: Dict[str, Any] | None = None
    warning: str | None
    comparisons: List[Dict[str, Any]]
    feasible_alternatives: List[Dict[str, Any]] = []
    reference_leaching: Dict[str, Any] | None = None
    target_inversion: Dict[str, Any] | None = None
    yield_potential_comparisons: List[Dict[str, Any]] = []
    monte_carlo_uncertainty: Dict[str, Any] | None = None
    measurement_intelligence: Dict[str, Any] | None = None
    input_provenance: Dict[str, Any] = {}
    is_simulated_telemetry: bool = False
    telemetry_stale: bool = False
    telemetry_stale_note: str | None = None
    provenance_table: List[Dict[str, str]]
    assumptions: List[str]
    limitations: List[str]
    disclaimers: List[str]


def compute_input_hash(inputs: Dict[str, Any]) -> str:
    canonical = json.dumps(inputs, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _translate_rule(rule_key_obj: Dict[str, Any], fallback_text: str, lang: str) -> str:
    key = rule_key_obj.get("key")
    params = rule_key_obj.get("params") or {}
    if not key:
        return fallback_text
    translated = t(f"rules.{key}", lang=lang, **params)
    return fallback_text if translated == f"rules.{key}" else translated


def build_report(
    profile: Dict[str, Any],
    analysis_result: Dict[str, Any],
    inputs: Dict[str, Any],
    weather_meta: Dict[str, Any] | None = None,
    lang: str = "en",
    telemetry_stale: bool = False,
    telemetry_stale_note: str | None = None,
) -> ReportBundle:
    opt = analysis_result.get("v04_optimization", {})
    comparisons = opt.get("comparisons", [])
    weather_info = weather_meta or {}

    input_prov = analysis_result.get("input_provenance") or {}
    rain_prov = input_prov.get("rainfall") or {}
    sal_prov = input_prov.get("salinity") or {}
    is_simulated_telemetry = bool(
        input_prov.get("is_simulated_telemetry")
        or inputs.get("scenario_origin") == "simulated_telemetry"
        or inputs.get("reported_irrigation_origin") == "simulated_telemetry"
        or (inputs.get("salinity") or {}).get("origin") == "simulated_telemetry"
        or profile.get("origin") == "simulated_telemetry"
    )

    provenance_table = [
        {"field": "area_m2", "value": str(inputs.get("area_m2")), "provenance": str(profile.get("origin", "synthetic_demonstration"))},
        {"field": "et0_mm_per_day", "value": str(inputs.get("et0_mm_per_day")), "provenance": str(weather_info.get("provenance", inputs.get("et0_origin", "synthetic_demonstration")))},
        {"field": "kc", "value": str(inputs.get("kc")), "provenance": str(inputs.get("kc_origin", "synthetic_demonstration"))},
        {"field": "efficiency_percent", "value": str(inputs.get("efficiency_percent")), "provenance": str(profile.get("origin", "synthetic_demonstration"))},
        {
            "field": "effective_rain_mm_per_day",
            "value": str(inputs.get("effective_rain_mm_per_day")),
            "provenance": str(rain_prov.get("rain_origin", inputs.get("rain_origin", "synthetic_demonstration"))),
        },
        {"field": "reported_irrigation_l_per_day", "value": str(inputs.get("reported_irrigation_l_per_day")), "provenance": str(inputs.get("reported_irrigation_origin", "grower_manual"))},
        {
            "field": f"salinity ({(inputs.get('salinity') or {}).get('kind', 'none')})",
            "value": str((inputs.get("salinity") or {}).get("value_ds_m", "—")),
            "provenance": (
                f"{(inputs.get('salinity') or {}).get('origin', 'none')} "
                f"(timestamp: {sal_prov.get('timestamp_status', 'not_applicable')})"
                if inputs.get("salinity")
                else "none"
            ),
        },
        {"field": "crop_etc_and_volumes", "value": f"{analysis_result.get('crop', {}).get('gross_volume_l_per_day', 0):.1f} L/day", "provenance": "calculated"},
    ]

    assumptions: List[str] = []
    limitations: List[str] = list(analysis_result.get("limitations", []))
    for comp in comparisons:
        for item in comp.get("assumptions", []):
            if item not in assumptions:
                assumptions.append(item)
        for item in comp.get("limitations", []):
            if item not in limitations:
                limitations.append(item)

    disclaimers = [
        t("status.advisory_disclaimer", lang=lang),
        f"No trained machine-learning model or autonomous hardware control is active in v{APP_VERSION}.",
    ]
    if is_simulated_telemetry:
        disclaimers.insert(
            0,
            "SIMULATED TELEMETRY: This report uses deterministic Virtual Field Station ESP32 simulation data, "
            "not physical field sensor measurements or real hardware.",
        )
    if telemetry_stale:
        stale_msg = telemetry_stale_note or (
            "آخر تحليل صالح — بيانات استشعار قديمة: بيانات الاستشعار المحاكاة حالياً غير صالحة أو قديمة أو غير متصلة؛ التوصيات السابقة ليست حالية."
            if lang == "ar"
            else "Last valid analysis — outdated telemetry: simulated telemetry is currently invalid, stale, or disconnected; previous recommendations are NOT current."
        )
        disclaimers.insert(0, stale_msg)

    return ReportBundle(
        generated_at=datetime.now(timezone.utc).isoformat(),
        app_version=APP_VERSION,
        schema_version=SCHEMA_VERSION,
        input_hash=compute_input_hash(inputs),
        lang=lang,
        profile=profile,
        inputs=inputs,
        weather_meta=weather_info,
        recommendation_status=opt.get("recommendation_status", "none_feasible"),
        recommended_candidate_id=opt.get("recommended_candidate_id"),
        best_feasible_alternative=opt.get("best_feasible_alternative"),
        baseline_assessment=opt.get("baseline_assessment"),
        warning=opt.get("warning"),
        comparisons=comparisons,
        feasible_alternatives=opt.get("feasible_alternatives", []),
        reference_leaching=opt.get("reference_leaching"),
        target_inversion=opt.get("target_inversion"),
        yield_potential_comparisons=opt.get("yield_potential_comparisons", []),
        monte_carlo_uncertainty=opt.get("monte_carlo_uncertainty"),
        measurement_intelligence=opt.get("measurement_intelligence"),
        input_provenance=input_prov,
        is_simulated_telemetry=is_simulated_telemetry,
        telemetry_stale=bool(telemetry_stale),
        telemetry_stale_note=telemetry_stale_note,
        provenance_table=provenance_table,
        assumptions=assumptions,
        limitations=limitations,
        disclaimers=disclaimers,
    )


def render_report(bundle: ReportBundle, fmt: Literal["md", "html", "json", "csv"], lang: str | None = None) -> bytes:
    active_lang = lang or bundle.lang

    if fmt == "json":
        return json.dumps(bundle.model_dump(), indent=2, ensure_ascii=False).encode("utf-8")

    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        if bundle.telemetry_stale:
            writer.writerow([
                "WARNING",
                "Last valid analysis — outdated telemetry (previous recommendations are NOT current)",
            ])
        writer.writerow([
            "input_hash",
            "farm_name",
            "baseline_id",
            "candidate_id",
            "baseline_l_day",
            "candidate_l_day",
            "per_palm_l_day",
            "delta_vs_s0_pct",
            "leaching_fraction",
            "modeled_ece_ss_ds_m",
            "risk_level",
            "expert_review_required",
        ])
        for comp in bundle.comparisons:
            risk = comp.get("risk", {})
            writer.writerow([
                bundle.input_hash,
                bundle.profile.get("name", "Active scenario"),
                comp.get("baseline_id"),
                comp.get("candidate_id"),
                round(comp.get("daily_liters_baseline", 0.0), 2),
                round(comp.get("daily_liters_candidate", 0.0), 2),
                round(comp["per_palm_liters"], 2) if comp.get("per_palm_liters") is not None else "",
                round(comp["water_saving_pct"], 2) if comp.get("water_saving_pct") is not None else "",
                round(risk["lf"], 4) if risk.get("lf") is not None else "",
                round(risk["ece_projected_ds_m"], 2) if risk.get("ece_projected_ds_m") is not None else "",
                risk.get("level"),
                risk.get("expert_review_required"),
            ])
        return buf.getvalue().encode("utf-8-sig")

    if fmt == "md":
        lines = [
            f"# {t('app_title', lang=active_lang)} — {t('reports.heading', lang=active_lang)}",
            "",
            f"- **Version**: `v{bundle.app_version}` (schema `{bundle.schema_version}`)",
            f"- **Generated (UTC)**: `{bundle.generated_at}`",
            f"- **Input SHA-256**: `{bundle.input_hash}`",
            f"- **Farm / Profile**: {bundle.profile.get('name', 'Active scenario')} (`{bundle.profile.get('origin', 'synthetic_demonstration')}`)",
            *(
                [
                    "- **Data Classification**: `SIMULATED TELEMETRY` (Virtual Field Station ESP32 integration prototype — NOT physical field sensor measurements)"
                ]
                if bundle.is_simulated_telemetry
                else []
            ),
            *(
                [
                    "> **WARNING — Last valid analysis — outdated telemetry** (`آخر تحليل صالح — بيانات استشعار قديمة`): Simulated telemetry is currently invalid, stale, or disconnected. Previous recommendations in this report are retained for reference only and are NOT current."
                ]
                if bundle.telemetry_stale
                else []
            ),
            f"- **Recommendation Status**: `{bundle.recommendation_status}`",
            f"- **Actionable Recommendation**: `{bundle.recommended_candidate_id or t('metrics.none_selected', lang=active_lang)}`",
            f"- **Best Feasible Frontier Alternative**: `{(bundle.best_feasible_alternative or {}).get('option_id', '—')}`",
            "",
            f"> {t('status.advisory_disclaimer', lang=active_lang)}",
            "",
            "## Scenario Comparison",
            "",
            "| Strategy | L/day | L/palm/day | Delta vs S0 (%) | LF | Modeled ECe (dS/m) | Risk | Expert Review |",
            "| :--- | ---: | ---: | ---: | ---: | ---: | :--- | :--- |",
        ]
        for comp in bundle.comparisons:
            risk = comp.get("risk", {})
            ece_val = f"{risk['ece_projected_ds_m']:.2f}" if risk.get("ece_projected_ds_m") is not None else "—"
            lf_val = f"{risk['lf']:.3f}" if risk.get("lf") is not None else "—"
            pp_val = f"{comp['per_palm_liters']:.1f}" if comp.get("per_palm_liters") is not None else "—"
            pct_val = f"{comp['water_saving_pct']:.1f}%" if comp.get("water_saving_pct") is not None else "—"
            risk_label = t(f"risk_levels.{risk.get('level', 'insufficient_evidence')}", lang=active_lang)
            lines.append(
                f"| {comp.get('candidate_id')} | {comp.get('daily_liters_candidate', 0):,.1f} | {pp_val} | {pct_val} | {lf_val} | {ece_val} | {risk_label} | {risk.get('expert_review_required')} |"
            )

        if bundle.yield_potential_comparisons:
            lines.extend(
                [
                    "",
                    "## Theoretical Maas-Hoffman Relative Yield-Potential Comparison (Screening Only — Not a Yield Forecast)",
                    "",
                    "| Target ECe (dS/m) | Theoretical Rel. Yield (%) | Feasible | LF | L/day | Governance |",
                    "| ---: | ---: | :---: | ---: | ---: | :--- |",
                ]
            )
            for yp in bundle.yield_potential_comparisons:
                gov = "Conservative default" if yp.get("is_default_target") else "Exploratory (review-only)"
                lf_s = f"{yp['lf_required']:.3f}" if yp.get("lf_required") is not None else "—"
                l_s = f"{yp['daily_liters']:,.1f}" if yp.get("daily_liters") is not None else "—"
                lines.append(
                    f"| {yp.get('target_ece_ds_m', 0):.1f} | {yp.get('fao29_table4_yield_pct', '')}% | "
                    f"{'Yes' if yp.get('feasible') else 'No'} | {lf_s} | {l_s} | {gov} |"
                )

        if bundle.monte_carlo_uncertainty and bundle.monte_carlo_uncertainty.get("available"):
            mc = bundle.monte_carlo_uncertainty
            rob = mc.get("min_water_robust_alternative")
            lines.extend(
                [
                    "",
                    "## Monte Carlo Uncertainty Screening (Assumed Uncalibrated Distributions — Not Empirical Probabilities)",
                    "",
                    f"- **Samples / Seed**: `{mc.get('config', {}).get('n_samples')}` / `{mc.get('config', {}).get('seed')}`",
                    f"- **Minimum-Water Modeled Robust Alternative**: `{rob['option_id'] if rob else 'None'}`"
                    + (
                        f" ({rob['daily_liters']:,.1f} L/day, assumed satisfaction `{rob['constraint_satisfaction_fraction']:.1%}`)"
                        if rob
                        else ""
                    ),
                    f"- **Specialist Review Required**: `{mc.get('specialist_review_required')}` | **Actionable**: `{mc.get('actionable')}`",
                    f"- **Disclaimer**: {mc.get('probability_disclaimer', '')}",
                ]
            )

        if bundle.measurement_intelligence and bundle.measurement_intelligence.get("available"):
            mi = bundle.measurement_intelligence
            top_m = mi.get("top_priority_measurement") or {}
            lines.extend(
                [
                    "",
                    "## Measurement Intelligence (Decision-Sensitivity Ranking — Not Formal EVPI)",
                    "",
                    f"- **Highest-Priority Next Check**: {top_m.get('title_en', '—')} — {top_m.get('plain_en', '')}",
                    f"- **Methodology Note**: {mi.get('methodology_disclaimer', '')}",
                ]
            )

        lines.extend(["", "## Fired Rules & Screening Reasons", ""])
        for comp in bundle.comparisons:
            risk = comp.get("risk", {})
            lines.append(f"### {comp.get('candidate_id')}")
            rule_keys = risk.get("fired_rule_keys") or []
            raw_rules = risk.get("fired_rules") or []
            if rule_keys:
                for rk, raw in zip(rule_keys, raw_rules + [""] * len(rule_keys)):
                    lines.append(f"- {_translate_rule(rk, raw, active_lang)}")
            else:
                for raw in raw_rules:
                    lines.append(f"- {raw}")

        lines.extend(["", "## Provenance Table", "", "| Field | Value | Provenance |", "| :--- | :--- | :--- |"])
        for row in bundle.provenance_table:
            lines.append(f"| {row['field']} | {row['value']} | `{row['provenance']}` |")

        lines.extend(["", "## Assumptions", ""])
        for a in bundle.assumptions:
            lines.append(f"- {a}")
        lines.extend(["", "## Limitations & Disclaimers", ""])
        for lim in bundle.limitations + bundle.disclaimers:
            lines.append(f"- {lim}")
        return "\n".join(lines).encode("utf-8")

    # HTML format (RTL-aware)
    dir_attr = "rtl" if active_lang == "ar" else "ltr"
    rows_html = []
    for comp in bundle.comparisons:
        risk = comp.get("risk", {})
        ece_val = f"{risk['ece_projected_ds_m']:.2f}" if risk.get("ece_projected_ds_m") is not None else "—"
        lf_val = f"{risk['lf']:.3f}" if risk.get("lf") is not None else "—"
        pp_val = f"{comp['per_palm_liters']:.1f}" if comp.get("per_palm_liters") is not None else "—"
        pct_val = f"{comp['water_saving_pct']:.1f}%" if comp.get("water_saving_pct") is not None else "—"
        risk_label = t(f"risk_levels.{risk.get('level', 'insufficient_evidence')}", lang=active_lang)
        rows_html.append(
            f"<tr><td>{html.escape(str(comp.get('candidate_id')))}</td>"
            f"<td dir='ltr'>{comp.get('daily_liters_candidate', 0):,.1f}</td>"
            f"<td dir='ltr'>{pp_val}</td>"
            f"<td dir='ltr'>{pct_val}</td>"
            f"<td dir='ltr'>{lf_val}</td>"
            f"<td dir='ltr'>{ece_val}</td>"
            f"<td>{html.escape(risk_label)}</td>"
            f"<td>{'Yes' if risk.get('expert_review_required') else 'No'}</td></tr>"
        )

    prov_html = "".join(
        f"<tr><td>{html.escape(r['field'])}</td><td dir='ltr'>{html.escape(r['value'])}</td><td><code>{html.escape(r['provenance'])}</code></td></tr>"
        for r in bundle.provenance_table
    )
    rules_html = []
    for comp in bundle.comparisons:
        risk = comp.get("risk", {})
        items = []
        rule_keys = risk.get("fired_rule_keys") or []
        raw_rules = risk.get("fired_rules") or []
        if rule_keys:
            for rk, raw in zip(rule_keys, raw_rules + [""] * len(rule_keys)):
                items.append(f"<li>{html.escape(_translate_rule(rk, raw, active_lang))}</li>")
        else:
            for raw in raw_rules:
                items.append(f"<li>{html.escape(raw)}</li>")
        rules_html.append(f"<h4>{html.escape(str(comp.get('candidate_id')))}</h4><ul>{''.join(items)}</ul>")

    lim_html = "".join(f"<li>{html.escape(x)}</li>" for x in bundle.limitations + bundle.disclaimers)
    assump_html = "".join(f"<li>{html.escape(x)}</li>" for x in bundle.assumptions)

    doc = f"""<!DOCTYPE html>
<html lang="{html.escape(active_lang)}" dir="{dir_attr}">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(t('app_title', lang=active_lang))}</title>
  <style>
    body {{ font-family: 'Segoe UI', Tahoma, Arial, sans-serif; margin: 2rem; color: #153C2D; background: #F7FAF6; line-height: 1.5; }}
    .card {{ background: #FFFFFF; border: 1px solid #D3E2D8; border-radius: 10px; padding: 1.25rem; margin-bottom: 1.25rem; }}
    .warn {{ background: #FFF8E6; border-left: 4px solid #D97706; padding: 0.9rem 1rem; border-radius: 6px; margin: 1rem 0; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 0.75rem; }}
    th, td {{ border: 1px solid #D3E2D8; padding: 0.55rem 0.75rem; text-align: start; }}
    th {{ background: #E8F0E9; }}
    code {{ background: #EEF4EF; padding: 0.1rem 0.35rem; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>{html.escape(t('app_title', lang=active_lang))}</h1>
  <p><strong>{html.escape(t('app_subtitle', lang=active_lang))}</strong></p>
  <div class="card">
    <p><strong>Generated (UTC):</strong> <span dir="ltr">{html.escape(bundle.generated_at)}</span> | <strong>Version:</strong> {html.escape(bundle.app_version)}</p>
    <p><strong>Input SHA-256:</strong> <code dir="ltr">{html.escape(bundle.input_hash)}</code></p>
    <p><strong>Profile:</strong> {html.escape(str(bundle.profile.get('name', 'Active scenario')))} (<code>{html.escape(str(bundle.profile.get('origin', 'synthetic_demonstration')))}</code>)</p>
    {('<div class="warn"><strong>SIMULATED TELEMETRY:</strong> Generated by the Virtual Field Station ESP32 integration prototype — NOT physical field sensor measurements or connected hardware.</div>' if bundle.is_simulated_telemetry else '')}
    {('<div class="warn" style="background:#FDE8E8;border-inline-start-color:#B91C1C;color:#7F1D1D;"><strong>' + ('آخر تحليل صالح — بيانات استشعار قديمة:' if active_lang == 'ar' else 'Last valid analysis — outdated telemetry:') + '</strong> ' + ('بيانات الاستشعار المحاكاة حالياً غير صالحة أو قديمة أو غير متصلة؛ التوصيات السابقة ليست حالية.' if active_lang == 'ar' else 'Simulated telemetry is currently invalid, stale, or disconnected. Previous recommendations are NOT current.') + '</div>' if bundle.telemetry_stale else '')}
    <p><strong>Recommendation status:</strong> <code>{html.escape(bundle.recommendation_status)}</code> | <strong>Actionable:</strong> <code>{html.escape(str(bundle.recommended_candidate_id or t('metrics.none_selected', lang=active_lang)))}</code> | <strong>Best feasible frontier option:</strong> <code>{html.escape(str((bundle.best_feasible_alternative or {}).get('option_id', '—')))}</code></p>
    <div class="warn">{html.escape(t('status.advisory_disclaimer', lang=active_lang))}</div>
  </div>
  <div class="card">
    <h2>{html.escape(t('optimization_page.strategy_defs', lang=active_lang))}</h2>
    <table>
      <thead><tr><th>{html.escape(t('table.strategy', lang=active_lang))}</th><th>{html.escape(t('table.daily_liters', lang=active_lang))}</th><th>{html.escape(t('table.per_palm_liters', lang=active_lang))}</th><th>{html.escape(t('table.delta_pct', lang=active_lang))}</th><th>{html.escape(t('table.lf', lang=active_lang))}</th><th>{html.escape(t('table.ece_ss', lang=active_lang))}</th><th>{html.escape(t('table.risk', lang=active_lang))}</th><th>{html.escape(t('table.expert_review', lang=active_lang))}</th></tr></thead>
      <tbody>{''.join(rows_html)}</tbody>
    </table>
  </div>
  <div class="card">
    <h2>{html.escape(t('salinity_page.candidate_rubric_heading', lang=active_lang))}</h2>
    {''.join(rules_html)}
  </div>
  <div class="card">
    <h2>Provenance</h2>
    <table><thead><tr><th>Field</th><th>Value</th><th>Provenance</th></tr></thead><tbody>{prov_html}</tbody></table>
  </div>
  <div class="card">
    <h2>{html.escape(t('optimization_page.assumptions_heading', lang=active_lang))}</h2><ul>{assump_html}</ul>
    <h2>{html.escape(t('optimization_page.limitations_heading', lang=active_lang))}</h2><ul>{lim_html}</ul>
  </div>
</body>
</html>"""
    return doc.encode("utf-8")


def render_farmer_summary_report(
    bundle: ReportBundle,
    farmer_summary: Dict[str, Any],
    fmt: Literal["md", "html"],
    lang: str | None = None,
) -> bytes:
    """Render a plain-language Farmer Mode summary report preserving SHA-256 hash & guardrails."""
    active_lang = lang or bundle.lang
    saving_line = (
        f"{farmer_summary['modeled_saving_l']:,.0f} L/day ({farmer_summary['modeled_saving_pct']:.1f}%) — modeled comparison only, not verified field savings"
        if farmer_summary.get("modeled_saving_l") is not None
        else "—"
    )

    if fmt == "md":
        lines = [
            f"# {t('app_title', lang=active_lang)} — {t('farmer.report_title', lang=active_lang)}",
            "",
            f"- **Farm**: {farmer_summary['farm_name']} (`{bundle.profile.get('origin', 'synthetic_demonstration')}`)",
            *(
                [
                    "- **Telemetry Notice**: `SIMULATED TELEMETRY` — Virtual Field Station ESP32 prototype (not real physical sensors)."
                ]
                if bundle.is_simulated_telemetry
                else []
            ),
            *(
                [
                    "> **WARNING — Last valid analysis — outdated telemetry** (`آخر تحليل صالح — بيانات استشعار قديمة`): Previous recommendations are NOT current until valid telemetry is analyzed."
                ]
                if bundle.telemetry_stale
                else []
            ),
            f"- **Version**: `v{bundle.app_version}`",
            f"- **Generated (UTC)**: `{bundle.generated_at}`",
            f"- **Input SHA-256**: `{bundle.input_hash}`",
            f"- **Weather**: {farmer_summary['weather_summary']}",
            "",
            "## Daily Water & Salt Summary",
            f"- **Estimated Daily Crop Water Need**: {farmer_summary['daily_water_liters']:,.0f} L/day",
            f"- **Per-Palm Water Need**: {farmer_summary['per_palm_liters']:,.0f} L/palm/day",
            f"- **Current Watering**: {farmer_summary['baseline_liters']:,.0f} L/day",
            f"- **Salt Status**: {farmer_summary['salinity_label']} — {farmer_summary['salinity_explanation']}",
            f"- **Potential Modeled Water Difference**: {saving_line}",
            "",
            f"## {farmer_summary['guidance_title']}",
            farmer_summary["guidance_body"],
            "",
            f"> {t('status.advisory_disclaimer', lang=active_lang)}",
        ]
        return "\n".join(lines).encode("utf-8")

    dir_attr = "rtl" if active_lang == "ar" else "ltr"
    doc = f"""<!DOCTYPE html>
<html lang="{html.escape(active_lang)}" dir="{dir_attr}">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(t('farmer.report_title', lang=active_lang))}</title>
  <style>
    body {{ font-family: 'Segoe UI', Tahoma, Arial, sans-serif; margin: 2rem; color: #1B4332; background: #F6F9F7; line-height: 1.6; }}
    .card {{ background: #FFFFFF; border: 1px solid #D8E6DF; border-radius: 12px; padding: 1.25rem; margin-bottom: 1rem; }}
    .warn {{ background: #FFF8E6; border-inline-start: 4px solid #D97706; padding: 0.9rem 1rem; border-radius: 6px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 0.85rem; }}
    .kpi {{ background: #F1F7F3; padding: 0.9rem; border-radius: 8px; }}
    .kpi-label {{ font-size: 0.85rem; color: #52796F; }}
    .kpi-val {{ font-size: 1.35rem; font-weight: 700; margin-top: 0.25rem; }}
  </style>
</head>
<body>
  <h1>🌴 {html.escape(t('farmer.report_title', lang=active_lang))}</h1>
  <div class="card">
    <p><strong>{html.escape(farmer_summary['farm_name'])}</strong> | <code>{html.escape(str(bundle.profile.get('origin', 'synthetic_demonstration')))}</code></p>
    {('<div class="warn" style="margin:0.5rem 0;"><strong>SIMULATED TELEMETRY:</strong> Virtual Field Station ESP32 integration prototype — not real physical sensor measurements.</div>' if bundle.is_simulated_telemetry else '')}
    {('<div class="warn" style="margin:0.5rem 0;background:#FDE8E8;border-inline-start-color:#B91C1C;color:#7F1D1D;"><strong>' + ('آخر تحليل صالح — بيانات استشعار قديمة:' if active_lang == 'ar' else 'Last valid analysis — outdated telemetry:') + '</strong> ' + ('بيانات الاستشعار المحاكاة حالياً غير صالحة أو قديمة أو غير متصلة؛ التوصيات السابقة ليست حالية.' if active_lang == 'ar' else 'Simulated telemetry is currently invalid, stale, or disconnected. Previous recommendations are NOT current.') + '</div>' if bundle.telemetry_stale else '')}
    <p>{html.escape(farmer_summary['weather_summary'])}</p>
    <p><small>Version: <code dir="ltr">v{html.escape(bundle.app_version)}</code> | UTC: <span dir="ltr">{html.escape(bundle.generated_at)}</span> | SHA-256: <code dir="ltr">{html.escape(bundle.input_hash[:16])}...</code></small></p>
  </div>
  <div class="card grid">
    <div class="kpi"><div class="kpi-label">{html.escape(t('farmer.kpi_daily_water', lang=active_lang))}</div><div class="kpi-val" dir="ltr">{farmer_summary['daily_water_liters']:,.0f} L</div></div>
    <div class="kpi"><div class="kpi-label">{html.escape(t('farmer.kpi_per_palm', lang=active_lang))}</div><div class="kpi-val" dir="ltr">{farmer_summary['per_palm_liters']:,.0f} L</div></div>
    <div class="kpi"><div class="kpi-label">{html.escape(t('farmer.kpi_salinity', lang=active_lang))}</div><div class="kpi-val">{html.escape(farmer_summary['salinity_label'])}</div></div>
    <div class="kpi"><div class="kpi-label">{html.escape(t('farmer.kpi_modeled_saving', lang=active_lang))}</div><div class="kpi-val" dir="ltr">{html.escape(saving_line)}</div></div>
  </div>
  <div class="card">
    <h2>{html.escape(farmer_summary['guidance_title'])}</h2>
    <p>{html.escape(farmer_summary['guidance_body'])}</p>
    <p>{html.escape(farmer_summary['salinity_explanation'])}</p>
  </div>
  <div class="warn">{html.escape(t('status.advisory_disclaimer', lang=active_lang))}</div>
</body>
</html>"""
    return doc.encode("utf-8")
