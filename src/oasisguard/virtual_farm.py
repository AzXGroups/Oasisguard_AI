"""Interactive Virtual Farm Simulation: state builder and lightweight HTML5 Canvas visualizer.

Strictly connected to the deterministic FAO-56 / FAO-29 engine and Phase B vectorized
Monte Carlo uncertainty engine. All water and salt animations are conceptual illustrations
of the steady-state screening model — NOT a validated dynamic soil-physics simulation and
NOT real field sensor readings.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from .agronomy.leaching import steady_state_ece

DEFAULT_HISTORICAL_WEATHER_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "historical" / "al_dhafra_liwa_2025.json"
)

CONCEPTUAL_DISCLAIMER_EN = (
    "Conceptual illustration only: visualizes steady-state FAO-29 40-30-20-10 screening outputs "
    "and assumed Monte Carlo uncertainty ranges. Not a dynamic transient soil simulation or live sensor feed."
)
CONCEPTUAL_DISCLAIMER_AR = (
    "توضيح مفاهيمي فقط: يعرض مخرجات الفحص المستقر لنموذج FAO-29 (40-30-20-10) ونطاقات عدم اليقين المفترضة؛ "
    "ليس محاكاة ديناميكية للتربة ولا قراءات مستشعرات ميدانية حقيقية."
)


def compute_root_zone_layer_profile(ecw: Optional[float], lf: Optional[float]) -> List[Dict[str, Any]]:
    """
    Compute the 4 FAO-29 Table 3 root-zone depth quarters (40-30-20-10 water uptake)
    using exact steady-state boundary ratios ECe(u) = 0.5 * ECw / (1 - u*(1 - LF)).

    Returns conceptual steady-state layer screening values (never dynamic transient values).
    When ecw is None or lf is None or lf <= 1e-9 (zero drainage with saline water),
    values are explicitly marked undefined rather than fabricated.
    """
    quarters = [
        ("Q1", "0–25%", 40, 0.0, 0.4),
        ("Q2", "25–50%", 30, 0.4, 0.7),
        ("Q3", "50–75%", 20, 0.7, 0.9),
        ("Q4", "75–100%", 10, 0.9, 1.0),
    ]
    layers: List[Dict[str, Any]] = []
    valid = ecw is not None and ecw >= 0 and lf is not None and lf > 1e-9

    for qid, depth_band, uptake_pct, u_top, u_bot in quarters:
        if valid:
            assert ecw is not None and lf is not None
            ece_top = 0.5 * ecw / (1.0 - u_top * (1.0 - lf))
            ece_bot = 0.5 * ecw / (1.0 - u_bot * (1.0 - lf))
            ece_mid = 0.5 * (ece_top + ece_bot)
            status = "low" if ece_mid < 4.0 else ("moderate" if ece_mid < 6.8 else "high")
        else:
            ece_top = None
            ece_bot = None
            ece_mid = None
            status = (
                "high"
                if (ecw is not None and ecw > 0 and lf is not None and lf <= 1e-9)
                else "insufficient_evidence"
            )
        layers.append(
            {
                "quarter_id": qid,
                "depth_band": depth_band,
                "uptake_pct": uptake_pct,
                "ece_top_ds_m": round(ece_top, 2) if ece_top is not None else None,
                "ece_bot_ds_m": round(ece_bot, 2) if ece_bot is not None else None,
                "ece_mid_ds_m": round(ece_mid, 2) if ece_mid is not None else None,
                "status": status,
                "conceptual_steady_state_screening": True,
                "dynamic_soil_simulation": False,
            }
        )
    return layers


def load_verified_historical_weather(path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    """
    Load verified historical Al Dhafra weather records when present on disk with valid
    provenance, attribution, and daily ET0 records. Returns None when unavailable —
    never fabricates historical weather data.
    """
    target = path or DEFAULT_HISTORICAL_WEATHER_PATH
    if not target.exists():
        return None
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(raw, dict):
        return None
    days = raw.get("days")
    if not isinstance(days, list) or not days:
        return None
    prov = raw.get("provenance") or raw.get("data_origin")
    if not prov or not raw.get("attribution"):
        return None
    valid_days = [
        d
        for d in days
        if isinstance(d, dict)
        and d.get("date")
        and isinstance(d.get("et0_fao_evapotranspiration_mm"), (int, float))
    ]
    if not valid_days:
        return None
    return {
        "source": str(raw.get("source", "historical_archive")),
        "provenance": str(prov),
        "attribution": str(raw["attribution"]),
        "date_range": raw.get("date_range") or f"{valid_days[0]['date']} .. {valid_days[-1]['date']}",
        "days": valid_days,
    }


def _build_panel_state(
    *,
    panel_id: str,
    title: str,
    daily_liters: float,
    net_demand_l: float,
    efficiency: float,
    tree_count: int,
    ecw: Optional[float],
    lf: Optional[float],
    modeled_ece: Optional[float],
    risk_level: str,
    expert_review_required: bool,
    mc_row: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    eff_dec = max(0.01, min(1.0, efficiency / 100.0))
    infiltrated_l = daily_liters * eff_dec
    loss_l = max(0.0, daily_liters - infiltrated_l)
    drainage_l = max(0.0, infiltrated_l - net_demand_l) if net_demand_l > 0 else 0.0
    deficit_l = max(0.0, net_demand_l - infiltrated_l) if net_demand_l > 0 else 0.0

    # Strictly separate deterministic FAO-29 40-30-20-10 nominal ECe_ss from Monte Carlo p50 ECe_ss
    nominal_ece: Optional[float] = None
    if ecw is not None and ecw >= 0 and lf is not None and lf > 1e-9:
        try:
            nominal_ece = float(steady_state_ece(float(ecw), float(lf)))
        except ValueError:
            nominal_ece = None

    mc_p50_raw = mc_row.get("ece_ss_p50_ds_m") if mc_row else None
    mc_p50 = round(float(mc_p50_raw), 2) if mc_p50_raw is not None else None
    nominal_ece_rounded = round(nominal_ece, 2) if nominal_ece is not None else None
    resolved_modeled_ece = (
        nominal_ece_rounded
        if nominal_ece_rounded is not None
        else (round(float(modeled_ece), 2) if modeled_ece is not None else None)
    )

    return {
        "panel_id": panel_id,
        "title": title,
        "daily_liters": round(float(daily_liters), 1),
        "per_palm_liters": round(float(daily_liters) / max(1, tree_count), 1),
        "infiltrated_liters": round(float(infiltrated_l), 1),
        "application_loss_liters": round(float(loss_l), 1),
        "net_demand_liters": round(float(net_demand_l), 1),
        "drainage_liters": round(float(drainage_l), 1),
        "deficit_liters": round(float(deficit_l), 1),
        "lf": round(float(lf), 4) if lf is not None else None,
        "nominal_ece_ss_ds_m": nominal_ece_rounded,
        "mc_ece_p50_ds_m": mc_p50,
        "ece_display_basis": "nominal_fao29_40_30_20_10" if nominal_ece_rounded is not None else "reported_screening",
        "modeled_ece_ss_ds_m": resolved_modeled_ece,
        "risk_level": risk_level,
        "expert_review_required": bool(expert_review_required),
        "layers": compute_root_zone_layer_profile(ecw, lf),
        "mc_satisfaction_pct": (
            round(float(mc_row["constraint_satisfaction_fraction"]) * 100.0, 1)
            if mc_row and mc_row.get("constraint_satisfaction_fraction") is not None
            else None
        ),
        "mc_water_fail_pct": (
            round(float(mc_row["water_demand_failure_fraction"]) * 100.0, 1)
            if mc_row and mc_row.get("water_demand_failure_fraction") is not None
            else None
        ),
        "mc_ece_p05": mc_row.get("ece_ss_p05_ds_m") if mc_row else None,
        "mc_ece_p50": mc_p50,
        "mc_ece_p95": mc_row.get("ece_ss_p95_ds_m") if mc_row else None,
    }


def build_virtual_farm_state(
    analysis_result: Dict[str, Any],
    inputs: Dict[str, Any],
    *,
    farm_name: str = "Al Dhafra Date Palm Block",
    alternative_mode: Literal["best_feasible", "robust_mc", "s2_reference"] = "robust_mc",
    weather_day: Optional[Dict[str, Any]] = None,
    lang: Literal["en", "ar"] = "en",
) -> Dict[str, Any]:
    """
    Assemble a deterministic + Monte Carlo grounded state dictionary for the
    2D Virtual Farm Simulator (side-by-side baseline vs. modeled alternative).
    """
    opt = analysis_result.get("v04_optimization") or {}
    crop = analysis_result.get("crop") or {}
    baseline = opt.get("baseline_assessment") or {}
    baseline_risk = baseline.get("risk") or {}
    comparisons = opt.get("comparisons") or []
    mc = opt.get("monte_carlo_uncertainty") or {}
    mc_by_id = {c["option_id"]: c for c in (mc.get("candidates") or []) if isinstance(c, dict) and c.get("option_id")}

    area_m2 = float(inputs.get("area_m2") or 1000.0)
    trees = int(inputs.get("tree_count") or 50)
    et0_mm = float(inputs.get("et0_mm_per_day") or 0.0)
    kc = float(inputs.get("kc") or 0.9)
    eff_pct = float(inputs.get("efficiency_percent") or 80.0)
    rain_mm = float(inputs.get("effective_rain_mm_per_day") or 0.0)
    base_l = float(inputs.get("reported_irrigation_l_per_day") or 0.0)
    net_demand_l = float(crop.get("net_depth_mm_per_day") or 0.0) * area_m2
    sal_in = inputs.get("salinity") or {}
    ecw = float(sal_in["value_ds_m"]) if sal_in.get("kind") == "ecw" and sal_in.get("value_ds_m") is not None else None

    b_lvl_raw = baseline_risk.get("level", "insufficient_evidence")
    b_lvl = b_lvl_raw.value if hasattr(b_lvl_raw, "value") else str(b_lvl_raw)

    baseline_panel = _build_panel_state(
        panel_id="S0",
        title=("الري الحالي (المرجع S0)" if lang == "ar" else "Current Watering (Baseline S0)"),
        daily_liters=base_l,
        net_demand_l=net_demand_l,
        efficiency=eff_pct,
        tree_count=trees,
        ecw=ecw,
        lf=baseline_risk.get("lf"),
        modeled_ece=baseline_risk.get("ece_projected_ds_m"),
        risk_level=b_lvl,
        expert_review_required=bool(baseline_risk.get("expert_review_required", False)),
        mc_row=mc_by_id.get("S0"),
    )

    # Select modeled alternative panel cleanly from deterministic / Monte Carlo engine outputs
    alt_panel: Optional[Dict[str, Any]] = None
    rob_alt = mc.get("min_water_robust_alternative")
    best_feas = opt.get("actionable_recommendation") or opt.get("best_feasible_alternative")
    s2_comp = next((c for c in comparisons if c.get("candidate_id") == "S2"), None)
    s2_target_comp = next((c for c in comparisons if c.get("candidate_id") == "S2_target"), None)

    chosen_mode = alternative_mode
    if alternative_mode == "robust_mc" and rob_alt is not None:
        alt_id = str(rob_alt["option_id"])
        alt_vol = float(rob_alt["daily_liters"])
        alt_inf = alt_vol * (eff_pct / 100.0)
        alt_lf = max(0.0, (alt_inf - net_demand_l) / alt_inf) if alt_inf > 0 and net_demand_l > 0 else 0.0
        alt_panel = _build_panel_state(
            panel_id=alt_id,
            title=(
                f"البديل القوي (مونت كارلو: {alt_id})"
                if lang == "ar"
                else f"Robust Modeled Alternative ({alt_id})"
            ),
            daily_liters=alt_vol,
            net_demand_l=net_demand_l,
            efficiency=eff_pct,
            tree_count=trees,
            ecw=ecw,
            lf=alt_lf,
            modeled_ece=rob_alt.get("ece_ss_p50_ds_m"),
            risk_level="low",
            expert_review_required=bool(mc.get("specialist_review_required", True)),
            mc_row=rob_alt,
        )
    elif best_feas is not None and alternative_mode in {"best_feasible", "robust_mc"}:
        chosen_mode = "best_feasible"
        alt_id = str(best_feas["option_id"])
        alt_panel = _build_panel_state(
            panel_id=alt_id,
            title=(
                f"البديل النمذجي المحتمل ({alt_id})"
                if lang == "ar"
                else f"Modeled Feasible Alternative ({alt_id})"
            ),
            daily_liters=float(best_feas["daily_liters"]),
            net_demand_l=net_demand_l,
            efficiency=eff_pct,
            tree_count=trees,
            ecw=ecw,
            lf=best_feas.get("leaching_fraction"),
            modeled_ece=best_feas.get("modeled_ece_ss"),
            risk_level=str(best_feas.get("risk_level", "low")),
            expert_review_required=bool(best_feas.get("expert_review_required", True)),
            mc_row=mc_by_id.get(alt_id),
        )
    elif s2_target_comp is not None or s2_comp is not None:
        chosen_mode = "s2_reference"
        comp = s2_target_comp if (alternative_mode != "s2_reference" and s2_target_comp is not None) else (s2_comp or s2_target_comp)
        assert comp is not None
        r = comp.get("risk") or {}
        r_lvl_raw = r.get("level", "insufficient_evidence")
        r_lvl = r_lvl_raw.value if hasattr(r_lvl_raw, "value") else str(r_lvl_raw)
        cid = str(comp["candidate_id"])
        alt_panel = _build_panel_state(
            panel_id=cid,
            title=(
                f"البديل المرجعي ({cid})"
                if lang == "ar"
                else f"Reference Modeled Candidate ({cid})"
            ),
            daily_liters=float(comp["daily_liters_candidate"]),
            net_demand_l=net_demand_l,
            efficiency=eff_pct,
            tree_count=trees,
            ecw=ecw,
            lf=r.get("lf"),
            modeled_ece=r.get("ece_projected_ds_m"),
            risk_level=r_lvl,
            expert_review_required=bool(r.get("expert_review_required", True)),
            mc_row=mc_by_id.get(cid),
        )

    return {
        "farm_name": farm_name,
        "lang": lang,
        "area_m2": area_m2,
        "tree_count": trees,
        "et0_mm_per_day": et0_mm,
        "kc": kc,
        "effective_rain_mm_per_day": rain_mm,
        "efficiency_percent": eff_pct,
        "ecw_ds_m": ecw,
        "irrigation_method": str(inputs.get("irrigation_method", "drip")),
        "advisory_context": opt.get("advisory_context", "synthetic_demonstration"),
        "is_synthetic_demo": bool(opt.get("is_synthetic_demo", True)),
        "recommendation_status": opt.get("recommendation_status", "none_feasible"),
        "specialist_review_required": bool(mc.get("specialist_review_required", True))
        if mc.get("available")
        else (opt.get("recommendation_status") != "actionable"),
        "alternative_mode_used": chosen_mode,
        "baseline": baseline_panel,
        "alternative": alt_panel,
        "weather_day": weather_day,
        "conceptual_illustration": True,
        "dynamic_soil_simulation": False,
        "fabricated_sensors": False,
        "conceptual_disclaimer": CONCEPTUAL_DISCLAIMER_AR if lang == "ar" else CONCEPTUAL_DISCLAIMER_EN,
    }


def render_virtual_farm_html(
    vf_state: Dict[str, Any],
    *,
    compact: bool = False,
    lang: Literal["en", "ar"] = "en",
) -> str:
    """
    Render a lightweight, responsive HTML5 Canvas 2D Virtual Farm visualization
    (zero external JS/CDN dependencies, desktop & mobile responsive, LTR & AR RTL).
    """
    is_ar = lang == "ar"
    dir_attr = "rtl" if is_ar else "ltr"
    safe_state_json = json.dumps(vf_state, ensure_ascii=False).replace("</", "<\\/")

    badge_conceptual = (
        "توضيح مفاهيمي فقط • نموذج فحص مستقر (وليس محاكاة تربة ديناميكية أو مستشعرات حية)"
        if is_ar
        else "Conceptual Illustration Only • Steady-State Screening Model (Not a Dynamic Soil Simulation or Live Sensors)"
    )
    btn_pause = "إيقاف / تشغيل الحركة" if is_ar else "Pause / Play Animation"
    lbl_water_flow = "تدفق مياه مفاهيمي" if is_ar else "Conceptual water flow"
    lbl_salt_part = "حركة أملاح مفاهيمية" if is_ar else "Conceptual salt movement"
    lbl_drainage = "صرف وغسل أسفل الجذور" if is_ar else "Subsurface leaching"
    lbl_loss = "فاقد كفاءة الري" if is_ar else "Application loss (1 − Ea)"

    canvas_height = 250 if compact else 320
    panels = [vf_state["baseline"]] if compact else [p for p in (vf_state["baseline"], vf_state.get("alternative")) if p is not None]

    def _risk_pill(lvl: str) -> tuple[str, str]:
        if lvl == "low":
            return ("منخفض المخاطر" if is_ar else "Low Risk"), "pill-low"
        if lvl == "moderate":
            return ("مخاطر متوسطة" if is_ar else "Moderate Risk"), "pill-mod"
        if lvl == "high":
            return ("مخاطر مرتفعة" if is_ar else "High Risk"), "pill-high"
        return ("بيانات ناقصة" if is_ar else "Missing Data"), "pill-insuff"

    panel_cards_html: List[str] = []
    for idx, p in enumerate(panels):
        pill_txt, pill_cls = _risk_pill(str(p.get("risk_level", "insufficient_evidence")))
        title_esc = html.escape(str(p["title"]))
        ece_txt = f"{p['modeled_ece_ss_ds_m']:.2f} dS/m" if p.get("modeled_ece_ss_ds_m") is not None else ("غير محدد" if is_ar else "Undefined")
        lf_txt = f"{p['lf'] * 100:.1f}%" if p.get("lf") is not None else "—"
        mc_txt = (
            f"{p['mc_satisfaction_pct']:.0f}%"
            if p.get("mc_satisfaction_pct") is not None
            else "—"
        )
        chips = (
            f"<span class='chip'>💧 <b dir='ltr'>{p['daily_liters']:,.0f} L/d</b></span>"
            f"<span class='chip'>🌴 <b dir='ltr'>{p['per_palm_liters']:,.0f} L/palm</b></span>"
            if compact
            else (
                f"<span class='chip'>💧 <b dir='ltr'>{p['daily_liters']:,.0f} L/d</b></span>"
                f"<span class='chip'>🌴 <b dir='ltr'>{p['per_palm_liters']:,.0f} L/palm</b></span>"
                f"<span class='chip'>🧂 ECe_ss: <b dir='ltr'>{ece_txt}</b></span>"
                f"<span class='chip'>⬇️ LF: <b dir='ltr'>{lf_txt}</b></span>"
                f"<span class='chip'>🎲 MC: <b dir='ltr'>{mc_txt}</b></span>"
            )
        )
        panel_cards_html.append(
            f"""
            <div class="vf-panel">
              <div class="vf-panel-head">
                <span class="vf-panel-title">{title_esc}</span>
                <span class="vf-pill {pill_cls}">{html.escape(pill_txt)}</span>
              </div>
              <canvas id="vf-canvas-{idx}" class="vf-canvas" height="{canvas_height}"></canvas>
              <div class="vf-chips">{chips}</div>
            </div>
            """
        )

    farm_title = html.escape(str(vf_state.get("farm_name", "OasisGuard Farm")))
    disclaimer_esc = html.escape(str(vf_state.get("conceptual_disclaimer", "")))
    weather_day = vf_state.get("weather_day")
    weather_chip = ""
    if isinstance(weather_day, dict) and weather_day.get("date"):
        weather_chip = (
            f"<span class='vf-top-meta' dir='ltr'>📅 {html.escape(str(weather_day['date']))} • "
            f"ET₀ {float(vf_state['et0_mm_per_day']):.1f} mm/d</span>"
        )
    else:
        weather_chip = f"<span class='vf-top-meta' dir='ltr'>☀️ ET₀ {float(vf_state['et0_mm_per_day']):.1f} mm/d • 🌴 {int(vf_state['tree_count'])}</span>"

    grid_cols = "1fr" if (compact or len(panels) == 1) else "repeat(auto-fit, minmax(310px, 1fr))"

    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{dir_attr}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 4px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Tahoma, Arial, sans-serif;
    background: transparent;
    color: #163024;
  }}
  .vf-shell {{
    background: #F6FAF7;
    border: 1px solid rgba(27, 67, 50, 0.22);
    border-radius: 16px;
    padding: 12px 14px;
  }}
  .vf-topbar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 8px;
  }}
  .vf-title {{
    font-size: 0.98rem;
    font-weight: 700;
    color: #1B4332;
  }}
  .vf-top-meta {{
    font-size: 0.78rem;
    background: #E2F1E7;
    color: #1B4332;
    padding: 3px 9px;
    border-radius: 999px;
    font-weight: 600;
  }}
  .vf-btn {{
    border: 1px solid #2D6A4F;
    background: #FFFFFF;
    color: #1B4332;
    border-radius: 999px;
    padding: 3px 11px;
    font-size: 0.76rem;
    font-weight: 600;
    cursor: pointer;
  }}
  .vf-btn:hover {{ background: #D8F3DC; }}
  .vf-banner {{
    background: #FFFBEB;
    border: 1px solid #F59E0B;
    color: #78350F;
    border-radius: 10px;
    padding: 6px 10px;
    font-size: 0.76rem;
    font-weight: 600;
    margin-bottom: 10px;
  }}
  .vf-grid {{
    display: grid;
    grid-template-columns: {grid_cols};
    gap: 12px;
  }}
  .vf-panel {{
    background: #FFFFFF;
    border: 1px solid rgba(27, 67, 50, 0.16);
    border-radius: 12px;
    padding: 10px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .vf-panel-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }}
  .vf-panel-title {{
    font-weight: 700;
    font-size: 0.9rem;
    color: #1B4332;
  }}
  .vf-pill {{
    padding: 2px 9px;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 700;
  }}
  .pill-low {{ background: #DCFCE7; color: #166534; }}
  .pill-mod {{ background: #FEF3C7; color: #92400E; }}
  .pill-high {{ background: #FEE2E2; color: #991B1B; }}
  .pill-insuff {{ background: #E2E8F0; color: #334155; }}
  .vf-canvas {{
    width: 100%;
    height: {canvas_height}px;
    border-radius: 10px;
    display: block;
    background: #EBF6FF;
  }}
  .vf-chips {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }}
  .chip {{
    font-size: 0.75rem;
    background: #F1F7F3;
    border: 1px solid #D3E4DA;
    border-radius: 8px;
    padding: 3px 7px;
    color: #1B4332;
  }}
  .vf-legend {{
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    margin-top: 8px;
    font-size: 0.74rem;
    color: #335244;
    align-items: center;
  }}
  .dot {{
    display: inline-block;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    margin-inline-end: 4px;
    vertical-align: middle;
  }}
  .vf-foot {{
    margin-top: 6px;
    font-size: 0.72rem;
    color: #475569;
  }}
</style>
</head>
<body>
<div class="vf-shell">
  <div class="vf-topbar">
    <span class="vf-title">🌴 {farm_title}</span>
    <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
      {weather_chip}
      <button class="vf-btn" id="vf-toggle-btn" type="button">⏯ {html.escape(btn_pause)}</button>
    </div>
  </div>
  <div class="vf-banner">ℹ️ {html.escape(badge_conceptual)}</div>
  <div class="vf-grid">
    {''.join(panel_cards_html)}
  </div>
  <div class="vf-legend">
    <span><span class="dot" style="background:#0284C7;"></span>{html.escape(lbl_water_flow)}</span>
    <span><span class="dot" style="background:#F59E0B;"></span>{html.escape(lbl_salt_part)}</span>
    <span><span class="dot" style="background:#10B981;"></span>{html.escape(lbl_drainage)}</span>
    <span><span class="dot" style="background:#94A3B8;"></span>{html.escape(lbl_loss)}</span>
  </div>
  <div class="vf-foot">{disclaimer_esc}</div>
</div>

<script>
(function() {{
  const STATE = {safe_state_json};
  const COMPACT = {'true' if compact else 'false'};
  const PANELS = COMPACT ? [STATE.baseline] : [STATE.baseline, STATE.alternative].filter(Boolean);
  let playing = true;
  let tick = 0;

  const btn = document.getElementById("vf-toggle-btn");
  if (btn) {{
    btn.addEventListener("click", () => {{ playing = !playing; }});
  }}

  function layerFill(status, qIdx) {{
    if (status === "high") return ["#FCA5A5", "#F87171", "#EF4444", "#DC2626"][qIdx] + "55";
    if (status === "moderate") return ["#FDE68A", "#FCD34D", "#FBBF24", "#F59E0B"][qIdx] + "55";
    if (status === "low") return ["#D1FAE5", "#A7F3D0", "#6EE7B7", "#34D399"][qIdx] + "45";
    return "#CBD5E166";
  }}

  function drawPalm(ctx, x, groundY, scale, riskLevel) {{
    const trunkH = 54 * scale;
    ctx.strokeStyle = "#7C4D2B";
    ctx.lineWidth = Math.max(4, 6 * scale);
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(x, groundY);
    ctx.quadraticCurveTo(x + 3 * scale, groundY - trunkH * 0.5, x, groundY - trunkH);
    ctx.stroke();

    const crownY = groundY - trunkH;
    const frondColor = riskLevel === "high" ? "#9A8F3A" : (riskLevel === "moderate" ? "#5B8A3C" : "#1F7A4C");
    ctx.strokeStyle = frondColor;
    ctx.lineWidth = Math.max(2, 3 * scale);
    const angles = [-2.5, -2.0, -1.5, -1.0, -0.5, -0.15];
    angles.forEach((a) => {{
      const len = 28 * scale;
      const ex = x + Math.cos(a) * len;
      const ey = crownY + Math.sin(a) * len + 6 * scale;
      ctx.beginPath();
      ctx.moveTo(x, crownY);
      ctx.quadraticCurveTo(x + Math.cos(a) * len * 0.55, crownY + Math.sin(a) * len * 0.8 - 6 * scale, ex, ey);
      ctx.stroke();
    }});
  }}

  function drawPanel(canvas, panel, t) {{
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(260, canvas.clientWidth || 380);
    const h = canvas.height;
    if (canvas.width !== Math.round(w * dpr)) {{
      canvas.width = Math.round(w * dpr);
    }}
    const ctx = canvas.getContext("2d");
    ctx.save();
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, w, h);

    const groundY = Math.round(h * 0.36);
    const soilBot = Math.round(h * 0.87);
    const soilH = soilBot - groundY;

    // Sky gradient
    const sky = ctx.createLinearGradient(0, 0, 0, groundY);
    sky.addColorStop(0, "#D6EEFF");
    sky.addColorStop(1, "#F3FAFF");
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, w, groundY);

    // Sun scaled gently by ET0
    const sunR = Math.min(20, 10 + (STATE.et0_mm_per_day || 5) * 0.9);
    ctx.fillStyle = "#FBBF24";
    ctx.beginPath();
    ctx.arc(w - 28, 26, sunR, 0, Math.PI * 2);
    ctx.fill();

    // Soil base (sandy Al Dhafra profile)
    ctx.fillStyle = "#E9D8B8";
    ctx.fillRect(0, groundY, w, soilH);

    // 4 FAO-29 40-30-20-10 root-zone horizons
    const layers = panel.layers || [];
    const lh = soilH / 4;
    layers.forEach((lay, i) => {{
      const ly = groundY + i * lh;
      ctx.fillStyle = layerFill(lay.status, i);
      ctx.fillRect(0, ly, w, lh);
      ctx.strokeStyle = "rgba(100, 78, 52, 0.25)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(0, ly);
      ctx.lineTo(w, ly);
      ctx.stroke();

      ctx.fillStyle = "#334155";
      ctx.font = "600 10px sans-serif";
      const eceStr = lay.ece_mid_ds_m !== null && lay.ece_mid_ds_m !== undefined ? `${{lay.ece_mid_ds_m}} dS/m` : "—";
      const lbl = COMPACT
        ? `${{lay.depth_band}}`
        : `${{lay.quarter_id}} (${{lay.uptake_pct}}% uptake) • ${{eceStr}}`;
      ctx.fillText(lbl, 8, ly + 14);
    }});

    // Subsurface drainage band below root zone
    ctx.fillStyle = "#D6C5A5";
    ctx.fillRect(0, soilBot, w, h - soilBot);
    ctx.strokeStyle = "#8C7355";
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(0, soilBot);
    ctx.lineTo(w, soilBot);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "#1E293B";
    ctx.font = "600 10px sans-serif";
    const drainTxt = panel.lf && panel.lf > 0
      ? `Conceptual leaching flux (LF = ${{(panel.lf * 100).toFixed(1)}}%)`
      : "Zero modeled drainage (LF = 0%)";
    ctx.fillText(drainTxt, 8, soilBot + 16);

    // Date palms scaled cleanly to palm count (2..5 visible silhouettes)
    const count = Math.max(2, Math.min(5, Math.round(Math.log2((STATE.tree_count || 50) + 1)) - 1));
    const padX = 48;
    const stepX = count > 1 ? (w - 2 * padX) / (count - 1) : 0;
    const palmXs = [];
    for (let i = 0; i < count; i++) {{
      const px = count === 1 ? w / 2 : padX + i * stepX;
      palmXs.push(px);
      drawPalm(ctx, px, groundY, COMPACT ? 0.78 : 0.92, panel.risk_level);
    }}

    // Drip mainline & emitters at ground surface
    ctx.strokeStyle = "#1E293B";
    ctx.lineWidth = 3.5;
    ctx.beginPath();
    ctx.moveTo(18, groundY - 2);
    ctx.lineTo(w - 18, groundY - 2);
    ctx.stroke();

    // Conceptual water flow & salt movement particles
    const volRatio = Math.max(0.2, Math.min(2.0, (panel.daily_liters || 0) / Math.max(1, STATE.baseline.daily_liters || 8000)));
    const hasDrainage = (panel.lf || 0) > 0.001;
    const lossFrac = Math.max(0.0, 1.0 - (STATE.efficiency_percent || 85) / 100.0);
    const ecwVal = STATE.ecw_ds_m || 0;

    palmXs.forEach((px, pIdx) => {{
      // Emitter node
      ctx.fillStyle = "#0284C7";
      ctx.beginPath();
      ctx.arc(px, groundY - 2, 3.8, 0, Math.PI * 2);
      ctx.fill();

      // Root bulb conceptual silhouette
      ctx.fillStyle = "rgba(2, 132, 199, 0.11)";
      ctx.beginPath();
      ctx.ellipse(px, groundY + soilH * 0.48, 22 * Math.sqrt(volRatio), soilH * 0.44, 0, 0, Math.PI * 2);
      ctx.fill();

      // Animated percolating water droplets (conceptual)
      const drops = Math.max(2, Math.min(6, Math.round(3 * volRatio)));
      for (let d = 0; d < drops; d++) {{
        const phase = ((t * 0.015 * volRatio) + d / drops + pIdx * 0.17) % 1.0;
        const maxDepth = hasDrainage ? (h - groundY - 6) : (soilH * 0.82);
        const dy = groundY + 4 + phase * maxDepth;
        const dx = px + Math.sin(phase * 6 + d) * 8;
        ctx.fillStyle = dy > soilBot ? "#10B981" : "#0284C7";
        ctx.beginPath();
        ctx.arc(dx, dy, 2.7, 0, Math.PI * 2);
        ctx.fill();
      }}

      // Conceptual application loss mist (1 - Ea)
      if (lossFrac > 0.02) {{
        const evPhase = ((t * 0.012) + pIdx * 0.31) % 1.0;
        ctx.fillStyle = `rgba(148, 163, 184, ${{(1 - evPhase) * 0.75}})`;
        ctx.beginPath();
        ctx.arc(px + 10 + evPhase * 6, groundY - 5 - evPhase * 16, 2.2, 0, Math.PI * 2);
        ctx.fill();
      }}

      // Conceptual salt particles (count reflects ECw; flush down if hasDrainage else accumulate)
      const saltCount = Math.max(0, Math.min(8, Math.round(ecwVal * 0.85)));
      for (let s = 0; s < saltCount; s++) {{
        const sPhase = ((t * (hasDrainage ? 0.008 : 0.0025)) + s / Math.max(1, saltCount) + pIdx * 0.23) % 1.0;
        const sy = hasDrainage
          ? (groundY + 12 + sPhase * (h - groundY - 16))
          : (groundY + soilH * 0.52 + Math.sin(sPhase * Math.PI * 2 + s) * (soilH * 0.28));
        const sx = px + ((s % 2 === 0 ? 1 : -1) * (6 + (s * 3.1) % 14));
        ctx.fillStyle = panel.risk_level === "high" ? "#DC2626" : "#D97706";
        ctx.fillRect(sx - 2, sy - 2, 4, 4);
      }}
    }});

    ctx.restore();
  }}

  function frame() {{
    if (playing) tick += 1;
    PANELS.forEach((p, idx) => {{
      const c = document.getElementById(`vf-canvas-${{idx}}`);
      if (c) drawPanel(c, p, tick);
    }});
    window.requestAnimationFrame(frame);
  }}
  window.requestAnimationFrame(frame);
}})();
</script>
</body>
</html>"""
