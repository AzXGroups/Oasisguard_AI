"""OasisGuard AI v0.7.1 — Bilingual Streamlit client backed by the FastAPI service."""

from __future__ import annotations

from datetime import date, datetime, timezone
import os
import uuid

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
import streamlit.components.v1 as components

from oasisguard.api_client import (
    api_delete as _client_delete,
    api_get as _client_get,
    api_patch as _client_patch,
    api_post as _client_post,
    create_api_session,
    safe_api_get as _client_safe_get,
)
from oasisguard.config import load_thresholds
from oasisguard.decision.report import build_report, render_farmer_summary_report, render_report
from oasisguard.i18n import t
from oasisguard.ui_helpers import (
    build_dashboard_context,
    build_farmer_summary,
    compute_copilot_context_fingerprint,
    format_weather_display_rows,
    navigate_workspace_page,
    sync_copilot_context,
    validate_feedback_submission,
)
from oasisguard.validation.processor import temp_correct_ec25
from oasisguard.virtual_farm import (
    build_virtual_farm_state,
    load_verified_historical_weather,
    render_virtual_farm_html,
)
from oasisguard.voice_accessibility import (
    build_spoken_farm_summary,
    render_voice_accessibility_html,
)

st.set_page_config(page_title="OasisGuard AI v0.7.1", page_icon="🌴", layout="wide")

def _read_server_config(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val is not None and val.strip():
        return val.strip()
    try:
        secret_val = st.secrets.get(key)
        if secret_val is not None and str(secret_val).strip():
            return str(secret_val).strip()
    except Exception:
        pass
    return default


API_ROOT = _read_server_config("OASISGUARD_API_URL", "http://127.0.0.1:8000").rstrip("/")
API_V1 = f"{API_ROOT}/api/v1"
_INTERNAL_API_TOKEN = _read_server_config("OASISGUARD_INTERNAL_API_TOKEN", "")


@st.cache_resource
def _get_api_session(base_url: str, internal_token: str) -> requests.Session:
    return create_api_session(base_url, internal_token=internal_token or None)


API_SESSION = _get_api_session(API_ROOT, _INTERNAL_API_TOKEN)

if "oasisguard_session_id" not in st.session_state:
    st.session_state["oasisguard_session_id"] = uuid.uuid4().hex


def _session_headers() -> dict[str, str]:
    return {"X-OasisGuard-Session-Id": str(st.session_state["oasisguard_session_id"])}


def api_get(path: str, params: dict | None = None, timeout: float = 10.0, max_retries: int = 2) -> dict:
    return _client_get(
        API_SESSION,
        API_V1,
        path,
        params=params,
        timeout=timeout,
        max_retries=max_retries,
        headers=_session_headers(),
    )


def safe_api_get(path: str, params: dict | None = None, timeout: float = 10.0, max_retries: int = 2) -> tuple[dict | None, str | None]:
    return _client_safe_get(
        API_SESSION,
        API_V1,
        path,
        params=params,
        timeout=timeout,
        max_retries=max_retries,
        headers=_session_headers(),
    )


def api_post(path: str, payload: dict, timeout: float = 12.0) -> dict:
    return _client_post(
        API_SESSION, API_V1, path, payload, timeout=timeout, headers=_session_headers()
    )


def api_patch(path: str, payload: dict, timeout: float = 10.0) -> dict:
    return _client_patch(
        API_SESSION, API_V1, path, payload, timeout=timeout, headers=_session_headers()
    )


def api_delete(path: str, timeout: float = 10.0) -> dict:
    return _client_delete(
        API_SESSION, API_V1, path, timeout=timeout, headers=_session_headers()
    )


# Language selection
lang_choice = st.sidebar.selectbox("Language / اللغة", ["English", "العربية"], key="lang_select")
LANG = "ar" if lang_choice == "العربية" else "en"
IS_AR = LANG == "ar"


def tr(key: str, **kwargs) -> str:
    return t(key, lang=LANG, **kwargs)


# Cohesive Oasis theme & RTL CSS
rtl_css = (
    """
    [data-testid="stMainBlockContainer"], [data-testid="stSidebarContent"] {
        direction: rtl;
        text-align: right;
    }
    [data-testid="stMetricValue"], [data-testid="stMetricDelta"], .ltr-num {
        direction: ltr;
        unicode-bidi: isolate;
        display: inline-block;
    }
    [data-testid="stButtonGroup"],
    [data-testid="stSegmentedControl"] [data-baseweb="button-group"],
    [data-baseweb="button-group"],
    [data-testid="stSlider"] {
        direction: ltr !important;
        unicode-bidi: isolate;
    }
    """
    if IS_AR
    else ""
)

st.markdown(
    f"""
    <style>
    {rtl_css}
    .og-card {{
        background: var(--secondary-background-color, #FFFFFF);
        border: 1px solid rgba(27, 67, 50, 0.18);
        border-radius: 14px;
        padding: 1.05rem 1.2rem;
        margin-bottom: 0.85rem;
        box-shadow: 0 2px 6px rgba(27, 67, 50, 0.06);
    }}
    .og-hero {{
        background: linear-gradient(135deg, #1B4332 0%, #2D6A4F 100%);
        color: #FFFFFF;
        border-radius: 16px;
        padding: 1.25rem 1.4rem;
        margin-bottom: 1rem;
    }}
    .og-hero h3 {{ color: #FFFFFF !important; margin: 0 0 0.35rem 0; }}
    .og-hero p {{ color: #D8F3DC; margin: 0.15rem 0; font-size: 0.94rem; }}
    .og-kpi-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
        gap: 0.85rem;
        margin-bottom: 1rem;
    }}
    .og-kpi {{
        background: var(--secondary-background-color, #FFFFFF);
        border: 1px solid rgba(27, 67, 50, 0.16);
        border-radius: 14px;
        padding: 1rem 1.1rem;
    }}
    .og-kpi-label {{ font-size: 0.84rem; opacity: 0.82; margin-bottom: 0.3rem; }}
    .og-kpi-value {{ font-size: 1.55rem; font-weight: 700; color: #1B4332; }}
    .og-kpi-sub {{ font-size: 0.78rem; opacity: 0.78; margin-top: 0.25rem; }}
    .og-badge {{
        display: inline-block;
        padding: 0.22rem 0.7rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-inline-end: 0.35rem;
        margin-bottom: 0.25rem;
    }}
    .badge-low {{ background: #DCFCE7; color: #166534; }}
    .badge-moderate {{ background: #FEF3C7; color: #92400E; }}
    .badge-high {{ background: #FEE2E2; color: #991B1B; }}
    .badge-insufficient_evidence {{ background: #E2E8F0; color: #334155; }}
    .badge-prov {{ background: #D8F3DC; color: #1B4332; border: 1px solid #95D5B2; }}
    .badge-live {{ background: #DCFCE7; color: #166534; border: 1px solid #86EFAC; }}
    .badge-cached {{ background: #FEF3C7; color: #92400E; border: 1px solid #FCD34D; }}
    .badge-sim {{ background: #E0F2FE; color: #075985; border: 1px solid #7DD3FC; }}
    /* Mobile-first large touch targets (>= 48px) and responsive readability */
    .stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {{
        min-height: 48px !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        padding: 0.55rem 1rem !important;
    }}
    @media (max-width: 640px) {{
        [data-testid="stMainBlockContainer"] {{
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            padding-top: 1.5rem !important;
        }}
        .og-kpi-grid {{ grid-template-columns: 1fr 1fr; gap: 0.65rem; }}
        .og-kpi-value {{ font-size: 1.28rem; }}
        .og-hero {{ padding: 1rem 1.05rem; }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

st.sidebar.title(f"🌴 {t('app_title', lang='en')}")
st.sidebar.caption(tr("version_badge"))

# Interface Mode selector (Farmer Mode default, Expert Mode preserves all 7 scientific pages)
mode_keys = ["farmer", "expert"]
if "ui_mode" not in st.session_state:
    st.session_state["ui_mode"] = "farmer"
ui_mode = st.sidebar.radio(
    tr("mode_label"),
    mode_keys,
    index=mode_keys.index(st.session_state["ui_mode"]),
    format_func=lambda m: tr(f"modes.{m}"),
    key=f"ui_mode_radio_{LANG}",
)
st.session_state["ui_mode"] = ui_mode

if ui_mode == "farmer":
    page_keys = ["home", "my_farm", "water_soil", "assistant", "reports"]
    if st.session_state.get("nav_farmer") not in page_keys:
        st.session_state["nav_farmer"] = "home"
    active_page = st.sidebar.radio(
        tr("navigation_label"),
        page_keys,
        format_func=lambda k: tr(f"farmer.pages.{k}"),
        key="nav_farmer",
    )
    selected_page_label = tr(f"farmer.pages.{active_page}")
else:
    # Navigation (preserving all 7 Advanced Analytics pages + Phase B/v0.8 Virtual Farm Simulator)
    page_keys = ["overview", "farm", "water", "salinity", "optimization", "virtual_farm", "evidence", "copilot"]
    if st.session_state.get("nav_expert") not in page_keys:
        st.session_state["nav_expert"] = "overview"
    active_page = st.sidebar.radio(
        tr("navigation_label"),
        page_keys,
        format_func=lambda k: tr(f"pages.{k}"),
        key="nav_expert",
    )
    selected_page_label = tr(f"pages.{active_page}")

# Backend startup health check & farm fetch
health_data, health_err = safe_api_get("/health", timeout=5.0, max_retries=2)
backend_online = bool(health_data and health_data.get("status") == "ok")
backend_err = health_err
backend_version = (health_data or {}).get("version", "?")
if backend_online:
    meta_resp, _ = safe_api_get("/meta", timeout=5.0, max_retries=1)
    public_demo_mode = bool((meta_resp or {}).get("public_demo_mode", False))
    if public_demo_mode:
        st.sidebar.success(f"✓ {tr('status.api_connected')} (v{backend_version})")
        st.sidebar.caption(
            "وضع العرض السحابي: بيانات تجريبية اصطناعية فقط. تخزين SQLite مؤقت ومعزول لكل جلسة ولا يُستخدم لبيانات مزارع حقيقية."
            if IS_AR
            else "Public Cloud Demo: Synthetic data only. SQLite storage is ephemeral and isolated per browser session (not for real farm records)."
        )
    else:
        st.sidebar.success(f"✓ {tr('status.api_connected')} ({API_ROOT} • v{backend_version})")
    farms_resp, farms_err = safe_api_get("/farms", timeout=8.0, max_retries=2)
    farms_data = (farms_resp or {}).get("farms", [])
    if farms_err:
        st.sidebar.warning(f"Farms unavailable: {farms_err}")
else:
    public_demo_mode = False
    st.sidebar.error(f"✕ {API_ROOT}")
    farms_data = []

# Input source mode
source_modes = ["synthetic", "saved_farm"]
source_mode_labels = {
    "synthetic": tr("sidebar.mode_synthetic"),
    "saved_farm": tr("sidebar.mode_saved_farm"),
}
source_mode = st.sidebar.radio(
    tr("sidebar.source_mode"),
    source_modes,
    format_func=lambda k: source_mode_labels[k],
    key="source_mode",
)

thresholds = load_thresholds()
DEFAULT_EFFICIENCY_PCT = float(thresholds["default_application_efficiency"].value)

# 3 synthetic presets (ET0, Kc, rain, eff, ECw, baseline_L, method, area, trees)
PRESETS = [
    (6.0, 0.9, 0.0, 85.0, 2.5, 8000.0, "drip", 1000.0, 50),
    (6.0, 0.9, 0.0, 85.0, 1.2, 12000.0, "drip", 1000.0, 50),
    (6.0, 0.9, 0.0, 85.0, 10.0, 8000.0, "drip", 1000.0, 50),
]
PRESET_KEYS = ["normal", "excess", "high_salinity"]

active_farm = farms_data[0] if farms_data else None
preset_idx = st.session_state.get("active_preset_idx", 0)

if source_mode == "synthetic":
    preset_idx = st.sidebar.selectbox(
        tr("sidebar.scenario_label"),
        range(3),
        index=preset_idx,
        format_func=lambda i: tr(f"sidebar.scenarios.{PRESET_KEYS[i]}"),
        key=f"preset_select_{LANG}",
    )
    st.session_state["active_preset_idx"] = preset_idx
    et_def, kc_def, rain_def, eff_def, ec_def, base_def, method_def, area_def, trees_def = PRESETS[preset_idx]
    lat_def, lon_def = 23.652, 53.706
    ece_alert_def, ecw_alert_def = 5.0, 2.7
    active_origin = "synthetic_demonstration"
    profile_ctx = {
        "id": f"synthetic-{PRESET_KEYS[preset_idx]}",
        "name": tr(f"sidebar.scenarios.{PRESET_KEYS[preset_idx]}"),
        "origin": "synthetic_demonstration",
        "latitude": lat_def,
        "longitude": lon_def,
    }
    state_tag = f"preset_{preset_idx}"
else:
    if farms_data:
        farm_idx = st.sidebar.selectbox(
            tr("sidebar.saved_farm_label"),
            range(len(farms_data)),
            format_func=lambda i: f"{farms_data[i]['name']} ({farms_data[i]['origin']})",
            key="saved_farm_select",
        )
        active_farm = farms_data[farm_idx]
        area_def = float(active_farm.get("area_m2") or 1000.0)
        trees_def = int(active_farm.get("tree_count") or 50)
        kc_def = float(active_farm.get("preferred_kc") or 0.9)
        eff_def = float(active_farm.get("preferred_efficiency_percent") or DEFAULT_EFFICIENCY_PCT)
        base_def = float(active_farm.get("baseline_daily_liters") or 8000.0)
        method_def = active_farm.get("irrigation_method") or "drip"
        lat_def = float(active_farm.get("latitude") if active_farm.get("latitude") is not None else 23.652)
        lon_def = float(active_farm.get("longitude") if active_farm.get("longitude") is not None else 53.706)
        ece_alert_def = float(active_farm.get("ece_alert_ds_m") or 5.0)
        ecw_alert_def = float(active_farm.get("ecw_alert_ds_m") or 2.7)
        active_origin = active_farm.get("origin") or "measured"
        profile_ctx = active_farm
        state_tag = f"farm_{active_farm['id']}"
    else:
        area_def, trees_def, kc_def, eff_def, base_def = 1000.0, 50, 0.9, DEFAULT_EFFICIENCY_PCT, 8000.0
        method_def, lat_def, lon_def = "drip", 23.652, 53.706
        ece_alert_def, ecw_alert_def = 5.0, 2.7
        active_origin = "synthetic_demonstration"
        profile_ctx = {"name": "Fallback", "origin": "synthetic_demonstration"}
        state_tag = "farm_none"
    et_def, rain_def, ec_def = 6.0, 0.0, 2.5

st.sidebar.info(tr("sidebar.sim_warning"))

# Weather & ET0 source controls
weather_meta: dict = {"provenance": active_origin, "days": []}
resolved_et0 = et_def
with st.sidebar.expander(tr("sidebar.weather_expander"), expanded=False):
    w_modes = ["manual", "open_meteo", "hargreaves"]
    w_mode = st.selectbox(
        tr("sidebar.weather_mode_label"),
        w_modes,
        format_func=lambda k: tr(f"sidebar.weather_modes.{k}"),
        key="weather_mode",
    )
    if w_mode == "open_meteo" and backend_online:
        if st.button(tr("sidebar.fetch_weather_btn"), key="btn_refresh_weather"):
            st.session_state.pop("cached_weather_resp", None)
        try:
            w_resp = api_get(
                "/weather/resolve",
                params={"latitude": lat_def, "longitude": lon_def, "forecast_days": 3, "mode": "auto"},
            )
            weather_meta = w_resp
            if w_resp.get("days"):
                resolved_et0 = float(w_resp["days"][0]["et0_fao_evapotranspiration_mm"])
                st.caption(f"{tr('provenance.' + w_resp.get('provenance', 'open_meteo_api'))}: {resolved_et0:.2f} mm/day")
        except (requests.RequestException, ValueError) as w_exc:
            st.warning(str(w_exc))
    elif w_mode == "hargreaves" and backend_online:
        tmax_in = st.number_input(tr("sidebar.tmax"), min_value=-10.0, max_value=60.0, value=38.0, key="hg_tmax")
        tmin_in = st.number_input(tr("sidebar.tmin"), min_value=-20.0, max_value=50.0, value=24.0, key="hg_tmin")
        try:
            w_resp = api_get(
                "/weather/resolve",
                params={
                    "latitude": lat_def,
                    "longitude": lon_def,
                    "mode": "hargreaves",
                    "tmax_c": tmax_in,
                    "tmin_c": max(min(tmin_in, tmax_in), -20.0),
                    "doy": datetime.now(timezone.utc).timetuple().tm_yday,
                },
            )
            weather_meta = w_resp
            if w_resp.get("days"):
                resolved_et0 = float(w_resp["days"][0]["et0_fao_evapotranspiration_mm"])
                st.caption(f"{tr('provenance.modeled_rule')}: {resolved_et0:.2f} mm/day")
        except (requests.RequestException, ValueError) as w_exc:
            st.warning(str(w_exc))

# Farm & water inputs
method_options = ["drip", "bubbler", "flood_basin", "sprinkler"]
salinity_kinds = ["ecw", "ece", "bulk_sensor"]

with st.sidebar.expander(tr("sidebar.farm_inputs_expander"), expanded=True):
    area = st.number_input(tr("sidebar.area_m2"), min_value=1.0, value=float(area_def), key=f"area_{state_tag}")
    trees = st.number_input(tr("sidebar.trees"), min_value=1, value=int(trees_def), key=f"trees_{state_tag}")
    method = st.selectbox(
        tr("sidebar.method"),
        method_options,
        index=method_options.index(method_def) if method_def in method_options else 0,
        format_func=lambda m: tr(f"sidebar.methods.{m}"),
        key=f"method_{state_tag}",
    )
    et_key = f"et_{state_tag}_{w_mode}_{round(resolved_et0, 3)}"
    et = st.number_input(tr("sidebar.et0"), min_value=0.0, max_value=30.0, value=float(resolved_et0), key=et_key)
    kc = st.number_input(tr("sidebar.kc"), min_value=0.0, max_value=2.0, value=float(kc_def), key=f"kc_{state_tag}")
    rain = st.number_input(tr("sidebar.rain"), min_value=0.0, value=float(rain_def), key=f"rain_{state_tag}")
    rain_origin_options = ["synthetic_demonstration", "measured", "weather_model"]
    default_rain_origin = active_origin if active_origin in rain_origin_options else "measured"
    rain_origin_val = st.selectbox(
        tr("sidebar.rain_origin"),
        rain_origin_options,
        index=rain_origin_options.index(default_rain_origin),
        format_func=lambda ro: tr(f"provenance.{ro}"),
        key=f"rain_origin_{state_tag}",
    )
    eff = st.number_input(tr("sidebar.eff"), min_value=1.0, max_value=100.0, value=float(eff_def), key=f"eff_{state_tag}")
    sal_kind = st.selectbox(
        tr("sidebar.salinity_kind"),
        salinity_kinds,
        format_func=lambda s: tr(f"sidebar.salinity_kinds.{s}"),
        key=f"salkind_{state_tag}",
    )
    ec_raw = st.number_input(tr("sidebar.ec_value"), min_value=0.0, value=float(ec_def), key=f"ec_{state_tag}")
    apply_ec25 = st.checkbox(tr("sidebar.apply_ec25"), value=False, key=f"ec25_{state_tag}")
    ec_val = ec_raw
    if apply_ec25:
        sample_temp = st.number_input(tr("sidebar.ec_temp"), min_value=0.0, max_value=60.0, value=25.0, key=f"ectemp_{state_tag}")
        ec_val = round(temp_correct_ec25(ec_raw, sample_temp), 3)
        st.caption(tr("status.ec25_applied", ec25=ec_val, raw=ec_raw, temp=sample_temp))

    prev_ece = None
    salinity_measured_at_iso: str | None = None
    if sal_kind == "ece":
        prev_ece = st.number_input(tr("sidebar.prev_ece"), min_value=0.0, value=max(0.0, ec_val - 0.2), key=f"pece_{state_tag}")
        has_sample_date = st.checkbox(
            tr("sidebar.salinity_measured_at_known"),
            value=False,
            key=f"saldate_known_{state_tag}",
        )
        if has_sample_date:
            sample_date = st.date_input(
                tr("sidebar.salinity_measured_at"),
                value=date.today(),
                max_value=date.today(),
                key=f"saldate_{state_tag}",
            )
            salinity_measured_at_iso = datetime(
                sample_date.year, sample_date.month, sample_date.day, tzinfo=timezone.utc
            ).isoformat()
    base = st.number_input(tr("sidebar.baseline"), min_value=0.0, value=float(base_def), key=f"base_{state_tag}")

# Main header
st.title(selected_page_label)
st.caption(tr("farmer.subtitle") if ui_mode == "farmer" else tr("app_subtitle"))

if not backend_online:
    st.error(tr("status.api_unavailable"))
    if backend_err:
        st.caption(backend_err)
    st.stop()

et0_origin = (
    "weather_model"
    if weather_meta.get("provenance") in {"open_meteo_api", "open_meteo_cache"}
    else ("measured" if active_origin == "measured" else "synthetic_demonstration")
)
salinity_payload: dict = {
    "kind": sal_kind,
    "value_ds_m": ec_val,
    "origin": active_origin if active_origin != "calculated" else "measured",
    "measured_at": salinity_measured_at_iso,
    "ece_alert_ds_m": ece_alert_def if sal_kind == "ece" else None,
    "ecw_alert_ds_m": ecw_alert_def if sal_kind == "ecw" else None,
    "previous_ece_ds_m": prev_ece,
}

payload = {
    "area_m2": area,
    "tree_count": trees,
    "et0_mm_per_day": et,
    "et0_origin": et0_origin,
    "kc": kc,
    "kc_origin": active_origin if active_origin != "calculated" else "measured",
    "efficiency_percent": eff,
    "effective_rain_mm_per_day": rain,
    "rain_origin": rain_origin_val,
    "reported_irrigation_l_per_day": base,
    "reported_irrigation_origin": "measured" if source_mode == "saved_farm" else "synthetic_demonstration",
    "irrigation_method": method,
    "scenario_origin": active_origin if active_origin != "calculated" else "measured",
    "salinity": salinity_payload,
}

try:
    result = api_post("/analyze", payload)
except (requests.RequestException, ValueError) as exc:
    st.error(tr("status.api_unavailable"))
    st.caption(str(exc))
    st.stop()

opt = result["v04_optimization"]
rows = opt["comparisons"]
baseline_assess = opt.get("baseline_assessment") or {}
baseline_risk = baseline_assess.get("risk") or {}
feasible_alts = opt.get("feasible_alternatives") or []
best_feasible = opt.get("best_feasible_alternative")
actionable_rec = opt.get("actionable_recommendation")
rec_status = opt.get("recommendation_status", "none_feasible")
selected = opt.get("recommended_candidate_id")
choice = actionable_rec or next((r for r in rows if r["candidate_id"] == selected), None)
ref_leaching = opt.get("reference_leaching")
target_inv = opt.get("target_inversion") or {}
yield_pot_rows = opt.get("yield_potential_comparisons") or []
mc_uncertainty = opt.get("monte_carlo_uncertainty")
measurement_intel = opt.get("measurement_intelligence") or {}
input_prov = result.get("input_provenance") or {}

prov_badge_key = weather_meta.get("provenance") or active_origin
if prov_badge_key == "open_meteo_api":
    freshness_label, freshness_cls = tr("farmer.data_label_live"), "badge-live"
elif prov_badge_key == "open_meteo_cache":
    freshness_label, freshness_cls = tr("farmer.data_label_cached"), "badge-cached"
elif opt.get("is_synthetic_demo", active_origin == "synthetic_demonstration"):
    freshness_label, freshness_cls = tr("farmer.data_label_simulated"), "badge-sim"
else:
    freshness_label, freshness_cls = tr("farmer.data_label_measured"), "badge-prov"

context_badge_txt = (
    tr("farmer.demo_status_badge")
    if opt.get("is_synthetic_demo", active_origin == "synthetic_demonstration")
    else tr("farmer.real_farm_status_badge")
)
st.markdown(
    f"<span class='og-badge badge-prov'>✓ {tr('status.api_connected')}</span>"
    f"<span class='og-badge {freshness_cls}'>{freshness_label}</span>"
    f"<span class='og-badge badge-prov'>{context_badge_txt}</span>"
    f"<span class='og-badge badge-prov'>{tr('provenance.' + prov_badge_key)}</span>"
    f"<span class='og-badge badge-prov'>{tr('sidebar.methods.' + method)}</span>",
    unsafe_allow_html=True,
)


def translate_rule(rk_obj: dict, fallback: str) -> str:
    key = rk_obj.get("key")
    params = rk_obj.get("params") or {}
    if not key:
        return fallback
    val = tr(f"rules.{key}", **params)
    return fallback if val == f"rules.{key}" else val


def render_metrics() -> None:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric(tr("metrics.baseline_l"), f"{base:,.0f}")
    b_ece = baseline_risk.get("ece_projected_ds_m")
    c2.metric(tr("metrics.baseline_ece"), f"{b_ece:.2f} dS/m" if b_ece is not None else "—")
    c3.metric(tr("metrics.crop_demand_l"), f"{result['crop']['gross_volume_l_per_day']:,.0f}")
    c4.metric(tr("metrics.screened_option"), selected or tr("metrics.none_selected"))
    if best_feasible:
        c5.metric(
            tr("metrics.feasible_alternative"),
            best_feasible["option_id"],
            delta=f"{best_feasible['daily_liters']:,.0f} L/d",
        )
    else:
        c5.metric(tr("metrics.feasible_alternative"), "—")

    if rec_status == "actionable" and actionable_rec:
        st.success(
            tr(
                "status.actionable_banner",
                option=actionable_rec["option_id"],
                liters=actionable_rec["daily_liters"],
                ece=actionable_rec["modeled_ece_ss"] or 0.0,
            )
        )
    elif rec_status == "feasible_requires_review" and best_feasible:
        st.warning(
            tr(
                "status.feasible_review_banner",
                option=best_feasible["option_id"],
                liters=best_feasible["daily_liters"],
                lf=best_feasible["leaching_fraction"] or 0.0,
                ece=best_feasible["modeled_ece_ss"] or 0.0,
            )
        )
    else:
        st.error(tr("status.none_feasible_banner"))

    # Baseline modeled salinity summary + explicit assumptions
    b_level = baseline_risk.get("level", "insufficient_evidence")
    b_risk_label = tr(f"risk_levels.{b_level}")
    if b_ece is not None and baseline_risk.get("lf") is not None:
        st.info(tr("status.baseline_salinity_card", ece=b_ece, lf=baseline_risk["lf"], risk=b_risk_label))
    elif baseline_risk.get("lf") == 0.0 and base > 0 and sal_kind == "ecw":
        st.info(tr("status.baseline_salinity_nodrain", risk=b_risk_label))
    else:
        st.info(tr("status.baseline_salinity_insufficient"))

    if baseline_assess.get("assumptions"):
        st.caption(f"{tr('status.baseline_assumptions_label')}: " + " • ".join(baseline_assess["assumptions"]))

    unverified = sorted({k for r in rows for k in r.get("unverified_constants", [])})
    if unverified:
        st.caption(tr("status.unverified_badge", keys=", ".join(unverified)))
    st.caption(tr("status.advisory_disclaimer"))


def render_charts_and_table() -> None:
    col_l, col_r = st.columns([1.35, 1.0])
    with col_l:
        if opt.get("frontier"):
            df_f = pd.DataFrame(opt["frontier"])
            ece_t_val = thresholds["ece_t"].value
            ece_90_val = thresholds["ece_90"].value
            candidate_max = max(
                [float(r["risk"]["ece_projected_ds_m"]) for r in rows if r["risk"].get("ece_projected_ds_m") is not None]
                + ([float(baseline_risk["ece_projected_ds_m"])] if baseline_risk.get("ece_projected_ds_m") is not None else []),
                default=0.0,
            )
            y_max = max(float(df_f["modeled_ece_ss"].max()), candidate_max, ece_90_val * 1.15) * 1.12

            fig = go.Figure()
            # Risk zone bands
            fig.add_hrect(y0=0, y1=ece_t_val, fillcolor="#DCFCE7", opacity=0.35, line_width=0)
            fig.add_hrect(y0=ece_t_val, y1=ece_90_val, fillcolor="#FEF3C7", opacity=0.35, line_width=0)
            fig.add_hrect(y0=ece_90_val, y1=y_max, fillcolor="#FEE2E2", opacity=0.25, line_width=0)

            fig.add_trace(
                go.Scatter(
                    x=df_f["daily_liters"],
                    y=df_f["modeled_ece_ss"],
                    mode="lines+markers",
                    name="FAO-29 Frontier",
                    line=dict(color="#1F6E4E", width=3),
                    marker=dict(
                        size=7,
                        color=["#16A34A" if pt.get("feasible") else "#94A3B8" for pt in opt["frontier"]],
                    ),
                    customdata=df_f["leaching_fraction"],
                    hovertemplate="%{x:,.0f} L/day<br>ECe_ss: %{y:.2f} dS/m<br>LF: %{customdata:.2f}<extra></extra>",
                )
            )
            if baseline_risk.get("ece_projected_ds_m") is not None and base > 0:
                fig.add_trace(
                    go.Scatter(
                        x=[base],
                        y=[baseline_risk["ece_projected_ds_m"]],
                        mode="markers+text",
                        name="S0",
                        text=["S0"],
                        textposition="bottom center",
                        marker=dict(size=13, symbol="diamond", color="#1D4ED8", line=dict(width=1.5, color="#FFFFFF")),
                    )
                )
            marker_colors = {"S1": "#D97706", "S2": "#DC2626", "S2_target": "#0F766E"}
            for r in rows:
                y_val = r["risk"]["ece_projected_ds_m"]
                if y_val is not None:
                    fig.add_trace(
                        go.Scatter(
                            x=[r["daily_liters_candidate"]],
                            y=[y_val],
                            mode="markers+text",
                            name=r["candidate_id"],
                            text=[r["candidate_id"]],
                            textposition="top center",
                            marker=dict(size=13, color=marker_colors.get(r["candidate_id"], "#1D4ED8"), line=dict(width=1.5, color="#FFFFFF")),
                        )
                    )
            if best_feasible and best_feasible.get("source") == "frontier":
                fig.add_trace(
                    go.Scatter(
                        x=[best_feasible["daily_liters"]],
                        y=[best_feasible["modeled_ece_ss"]],
                        mode="markers+text",
                        name=best_feasible["option_id"],
                        text=["F*"],
                        textposition="top right",
                        marker=dict(size=14, symbol="star", color="#0F766E", line=dict(width=1.5, color="#FFFFFF")),
                    )
                )
            fig.add_hline(y=ece_t_val, line_dash="dash", line_color="#15803D", annotation_text=tr("charts.threshold_100"))
            fig.add_hline(y=ece_90_val, line_dash="dot", line_color="#B91C1C", annotation_text=tr("charts.threshold_90"))
            fig.update_layout(
                title=dict(text=tr("charts.frontier_title"), y=0.96),
                xaxis_title=tr("charts.frontier_x"),
                yaxis_title=tr("charts.frontier_y"),
                yaxis_range=[0, y_max],
                xaxis=dict(automargin=True),
                yaxis=dict(automargin=True),
                margin=dict(l=45, r=20, t=55, b=75),
                legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info(tr("status.no_frontier"))

    with col_r:
        b_lvl = baseline_risk.get("level", "insufficient_evidence")
        vol_rows = [{"Strategy": "S0", "L/day": base, "Risk": tr(f"risk_levels.{b_lvl}")}]
        risk_color_map = {
            tr("risk_levels.low"): "#16A34A",
            tr("risk_levels.moderate"): "#D97706",
            tr("risk_levels.high"): "#DC2626",
            tr("risk_levels.insufficient_evidence"): "#64748B",
        }
        for r in rows:
            vol_rows.append(
                {
                    "Strategy": r["candidate_id"],
                    "L/day": r["daily_liters_candidate"],
                    "Risk": tr(f"risk_levels.{r['risk']['level']}"),
                }
            )
        if best_feasible and best_feasible.get("source") == "frontier":
            vol_rows.append(
                {
                    "Strategy": "F*",
                    "L/day": best_feasible["daily_liters"],
                    "Risk": tr(f"risk_levels.{best_feasible['risk_level']}"),
                }
            )
        fig_bar = px.bar(
            pd.DataFrame(vol_rows),
            x="Strategy",
            y="L/day",
            color="Risk",
            color_discrete_map=risk_color_map,
            title=tr("charts.volume_title"),
            labels={"L/day": tr("charts.volume_y"), "Strategy": tr("table.strategy")},
        )
        fig_bar.update_layout(
            xaxis=dict(automargin=True),
            yaxis=dict(automargin=True),
            margin=dict(l=45, r=20, t=55, b=45),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    table_rows = [
        {
            tr("table.strategy"): "S0",
            tr("table.daily_liters"): round(base, 1),
            tr("table.per_palm_liters"): round(baseline_assess["per_palm_liters"], 1) if baseline_assess.get("per_palm_liters") is not None else None,
            tr("table.delta_pct"): 0.0,
            tr("table.lf"): round(baseline_risk["lf"], 3) if baseline_risk.get("lf") is not None else None,
            tr("table.ece_ss"): round(baseline_risk["ece_projected_ds_m"], 2) if baseline_risk.get("ece_projected_ds_m") is not None else None,
            tr("table.risk"): tr(f"risk_levels.{baseline_risk.get('level', 'insufficient_evidence')}"),
            tr("table.expert_review"): "⚠" if baseline_risk.get("expert_review_required") else "✓",
        }
    ]
    for r in rows:
        risk = r["risk"]
        table_rows.append(
            {
                tr("table.strategy"): r["candidate_id"],
                tr("table.daily_liters"): round(r["daily_liters_candidate"], 1),
                tr("table.per_palm_liters"): round(r["per_palm_liters"], 1) if r["per_palm_liters"] is not None else None,
                tr("table.delta_pct"): round(r["water_saving_pct"], 1) if r["water_saving_pct"] is not None else None,
                tr("table.lf"): round(risk["lf"], 3) if risk.get("lf") is not None else None,
                tr("table.ece_ss"): round(risk["ece_projected_ds_m"], 2) if risk.get("ece_projected_ds_m") is not None else None,
                tr("table.risk"): tr(f"risk_levels.{risk['level']}"),
                tr("table.expert_review"): "⚠" if risk.get("expert_review_required") else "✓",
            }
        )
    if best_feasible and best_feasible.get("source") == "frontier":
        table_rows.append(
            {
                tr("table.strategy"): f"F* ({best_feasible['option_id']})",
                tr("table.daily_liters"): round(best_feasible["daily_liters"], 1),
                tr("table.per_palm_liters"): round(best_feasible["per_palm_liters"], 1) if best_feasible.get("per_palm_liters") is not None else None,
                tr("table.delta_pct"): round(best_feasible["water_saving_pct"], 1) if best_feasible.get("water_saving_pct") is not None else None,
                tr("table.lf"): round(best_feasible["leaching_fraction"], 3),
                tr("table.ece_ss"): round(best_feasible["modeled_ece_ss"], 2) if best_feasible.get("modeled_ece_ss") is not None else None,
                tr("table.risk"): tr(f"risk_levels.{best_feasible['risk_level']}"),
                tr("table.expert_review"): "⚠" if best_feasible.get("expert_review_required") else "✓",
            }
        )
    st.dataframe(pd.DataFrame(table_rows), hide_index=True, use_container_width=True)


def render_report_downloads(key_prefix: str) -> None:
    st.subheader(tr("reports.heading"))
    st.caption(tr("reports.caption"))
    bundle = build_report(profile_ctx, result, payload, weather_meta=weather_meta, lang=LANG)
    b1, b2, b3, b4 = st.columns(4)
    b1.download_button(
        tr("reports.dl_html"),
        data=render_report(bundle, "html", lang=LANG),
        file_name=f"oasisguard_report_{LANG}.html",
        mime="text/html",
        key=f"{key_prefix}_dl_html",
    )
    b2.download_button(
        tr("reports.dl_md"),
        data=render_report(bundle, "md", lang=LANG),
        file_name=f"oasisguard_report_{LANG}.md",
        mime="text/markdown",
        key=f"{key_prefix}_dl_md",
    )
    b3.download_button(
        tr("reports.dl_json"),
        data=render_report(bundle, "json", lang=LANG),
        file_name=f"oasisguard_report_{LANG}.json",
        mime="application/json",
        key=f"{key_prefix}_dl_json",
    )
    b4.download_button(
        tr("reports.dl_csv"),
        data=render_report(bundle, "csv", lang=LANG),
        file_name=f"oasisguard_comparison_{LANG}.csv",
        mime="text/csv",
        key=f"{key_prefix}_dl_csv",
    )
    st.caption(f"SHA-256 input hash: `{bundle.input_hash[:16]}...`")


# Page Routing
if ui_mode == "farmer":
    farmer_sum = build_farmer_summary(result, payload, profile_ctx, weather_meta=weather_meta, lang=LANG)
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    top_meas = (measurement_intel.get("top_priority_measurement") or {}) if isinstance(measurement_intel, dict) else {}

    # Mobile-friendly large touch-target top quick navigation bar
    f_nav_keys = ["home", "my_farm", "water_soil", "assistant", "reports"]
    f_nav_icons = {"home": "🏠", "my_farm": "🌴", "water_soil": "💧", "assistant": "💬", "reports": "📄"}
    qnav_cols = st.columns(len(f_nav_keys))
    for q_idx, fk in enumerate(f_nav_keys):
        qnav_cols[q_idx].button(
            f"{f_nav_icons[fk]} {tr(f'farmer.pages.{fk}')}",
            key=f"farmer_qnav_{fk}",
            type="primary" if active_page == fk else "secondary",
            use_container_width=True,
            on_click=navigate_workspace_page,
            args=(st.session_state, "nav_farmer", fk, f_nav_keys),
        )

    if farmer_sum["is_demo"]:
        st.info(tr("farmer.demo_banner"))

    if active_page == "home":
        with st.expander(f"📘 {tr('farmer.onboarding_title')}", expanded=False):
            for idx in range(1, 6):
                st.markdown(f"**{tr(f'farmer.onboarding_s{idx}_title')}**")
                st.write(tr(f"farmer.onboarding_s{idx}_body"))
            st.divider()
            st.markdown(f"**📱 {tr('farmer.install_app_title')}**")
            st.markdown(tr("farmer.install_app_body"))

        st.markdown(
            f"""
            <div class="og-hero">
                <h3>🌴 {farmer_sum['farm_name']}</h3>
                <p>🌤️ {farmer_sum['weather_summary']}</p>
                <p>🕒 {tr('farmer.last_updated')}: <span class="ltr-num">{now_str}</span> • {tr('farmer.data_source')}: {farmer_sum['data_source_label']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        saving_val_html = (
            f"{farmer_sum['modeled_saving_l']:,.0f} L/day ({farmer_sum['modeled_saving_pct']:.0f}%)"
            if farmer_sum["modeled_saving_l"] is not None
            else tr("farmer.kpi_no_saving")
        )
        saving_sub = tr("farmer.kpi_saving_note") if farmer_sum["modeled_saving_l"] is not None else tr("status.advisory_disclaimer")

        st.markdown(
            f"""
            <div class="og-kpi-grid">
                <div class="og-kpi">
                    <div class="og-kpi-label">💧 {tr('farmer.kpi_daily_water')}</div>
                    <div class="og-kpi-value ltr-num">{farmer_sum['daily_water_liters']:,.0f} L</div>
                    <div class="og-kpi-sub">{tr('sidebar.baseline')}: <span class="ltr-num">{farmer_sum['baseline_liters']:,.0f} L</span></div>
                </div>
                <div class="og-kpi">
                    <div class="og-kpi-label">🌴 {tr('farmer.kpi_per_palm')}</div>
                    <div class="og-kpi-value ltr-num">{farmer_sum['per_palm_liters']:,.0f} L</div>
                    <div class="og-kpi-sub">{tr('sidebar.trees')}: <span class="ltr-num">{trees}</span></div>
                </div>
                <div class="og-kpi">
                    <div class="og-kpi-label">🧂 {tr('farmer.kpi_salinity')}</div>
                    <div class="og-kpi-value"><span class="og-badge badge-{farmer_sum['salinity_level']}">{farmer_sum['salinity_label']}</span></div>
                    <div class="og-kpi-sub">{tr('sidebar.salinity_kinds.' + sal_kind)}: <span class="ltr-num">{ec_val:.2f} dS/m</span></div>
                </div>
                <div class="og-kpi">
                    <div class="og-kpi-label">📉 {tr('farmer.kpi_modeled_saving')}</div>
                    <div class="og-kpi-value ltr-num" style="font-size:1.15rem;">{saving_val_html}</div>
                    <div class="og-kpi-sub">{saving_sub}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.subheader(tr("farmer.guidance_heading"))
        if farmer_sum["guidance_tone"] == "success":
            st.success(f"**{farmer_sum['guidance_title']}**\n\n{farmer_sum['guidance_body']}")
        elif farmer_sum["guidance_tone"] == "warning":
            st.warning(f"**{farmer_sum['guidance_title']}**\n\n{farmer_sum['guidance_body']}")
        else:
            st.error(f"**{farmer_sum['guidance_title']}**\n\n{farmer_sum['guidance_body']}")

        if farmer_sum.get("show_why_review_low_salt"):
            with st.expander(f"🔎 {tr('farmer.why_review_low_salt_title')}", expanded=True):
                st.markdown(
                    "\n\n".join(
                        [
                            tr("farmer.why_review_low_salt_b1", base_l=f"{farmer_sum['baseline_liters']:,.0f}"),
                            tr("farmer.why_review_low_salt_b2"),
                            tr("farmer.why_review_low_salt_b3"),
                        ]
                    )
                )

        st.markdown(f"<div class='og-card'>{farmer_sum['salinity_explanation'].replace(chr(10), '<br/>')}</div>", unsafe_allow_html=True)

        # Phase C Measurement Intelligence — plain-language "Most Helpful Next Field Check"
        if top_meas:
            mi_title = top_meas.get("title_ar" if IS_AR else "title_en", "")
            mi_body = top_meas.get("plain_ar" if IS_AR else "plain_en", "")
            if mi_title or mi_body:
                st.markdown(
                    f"<div class='og-card'><strong>🧭 {tr('farmer.next_check_heading')}: {mi_title}</strong><br/>{mi_body}</div>",
                    unsafe_allow_html=True,
                )

        # Optional device-native voice read-aloud accessibility widget
        spoken_script = build_spoken_farm_summary(farmer_sum, top_measurement=top_meas, lang=LANG)
        components.html(
            render_voice_accessibility_html(spoken_script, mode="read_aloud", lang=LANG),
            height=105,
            scrolling=False,
        )

        st.subheader(f"🌱 {tr('farmer.visual_summary_heading')}")
        vf_home_state = build_virtual_farm_state(
            result,
            payload,
            farm_name=farmer_sum["farm_name"],
            alternative_mode="robust_mc",
            weather_day=(weather_meta.get("days") or [None])[0],
            lang=LANG,
        )
        components.html(
            render_virtual_farm_html(vf_home_state, compact=True, lang=LANG),
            height=435,
            scrolling=False,
        )

        with st.expander(f"💧 {tr('farmer.water_figures_guide_title')}", expanded=False):
            alt_l_val = farmer_sum.get("best_alternative_liters")
            b3_line = (
                tr("farmer.water_figures_guide_b3", alt_l=f"{alt_l_val:,.0f}")
                if alt_l_val is not None
                else tr("farmer.water_figures_guide_b3_none")
            )
            st.markdown(
                "\n\n".join(
                    [
                        tr("farmer.water_figures_guide_b1", crop_l=f"{farmer_sum['daily_water_liters']:,.0f}"),
                        tr("farmer.water_figures_guide_b2", base_l=f"{farmer_sum['baseline_liters']:,.0f}"),
                        b3_line,
                    ]
                )
            )

        with st.expander(f"📖 {tr('farmer.glossary_title')}", expanded=False):
            st.markdown(
                "\n\n".join(
                    [
                        tr("farmer.glossary_b1"),
                        tr("farmer.glossary_b2"),
                        tr("farmer.glossary_b3"),
                        tr("farmer.glossary_b4"),
                    ]
                )
            )

        st.button(
            f"💬 {tr('farmer.open_assistant_btn')}",
            key="btn_jump_assistant",
            use_container_width=True,
            on_click=navigate_workspace_page,
            args=(st.session_state, "nav_farmer", "assistant", ["home", "my_farm", "water_soil", "assistant", "reports"]),
        )

        with st.expander(tr("farmer.tech_details_expander"), expanded=False):
            render_metrics()

    elif active_page == "my_farm":
        st.write(tr("farmer.my_farm_intro"))
        st.markdown(f"**{tr('farm_page.saved_list')}**")
        if farms_data:
            st.dataframe(
                pd.DataFrame(farms_data)[["name", "area_m2", "tree_count", "irrigation_method", "baseline_daily_liters", "origin"]],
                hide_index=True,
                use_container_width=True,
            )
            edit_idx = st.selectbox(
                tr("farm_page.edit_heading"),
                range(len(farms_data)),
                format_func=lambda i: farms_data[i]["name"],
                key="farmer_edit_select",
            )
            f_sel = farms_data[edit_idx]
            with st.form("farmer_edit_farm_form"):
                fc1, fc2 = st.columns(2)
                f_name = fc1.text_input(tr("farm_page.farm_name"), value=f_sel["name"])
                f_area = fc2.number_input(tr("sidebar.area_m2"), min_value=1.0, value=float(f_sel["area_m2"]))
                f_trees = fc1.number_input(tr("sidebar.trees"), min_value=1, value=int(f_sel.get("tree_count") or 50))
                f_method = fc2.selectbox(
                    tr("sidebar.method"),
                    method_options,
                    index=method_options.index(f_sel["irrigation_method"]) if f_sel.get("irrigation_method") in method_options else 0,
                    format_func=lambda m: tr(f"sidebar.methods.{m}"),
                )
                f_base = fc1.number_input(tr("sidebar.baseline"), min_value=0.0, value=float(f_sel.get("baseline_daily_liters") or 8000.0))
                f_eff_farmer = fc2.number_input(tr("sidebar.eff"), min_value=1.0, max_value=100.0, value=float(f_sel.get("preferred_efficiency_percent") or DEFAULT_EFFICIENCY_PCT))
                f_lat = fc1.number_input(tr("farm_page.latitude"), min_value=-90.0, max_value=90.0, value=float(f_sel.get("latitude") or 23.652))
                f_lon = fc2.number_input(tr("farm_page.longitude"), min_value=-180.0, max_value=180.0, value=float(f_sel.get("longitude") or 53.706))
                f_notes = st.text_area(tr("farm_page.notes"), value=f_sel.get("notes") or "")
                if st.form_submit_button(tr("farm_page.save_btn")):
                    try:
                        api_patch(
                            f"/farms/{f_sel['id']}",
                            {
                                "name": f_name,
                                "area_m2": f_area,
                                "tree_count": int(f_trees),
                                "irrigation_method": f_method,
                                "preferred_efficiency_percent": f_eff_farmer,
                                "baseline_daily_liters": f_base,
                                "latitude": f_lat,
                                "longitude": f_lon,
                                "notes": f_notes,
                            },
                        )
                        st.success(tr("farm_page.saved_ok"))
                        st.rerun()
                    except (requests.RequestException, ValueError) as exc:
                        st.error(f"{tr('status.api_unavailable')} ({exc})")

        st.divider()
        st.subheader(tr("farm_page.create_heading"))
        with st.form("farmer_create_farm_form"):
            nc1, nc2 = st.columns(2)
            n_name = nc1.text_input(tr("farm_page.farm_name"), value="My Al Dhafra Palm Block")
            n_area = nc2.number_input(tr("sidebar.area_m2"), min_value=1.0, value=2000.0)
            n_trees = nc1.number_input(tr("sidebar.trees"), min_value=1, value=100)
            n_method = nc2.selectbox(tr("sidebar.method"), method_options, format_func=lambda m: tr(f"sidebar.methods.{m}"))
            n_base = nc1.number_input(tr("sidebar.baseline"), min_value=0.0, value=14000.0)
            n_eff_farmer = nc2.number_input(tr("sidebar.eff"), min_value=1.0, max_value=100.0, value=float(DEFAULT_EFFICIENCY_PCT))
            n_lat = nc1.number_input(tr("farm_page.latitude"), min_value=-90.0, max_value=90.0, value=23.13)
            n_lon = nc2.number_input(tr("farm_page.longitude"), min_value=-180.0, max_value=180.0, value=53.78)
            n_notes = st.text_area(tr("farm_page.notes"), value="Saved from Farm Dashboard.")
            if st.form_submit_button(tr("farm_page.create_btn")):
                try:
                    api_post(
                        "/farms",
                        {
                            "name": n_name,
                            "origin": "measured",
                            "area_m2": n_area,
                            "tree_count": int(n_trees),
                            "irrigation_method": n_method,
                            "preferred_efficiency_percent": n_eff_farmer,
                            "baseline_daily_liters": n_base,
                            "latitude": n_lat,
                            "longitude": n_lon,
                            "ece_alert_ds_m": 4.0,
                            "ecw_alert_ds_m": 2.7,
                            "notes": n_notes,
                        },
                    )
                    st.success(tr("farm_page.created_ok"))
                    st.rerun()
                except (requests.RequestException, ValueError) as exc:
                    st.error(f"{tr('status.api_unavailable')} ({exc})")

    elif active_page == "water_soil":
        st.write(tr("farmer.water_soil_intro"))
        ws1, ws2 = st.columns(2)
        with ws1:
            st.subheader(f"💧 {tr('farmer.water_section')}")
            st.markdown(
                f"<div class='og-card'>"
                f"<p><strong>{tr('farmer.kpi_daily_water')}:</strong> <span class='ltr-num'>{farmer_sum['daily_water_liters']:,.0f} L</span></p>"
                f"<p><strong>{tr('farmer.kpi_per_palm')}:</strong> <span class='ltr-num'>{farmer_sum['per_palm_liters']:,.0f} L</span></p>"
                f"<p><strong>{tr('sidebar.baseline')}:</strong> <span class='ltr-num'>{farmer_sum['baseline_liters']:,.0f} L</span></p>"
                f"<p>{farmer_sum['weather_summary']}</p>"
                f"</div>",
                unsafe_allow_html=True,
            )
            st.markdown(f"**{tr('farmer.weather_table_heading')}**")
            st.dataframe(
                pd.DataFrame(format_weather_display_rows(weather_meta, payload, lang=LANG)),
                hide_index=True,
                use_container_width=True,
            )
        with ws2:
            st.subheader(f"🧂 {tr('farmer.soil_section')}")
            st.markdown(
                f"<div class='og-card'>"
                f"<p><span class='og-badge badge-{farmer_sum['salinity_level']}'>{farmer_sum['salinity_label']}</span></p>"
                f"<p>{farmer_sum['salinity_explanation'].replace(chr(10), '<br/>')}</p>"
                f"<p><small>{tr('farmer.salt_rule_plain')}</small></p>"
                f"</div>",
                unsafe_allow_html=True,
            )
            if farmer_sum["guidance_tone"] == "success":
                st.success(f"**{farmer_sum['guidance_title']}**\n\n{farmer_sum['guidance_body']}")
            elif farmer_sum["guidance_tone"] == "warning":
                st.warning(f"**{farmer_sum['guidance_title']}**\n\n{farmer_sum['guidance_body']}")
            else:
                st.error(f"**{farmer_sum['guidance_title']}**\n\n{farmer_sum['guidance_body']}")

        with st.expander(tr("farmer.tech_details_expander"), expanded=False):
            render_charts_and_table()

    elif active_page == "assistant":
        st.info(tr("farmer.assistant_intro"))
        cp_status, cp_err = safe_api_get("/copilot/status", timeout=8.0, max_retries=2)
        if cp_status is None:
            cp_status = {"provider": "gemini", "model": "gemini-2.5-flash", "api_key_configured": False}
            st.warning(f"Assistant status check degraded ({cp_err}); using offline plain-language templates.")

        creds_ok = bool(cp_status.get("api_key_configured"))
        if st.session_state.get("farmer_copilot_last_creds_ok") != creds_ok:
            st.session_state["farmer_copilot_offline_toggle"] = not creds_ok
            st.session_state["farmer_copilot_last_creds_ok"] = creds_ok

        mode_badge = (
            tr("copilot.mode_llm", provider=cp_status.get("provider", "gemini"), model=cp_status.get("model", ""))
            if creds_ok
            else tr("copilot.mode_offline")
        )
        st.markdown(f"<span class='og-badge badge-prov'>{mode_badge}</span>", unsafe_allow_html=True)

        fc_l, fc_r = st.columns([2, 1])
        f_offline = fc_l.checkbox(tr("copilot.offline_toggle"), key="farmer_copilot_offline_toggle")
        if fc_r.button(tr("copilot.clear_btn"), key="farmer_copilot_clear"):
            st.session_state["farmer_copilot_messages"] = []
            st.rerun()

        f_ctx_fp = compute_copilot_context_fingerprint(
            workspace="Farm Dashboard",
            source_mode=source_mode,
            state_tag=state_tag,
            lang=LANG,
            analysis_payload=payload,
            weather_provenance=weather_meta.get("provenance"),
        )
        if sync_copilot_context(
            st.session_state,
            "farmer_copilot_messages",
            "farmer_copilot_context_fp",
            f_ctx_fp,
        ):
            st.info(
                f"تم تحديث سياق المساعد للبيانات الحالية: **{farmer_sum['farm_name']}**."
                if IS_AR
                else f"Assistant context refreshed for **{farmer_sum['farm_name']}** (previous scenario history cleared)."
            )

        f_dash_ctx = build_dashboard_context(
            workspace="Farm Dashboard",
            active_page=active_page,
            source_mode=source_mode,
            active_scenario=farmer_sum["farm_name"],
            salinity_level=farmer_sum["salinity_level"],
            salinity_label=farmer_sum["salinity_label"],
            salinity_reading=result.get("salinity"),
            modeled_baseline_ece=(baseline_assess.get("risk") or {}).get("ece_projected_ds_m"),
        )

        st.markdown(f"**{tr('copilot.quick_heading')}**")
        with st.expander(f"🎙️ {tr('farmer.voice_dictate_heading')}", expanded=False):
            components.html(
                render_voice_accessibility_html("", mode="dictate", lang=LANG),
                height=145,
                scrolling=False,
            )
        fq_cols = st.columns(2)
        f_quick = ["q_water", "q_salt", "q_save", "q_expert"]
        f_queued = None
        for idx, qk in enumerate(f_quick):
            q_txt = tr(f"farmer.{qk}")
            if fq_cols[idx % 2].button(q_txt, key=f"f_quick_{qk}", use_container_width=True):
                f_queued = q_txt

        for msg in st.session_state["farmer_copilot_messages"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("meta"):
                    st.caption(msg["meta"])

        f_input = st.chat_input(tr("copilot.input_placeholder"), key="farmer_chat_input")
        f_question = f_queued or f_input
        if f_question:
            f_hist = [{"role": m["role"], "content": m["content"]} for m in st.session_state["farmer_copilot_messages"][-8:]]
            st.session_state["farmer_copilot_messages"].append({"role": "user", "content": f_question})
            with st.chat_message("user"):
                st.markdown(f_question)
            with st.chat_message("assistant"):
                try:
                    cp_resp = api_post(
                        "/copilot/chat",
                        {
                            "question": f_question,
                            "lang": LANG,
                            "audience": "farmer",
                            "analysis": payload,
                            "farm_profile": profile_ctx,
                            "weather_meta": weather_meta,
                            "dashboard_context": f_dash_ctx,
                            "history": f_hist,
                            "offline_only": f_offline,
                        },
                        timeout=30,
                    )
                    reply_text = cp_resp["reply"]
                    st.markdown(reply_text)
                    st.session_state["farmer_copilot_messages"].append({"role": "assistant", "content": reply_text})
                except (requests.RequestException, ValueError) as exc:
                    st.error(f"{tr('copilot.error_msg')} ({exc})")

    else:  # farmer reports
        st.subheader(tr("farmer.report_title"))
        st.write(tr("farmer.report_intro"))
        bundle = build_report(profile_ctx, result, payload, weather_meta=weather_meta, lang=LANG)
        st.markdown(
            f"<div class='og-card'>"
            f"<strong>{farmer_sum['farm_name']}</strong> ({farmer_sum['data_source_label']})<br/>"
            f"{tr('farmer.kpi_daily_water')}: <strong>{farmer_sum['daily_water_liters']:,.0f} L</strong> • "
            f"{tr('farmer.kpi_per_palm')}: <strong>{farmer_sum['per_palm_liters']:,.0f} L</strong> • "
            f"{tr('farmer.kpi_salinity')}: <strong>{farmer_sum['salinity_label']}</strong><br/>"
            f"<em>{farmer_sum['guidance_title']}</em>"
            f"</div>",
            unsafe_allow_html=True,
        )
        rb1, rb2, rb3, rb4 = st.columns(4)
        rb1.download_button(
            tr("farmer.dl_farmer_html"),
            data=render_farmer_summary_report(bundle, farmer_sum, "html", lang=LANG),
            file_name=f"oasisguard_farmer_summary_{LANG}.html",
            mime="text/html",
            key="farmer_dl_html",
        )
        rb2.download_button(
            tr("farmer.dl_farmer_md"),
            data=render_farmer_summary_report(bundle, farmer_sum, "md", lang=LANG),
            file_name=f"oasisguard_farmer_summary_{LANG}.md",
            mime="text/markdown",
            key="farmer_dl_md",
        )
        rb3.download_button(
            tr("reports.dl_json"),
            data=render_report(bundle, "json", lang=LANG),
            file_name=f"oasisguard_report_{LANG}.json",
            mime="application/json",
            key="farmer_dl_json",
        )
        rb4.download_button(
            tr("reports.dl_csv"),
            data=render_report(bundle, "csv", lang=LANG),
            file_name=f"oasisguard_comparison_{LANG}.csv",
            mime="text/csv",
            key="farmer_dl_csv",
        )
        st.caption(f"SHA-256 input hash: `{bundle.input_hash[:16]}...` • {tr('status.advisory_disclaimer')}")

elif active_page == "overview":
    render_metrics()
    render_charts_and_table()
    render_report_downloads("overview")

elif active_page == "farm":
    st.subheader(tr("farm_page.heading"))
    st.caption(tr("farm_page.caption"))
    if farms_data:
        st.markdown(f"**{tr('farm_page.saved_list')}**")
        st.dataframe(
            pd.DataFrame(farms_data)[
                ["id", "name", "area_m2", "tree_count", "irrigation_method", "ece_alert_ds_m", "origin"]
            ],
            hide_index=True,
            use_container_width=True,
        )
        edit_idx = st.selectbox(
            tr("farm_page.edit_heading"),
            range(len(farms_data)),
            format_func=lambda i: farms_data[i]["name"],
            key="farm_edit_select",
        )
        f_sel = farms_data[edit_idx]
        with st.form("edit_farm_form"):
            c1, c2 = st.columns(2)
            f_name = c1.text_input(tr("farm_page.farm_name"), value=f_sel["name"])
            f_area = c2.number_input(tr("sidebar.area_m2"), min_value=1.0, value=float(f_sel["area_m2"]))
            f_trees = c1.number_input(tr("sidebar.trees"), min_value=1, value=int(f_sel.get("tree_count") or 50))
            f_method = c2.selectbox(
                tr("sidebar.method"),
                method_options,
                index=method_options.index(f_sel["irrigation_method"]) if f_sel.get("irrigation_method") in method_options else 0,
                format_func=lambda m: tr(f"sidebar.methods.{m}"),
            )
            f_kc = c1.number_input(tr("sidebar.kc"), min_value=0.0, max_value=2.0, value=float(f_sel.get("preferred_kc") or 0.9))
            f_eff = c2.number_input(tr("sidebar.eff"), min_value=1.0, max_value=100.0, value=float(f_sel.get("preferred_efficiency_percent") or DEFAULT_EFFICIENCY_PCT))
            f_base = c1.number_input(tr("sidebar.baseline"), min_value=0.0, value=float(f_sel.get("baseline_daily_liters") or 8000.0))
            f_ece_a = c2.number_input(tr("sidebar.ece_alert"), min_value=0.1, value=float(f_sel.get("ece_alert_ds_m") or 5.0))
            f_lat = c1.number_input(tr("farm_page.latitude"), min_value=-90.0, max_value=90.0, value=float(f_sel.get("latitude") or 23.652))
            f_lon = c2.number_input(tr("farm_page.longitude"), min_value=-180.0, max_value=180.0, value=float(f_sel.get("longitude") or 53.706))
            f_notes = st.text_area(tr("farm_page.notes"), value=f_sel.get("notes") or "")
            if st.form_submit_button(tr("farm_page.save_btn")):
                try:
                    api_patch(
                        f"/farms/{f_sel['id']}",
                        {
                            "name": f_name,
                            "area_m2": f_area,
                            "tree_count": int(f_trees),
                            "irrigation_method": f_method,
                            "preferred_kc": f_kc,
                            "preferred_efficiency_percent": f_eff,
                            "baseline_daily_liters": f_base,
                            "ece_alert_ds_m": f_ece_a,
                            "latitude": f_lat,
                            "longitude": f_lon,
                            "notes": f_notes,
                        },
                    )
                    st.success(tr("farm_page.saved_ok"))
                    st.rerun()
                except (requests.RequestException, ValueError) as exc:
                    st.error(f"{tr('status.api_unavailable')} ({exc})")

        if f_sel["id"] != "demo-al-dhafra":
            if st.button(tr("farm_page.delete_btn"), key="btn_delete_farm"):
                try:
                    api_delete(f"/farms/{f_sel['id']}")
                    st.success(tr("farm_page.deleted_ok"))
                    st.rerun()
                except (requests.RequestException, ValueError) as exc:
                    st.error(f"{tr('status.api_unavailable')} ({exc})")
        else:
            st.caption(tr("farm_page.demo_protected"))

    st.divider()
    st.subheader(tr("farm_page.create_heading"))
    with st.form("create_farm_form"):
        nc1, nc2 = st.columns(2)
        n_name = nc1.text_input(tr("farm_page.farm_name"), value="Liwa Block B")
        n_origin = nc2.selectbox(tr("farm_page.origin"), ["measured", "synthetic_demonstration"])
        n_area = nc1.number_input(tr("sidebar.area_m2"), min_value=1.0, value=2500.0)
        n_trees = nc2.number_input(tr("sidebar.trees"), min_value=1, value=120)
        n_method = nc1.selectbox(tr("sidebar.method"), method_options, format_func=lambda m: tr(f"sidebar.methods.{m}"))
        n_eff = nc2.number_input(tr("sidebar.eff"), min_value=1.0, max_value=100.0, value=float(DEFAULT_EFFICIENCY_PCT))
        n_kc = nc1.number_input(tr("sidebar.kc"), min_value=0.0, max_value=2.0, value=0.9)
        n_base = nc2.number_input(tr("sidebar.baseline"), min_value=0.0, value=16000.0)
        n_lat = nc1.number_input(tr("farm_page.latitude"), min_value=-90.0, max_value=90.0, value=23.13)
        n_lon = nc2.number_input(tr("farm_page.longitude"), min_value=-180.0, max_value=180.0, value=53.78)
        n_ece = nc1.number_input(tr("sidebar.ece_alert"), min_value=0.1, value=4.0)
        n_ecw = nc2.number_input(tr("sidebar.ecw_alert"), min_value=0.1, value=2.7)
        n_notes = st.text_area(tr("farm_page.notes"), value="User-entered farm block.")
        if st.form_submit_button(tr("farm_page.create_btn")):
            try:
                api_post(
                    "/farms",
                    {
                        "name": n_name,
                        "origin": n_origin,
                        "area_m2": n_area,
                        "tree_count": int(n_trees),
                        "irrigation_method": n_method,
                        "preferred_efficiency_percent": n_eff,
                        "preferred_kc": n_kc,
                        "baseline_daily_liters": n_base,
                        "latitude": n_lat,
                        "longitude": n_lon,
                        "ece_alert_ds_m": n_ece,
                        "ecw_alert_ds_m": n_ecw,
                        "notes": n_notes,
                    },
                )
                st.success(tr("farm_page.created_ok"))
                st.rerun()
            except (requests.RequestException, ValueError) as exc:
                st.error(f"{tr('status.api_unavailable')} ({exc})")

elif active_page == "water":
    render_metrics()
    m1, m2, m3 = st.columns(3)
    m1.metric(tr("metrics.etc_mm"), f"{result['crop']['etc_mm_per_day']:.2f}")
    m2.metric(tr("metrics.net_depth_mm"), f"{result['crop']['net_depth_mm_per_day']:.2f}")
    leach_vol = result["leaching"].get("gross_volume_l")
    m3.metric(tr("metrics.leaching_vol"), f"{leach_vol:,.0f}" if leach_vol is not None else "—")

    st.subheader(tr("water_page.weather_heading"))
    st.caption(tr("water_page.weather_caption"))
    if weather_meta.get("days"):
        st.markdown(f"**{tr('water_page.forecast_table')}**")
        st.dataframe(pd.DataFrame(weather_meta["days"]), hide_index=True, use_container_width=True)
        for note in weather_meta.get("notes", []):
            st.caption(f"• {note}")
    else:
        st.info(tr("sidebar.weather_modes.manual"))

    st.subheader(tr("water_page.rain_provenance_heading"))
    rain_prov_info = input_prov.get("rainfall") or {}
    if rain_prov_info:
        st.info(
            f"{tr('sidebar.rain')}: {rain_prov_info.get('effective_rain_mm_per_day', 0.0):.2f} mm/day "
            f"({tr('provenance.' + str(rain_prov_info.get('rain_origin', rain_origin_val)))}) — "
            f"{rain_prov_info.get('note', '')}"
        )

    st.subheader(tr("water_page.sensitivity_heading"))
    st.caption(tr("water_page.sensitivity_caption"))
    sens_df = pd.DataFrame(result.get("et0_sensitivity", []))
    if not sens_df.empty:
        fig_s = px.line(
            sens_df,
            x="et0_mm",
            y="gross_volume_l",
            markers=True,
            title=tr("charts.sensitivity_title"),
            labels={"et0_mm": tr("charts.sensitivity_x"), "gross_volume_l": tr("charts.sensitivity_y")},
        )
        fig_s.update_traces(line_color="#1F6E4E")
        st.plotly_chart(fig_s, use_container_width=True)

elif active_page == "salinity":
    st.info(tr("salinity_page.separation_notice"))
    st.subheader(tr("salinity_page.single_reading_heading"))
    sal_block = result.get("salinity") or {}
    c1, c2, c3 = st.columns(3)
    c1.metric(tr("sidebar.salinity_kind"), tr(f"sidebar.salinity_kinds.{sal_kind}"))
    c2.metric(tr("sidebar.ec_value"), f"{ec_val:.2f} dS/m")
    raw_status = sal_block.get("status", "—")
    status_display = raw_status.replace("_", " ").capitalize()
    c3.metric(tr("table.risk"), status_display)
    if sal_block.get("message"):
        st.caption(sal_block["message"])

    st.subheader(tr("salinity_page.candidate_rubric_heading"))
    rubric_items = []
    if baseline_assess:
        rubric_items.append(("S0 (Baseline)", baseline_risk))
    for r in rows:
        rubric_items.append((r["candidate_id"], r["risk"]))
    for label_id, risk in rubric_items:
        lvl = risk.get("level", "insufficient_evidence")
        with st.container():
            st.markdown(
                f"<div class='og-card'><strong>{label_id}</strong> "
                f"<span class='og-badge badge-{lvl}'>{tr('risk_levels.' + lvl)}</span></div>",
                unsafe_allow_html=True,
            )
            rk_list = risk.get("fired_rule_keys") or []
            raw_list = risk.get("fired_rules") or []
            if rk_list:
                for rk, raw in zip(rk_list, raw_list + [""] * len(rk_list)):
                    st.write(f"• {translate_rule(rk, raw)}")
            else:
                for raw in raw_list:
                    st.write(f"• {raw}")
            missing = risk.get("missing_evidence") or []
            st.caption(
                f"{tr('salinity_page.missing_evidence')}: {', '.join(missing) if missing else tr('salinity_page.no_missing')}"
            )

elif active_page == "optimization":
    render_metrics()
    st.caption(tr("optimization_page.strategy_defs"))
    render_charts_and_table()
    st.subheader(tr("optimization_page.feasible_frontier_heading"))
    if feasible_alts:
        f_df = pd.DataFrame(
            [
                {
                    tr("table.strategy"): x["option_id"],
                    tr("table.daily_liters"): round(x["daily_liters"], 1),
                    tr("table.per_palm_liters"): round(x["per_palm_liters"], 1) if x.get("per_palm_liters") is not None else None,
                    tr("table.lf"): round(x["leaching_fraction"], 3) if x.get("leaching_fraction") is not None else None,
                    tr("table.ece_ss"): round(x["modeled_ece_ss"], 2) if x.get("modeled_ece_ss") is not None else None,
                    tr("table.expert_review"): "⚠" if x.get("expert_review_required") else "✓",
                }
                for x in feasible_alts
            ]
        )
        st.dataframe(f_df, hide_index=True, use_container_width=True)
    else:
        st.info(tr("optimization_page.no_feasible_frontier"))

    if ref_leaching:
        st.subheader(tr("optimization_page.ref_leaching_heading"))
        conv_ref = ref_leaching.get("conventional_fao29") or {}
        hf_ref = ref_leaching.get("high_frequency_fao29") or {}
        ref_df = pd.DataFrame(
            [
                {
                    tr("table.strategy"): "Conventional FAO-29 (40-30-20-10)",
                    "Formula": conv_ref.get("formula"),
                    tr("table.lf"): round(conv_ref["lr"], 4) if conv_ref.get("lr") is not None else None,
                    tr("table.ece_ss"): round(conv_ref["modeled_ece_ss_ds_m"], 2) if conv_ref.get("modeled_ece_ss_ds_m") is not None else None,
                },
                {
                    tr("table.strategy"): "High-Frequency Drip FAO-29",
                    "Formula": hf_ref.get("formula"),
                    tr("table.lf"): round(hf_ref["lr"], 4) if hf_ref.get("lr") is not None else None,
                    tr("table.ece_ss"): round(hf_ref["modeled_ece_ss_ds_m"], 2) if hf_ref.get("modeled_ece_ss_ds_m") is not None else None,
                },
            ]
        )
        st.dataframe(ref_df, hide_index=True, use_container_width=True)
        with st.expander(tr("optimization_page.drip_limitation_heading"), expanded=False):
            st.write(tr("optimization_page.drip_limitation_body"))

    if yield_pot_rows:
        st.subheader(tr("optimization_page.yield_potential_heading"))
        st.caption(tr("optimization_page.yield_potential_caption"))
        yp_df = pd.DataFrame(
            [
                {
                    tr("table.target_ece"): yp.get("target_ece_ds_m"),
                    tr("table.theoretical_yield_pct"): f"{yp.get('fao29_table4_yield_pct')}% ({yp.get('maas_hoffman_relative_yield_pct')}%)",
                    tr("table.lf"): round(yp["lf_required"], 3) if yp.get("lf_required") is not None else None,
                    tr("table.daily_liters"): round(yp["daily_liters"], 1) if yp.get("daily_liters") is not None else None,
                    tr("table.ece_ss"): round(yp["modeled_ece_ss_ds_m"], 2) if yp.get("modeled_ece_ss_ds_m") is not None else None,
                    tr("table.target_status"): (
                        "Conservative default target"
                        if yp.get("is_default_target")
                        else "Exploratory (review-only, never actionable)"
                    ),
                }
                for yp in yield_pot_rows
            ]
        )
        st.dataframe(yp_df, hide_index=True, use_container_width=True)
        st.warning(tr("optimization_page.yield_potential_exploratory_note"))

    st.divider()
    st.subheader(tr("optimization_page.uncertainty_heading"))
    st.caption(tr("optimization_page.uncertainty_caption"))
    mc_c1, mc_c2 = st.columns(2)
    mc_sat_pct = mc_c1.slider(
        tr("optimization_page.uncertainty_target_slider"),
        min_value=60,
        max_value=99,
        value=85,
        step=1,
        key="opt_mc_sat_target",
    )
    mc_n_samples = mc_c2.selectbox(
        tr("optimization_page.uncertainty_samples_select"),
        [500, 1000, 2000],
        index=1,
        key="opt_mc_n_samples",
    )
    active_mc = mc_uncertainty
    if mc_sat_pct != 85 or mc_n_samples != 1000:
        mc_payload = dict(payload)
        mc_payload["uncertainty"] = {
            "enabled": True,
            "n_samples": int(mc_n_samples),
            "seed": 42,
            "min_satisfaction_fraction": round(mc_sat_pct / 100.0, 2),
        }
        try:
            mc_res = api_post("/analyze", mc_payload)
            active_mc = (mc_res.get("v04_optimization") or {}).get("monte_carlo_uncertainty")
        except (requests.RequestException, ValueError):
            active_mc = mc_uncertainty

    if active_mc and active_mc.get("available"):
        rob_alt = active_mc.get("min_water_robust_alternative")
        if rob_alt:
            st.info(
                tr(
                    "optimization_page.uncertainty_robust_card",
                    option=rob_alt["option_id"],
                    liters=rob_alt["daily_liters"],
                    sat=rob_alt["constraint_satisfaction_fraction"],
                    wf=rob_alt["water_demand_failure_fraction"],
                    p50=rob_alt["ece_ss_p50_ds_m"] or 0.0,
                    p05=rob_alt["ece_ss_p05_ds_m"] or 0.0,
                    p95=rob_alt["ece_ss_p95_ds_m"] or 0.0,
                )
            )
        else:
            st.warning(tr("optimization_page.uncertainty_no_robust"))
        st.caption(tr("optimization_page.uncertainty_guardrail_banner"))

        mc_frontier_pts = [
            r for r in (active_mc.get("candidates") or [])
            if r.get("source") == "frontier" and r.get("ece_ss_p50_ds_m") is not None
        ]
        if mc_frontier_pts:
            mc_df = pd.DataFrame(mc_frontier_pts).sort_values("daily_liters")
            fig_mc = go.Figure()
            fig_mc.add_trace(
                go.Scatter(
                    x=list(mc_df["daily_liters"]) + list(mc_df["daily_liters"])[::-1],
                    y=list(mc_df["ece_ss_p95_ds_m"]) + list(mc_df["ece_ss_p05_ds_m"])[::-1],
                    fill="toself",
                    fillcolor="rgba(31, 110, 78, 0.18)",
                    line=dict(color="rgba(255,255,255,0)"),
                    name="p05–p95 ECe Band",
                )
            )
            fig_mc.add_trace(
                go.Scatter(
                    x=mc_df["daily_liters"],
                    y=mc_df["ece_ss_p50_ds_m"],
                    mode="lines+markers",
                    name="Median ECe (p50)",
                    line=dict(color="#1B4332", width=2.5),
                )
            )
            fig_mc.add_hline(y=thresholds["ece_t"].value, line_dash="dash", line_color="#15803D", annotation_text=tr("charts.threshold_100"))
            fig_mc.update_layout(
                title=tr("optimization_page.uncertainty_chart_title"),
                xaxis_title=tr("charts.frontier_x"),
                yaxis_title=tr("charts.frontier_y"),
                margin=dict(l=45, r=20, t=55, b=50),
            )
            st.plotly_chart(fig_mc, use_container_width=True)

        mc_summary_rows = [
            r for r in (active_mc.get("candidates") or [])
            if r.get("source") == "candidate" or (rob_alt and r.get("option_id") == rob_alt.get("option_id"))
        ]
        if mc_summary_rows:
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            tr("table.strategy"): r["option_id"],
                            tr("table.daily_liters"): round(r["daily_liters"], 1),
                            tr("table.mc_satisfaction"): round(r["constraint_satisfaction_fraction"] * 100.0, 1),
                            tr("table.mc_water_fail"): round(r["water_demand_failure_fraction"] * 100.0, 1),
                            tr("table.mc_salt_exceed"): round(r["salinity_exceedance_fraction"] * 100.0, 1),
                            tr("table.mc_ece_band"): (
                                f"{r['ece_ss_p50_ds_m']:.2f} [{r['ece_ss_p05_ds_m']:.2f}–{r['ece_ss_p95_ds_m']:.2f}]"
                                if r.get("ece_ss_p50_ds_m") is not None
                                else "—"
                            ),
                        }
                        for r in mc_summary_rows
                    ]
                ),
                hide_index=True,
                use_container_width=True,
            )
        with st.expander(tr("optimization_page.uncertainty_assumptions_expander"), expanded=False):
            st.dataframe(pd.DataFrame(active_mc.get("distribution_assumptions") or []), hide_index=True, use_container_width=True)
            st.caption(active_mc.get("probability_disclaimer", ""))
    else:
        st.info(tr("status.no_frontier"))

    # Phase C — Measurement Intelligence (Calculated Decision Sensitivity)
    st.divider()
    st.subheader(tr("optimization_page.mi_heading"))
    st.caption(tr("optimization_page.mi_caption"))
    mi_gaps = measurement_intel.get("blocking_evidence_gaps") or []
    mi_rank = measurement_intel.get("parameter_sensitivity_ranking") or []
    if mi_gaps:
        st.markdown(f"**{tr('optimization_page.mi_blocking_heading')}**")
        for g in mi_gaps:
            g_t = g.get("title_ar" if IS_AR else "title_en", "")
            g_p = g.get("plain_ar" if IS_AR else "plain_en", "")
            st.warning(f"**{g_t}** — {g_p}")
    else:
        st.caption(tr("optimization_page.mi_no_blocking"))
    if mi_rank:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        tr("optimization_page.mi_col_rank"): r["rank"],
                        tr("optimization_page.mi_col_param"): r["label_ar" if IS_AR else "label_en"],
                        tr("optimization_page.mi_col_score"): r["decision_sensitivity_score"],
                        tr("optimization_page.mi_col_vol_red"): r["robust_volume_reduction_l"],
                        tr("optimization_page.mi_col_sat_gain"): r["satisfaction_gain_pct"],
                        tr("optimization_page.mi_col_ece_red"): r["ece_band_width_reduction_ds_m"],
                        tr("optimization_page.mi_col_how"): r["measurement_method_ar" if IS_AR else "measurement_method_en"],
                    }
                    for r in mi_rank
                ]
            ),
            hide_index=True,
            use_container_width=True,
        )
    if measurement_intel.get("methodology_disclaimer"):
        st.caption(measurement_intel["methodology_disclaimer"])
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader(tr("optimization_page.assumptions_heading"))
        if rows:
            for item in rows[0].get("assumptions", []):
                st.write(f"• {item}")
    with col_b:
        st.subheader(tr("optimization_page.limitations_heading"))
        for item in result.get("limitations", []):
            st.write(f"• {item}")
    render_report_downloads("opt")

elif active_page == "virtual_farm":
    st.info(tr("virtual_farm.intro"))

    # Initialize simulator controls from active sidebar values on first visit
    if "vf_base_l" not in st.session_state:
        st.session_state["vf_base_l"] = float(base)
    if "vf_ecw" not in st.session_state:
        st.session_state["vf_ecw"] = float(ec_val if sal_kind == "ecw" else 2.5)
    if "vf_et0" not in st.session_state:
        st.session_state["vf_et0"] = float(et)
    if "vf_trees" not in st.session_state:
        st.session_state["vf_trees"] = int(trees)
    if "vf_eff" not in st.session_state:
        st.session_state["vf_eff"] = float(eff)

    st.markdown(f"**{tr('virtual_farm.presets_heading')}**")
    vp1, vp2, vp3 = st.columns(3)
    if vp1.button(tr("sidebar.scenarios.normal"), key="vf_pre_norm", use_container_width=True):
        st.session_state["vf_base_l"] = 8000.0
        st.session_state["vf_ecw"] = 2.5
        st.session_state["vf_et0"] = 6.0
        st.session_state["vf_trees"] = 50
        st.session_state["vf_eff"] = 85.0
    if vp2.button(tr("sidebar.scenarios.excess"), key="vf_pre_exc", use_container_width=True):
        st.session_state["vf_base_l"] = 12000.0
        st.session_state["vf_ecw"] = 1.2
        st.session_state["vf_et0"] = 6.0
        st.session_state["vf_trees"] = 50
        st.session_state["vf_eff"] = 85.0
    if vp3.button(tr("sidebar.scenarios.high_salinity"), key="vf_pre_hi", use_container_width=True):
        st.session_state["vf_base_l"] = 8000.0
        st.session_state["vf_ecw"] = 10.0
        st.session_state["vf_et0"] = 6.0
        st.session_state["vf_trees"] = 50
        st.session_state["vf_eff"] = 85.0

    # Historical / Multi-Day Weather Playback (uses verified archive when available, else live/cached Open-Meteo days)
    hist_weather = load_verified_historical_weather()
    playback_days: list[dict] = []
    selected_weather_day: dict | None = None
    with st.expander(f"🗓️ {tr('virtual_farm.playback_heading')}", expanded=bool(hist_weather)):
        if hist_weather is not None:
            st.success(
                tr(
                    "virtual_farm.playback_verified_hist",
                    source=hist_weather["source"],
                    date_range=hist_weather["date_range"],
                    attribution=hist_weather["attribution"],
                )
            )
            playback_days = hist_weather["days"]
        elif weather_meta.get("days"):
            playback_days = list(weather_meta["days"])
            st.info(tr("virtual_farm.playback_live_days", count=len(playback_days)))
        else:
            st.caption(tr("virtual_farm.playback_unavailable"))

        if playback_days:
            day_idx = st.slider(
                tr("virtual_farm.playback_day_slider"),
                min_value=0,
                max_value=len(playback_days) - 1,
                value=0,
                format="%d",
                key="vf_playback_idx",
            )
            selected_weather_day = playback_days[day_idx]
            st.caption(
                f"📅 {selected_weather_day.get('date')} • "
                f"ET₀: {selected_weather_day.get('et0_fao_evapotranspiration_mm')} mm/day • "
                f"Tmax/Tmin: {selected_weather_day.get('temperature_2m_max_c', '—')} / {selected_weather_day.get('temperature_2m_min_c', '—')} °C"
            )

    st.subheader(tr("virtual_farm.controls_heading"))
    vc1, vc2, vc3 = st.columns(3)
    vf_base_l = vc1.slider(
        tr("sidebar.baseline"),
        min_value=1000.0,
        max_value=25000.0,
        step=250.0,
        key="vf_base_l",
    )
    vf_ecw = vc2.slider(
        tr("sidebar.salinity_kinds.ecw") + " (dS/m)",
        min_value=0.2,
        max_value=14.0,
        step=0.1,
        key="vf_ecw",
    )
    if selected_weather_day and selected_weather_day.get("et0_fao_evapotranspiration_mm") is not None:
        vf_et0 = vc3.slider(
            tr("sidebar.et0"),
            min_value=1.0,
            max_value=14.0,
            value=max(1.0, min(14.0, float(selected_weather_day["et0_fao_evapotranspiration_mm"]))),
            step=0.2,
            key=f"vf_et0_day_{selected_weather_day.get('date', '0')}",
        )
    else:
        vf_et0 = vc3.slider(
            tr("sidebar.et0"),
            min_value=1.0,
            max_value=14.0,
            step=0.2,
            key="vf_et0",
        )
    vc4, vc5, vc6 = st.columns(3)
    vf_trees = vc4.slider(
        tr("sidebar.trees"),
        min_value=5,
        max_value=300,
        step=5,
        key="vf_trees",
    )
    vf_eff = vc5.slider(
        tr("sidebar.eff"),
        min_value=50.0,
        max_value=98.0,
        step=1.0,
        key="vf_eff",
    )
    vf_alt_modes = ["robust_mc", "best_feasible", "s2_reference"]
    vf_alt_mode = vc6.selectbox(
        tr("virtual_farm.compare_mode_label"),
        vf_alt_modes,
        format_func=lambda m: tr(f"virtual_farm.compare_modes.{m}"),
        key="vf_alt_mode",
    )

    vf_payload = {
        "area_m2": float(area),
        "tree_count": int(vf_trees),
        "et0_mm_per_day": float(vf_et0),
        "et0_origin": "weather_model" if selected_weather_day else et0_origin,
        "kc": float(kc),
        "kc_origin": active_origin if active_origin != "calculated" else "measured",
        "efficiency_percent": float(vf_eff),
        "effective_rain_mm_per_day": float(rain),
        "rain_origin": rain_origin_val,
        "reported_irrigation_l_per_day": float(vf_base_l),
        "reported_irrigation_origin": "measured" if source_mode == "saved_farm" else "synthetic_demonstration",
        "irrigation_method": method,
        "scenario_origin": active_origin if active_origin != "calculated" else "measured",
        "salinity": {
            "kind": "ecw",
            "value_ds_m": float(vf_ecw),
            "origin": active_origin if active_origin != "calculated" else "measured",
            "ecw_alert_ds_m": ecw_alert_def,
        },
        "uncertainty": {"enabled": True, "n_samples": 1000, "seed": 42, "min_satisfaction_fraction": 0.85},
    }
    try:
        vf_result = api_post("/analyze", vf_payload)
    except (requests.RequestException, ValueError) as exc:
        st.error(f"{tr('status.api_unavailable')} ({exc})")
        vf_result = result

    vf_state = build_virtual_farm_state(
        vf_result,
        vf_payload,
        farm_name=str(profile_ctx.get("name", "Al Dhafra Date Palm Block")),
        alternative_mode=vf_alt_mode,
        weather_day=selected_weather_day,
        lang=LANG,
    )

    components.html(
        render_virtual_farm_html(vf_state, compact=False, lang=LANG),
        height=550,
        scrolling=False,
    )

    st.subheader(tr("virtual_farm.comparison_table_heading"))
    vf_panels = [p for p in (vf_state["baseline"], vf_state.get("alternative")) if p is not None]
    st.dataframe(
        pd.DataFrame(
            [
                {
                    tr("table.strategy"): p["title"],
                    tr("table.daily_liters"): p["daily_liters"],
                    tr("table.per_palm_liters"): p["per_palm_liters"],
                    tr("table.lf"): round(p["lf"], 3) if p.get("lf") is not None else None,
                    tr("table.ece_ss"): p["modeled_ece_ss_ds_m"],
                    tr("table.mc_satisfaction"): p["mc_satisfaction_pct"],
                    tr("table.mc_water_fail"): p["mc_water_fail_pct"],
                    tr("table.risk"): tr(f"risk_levels.{p['risk_level']}"),
                    tr("table.expert_review"): "⚠" if p.get("expert_review_required") else "✓",
                }
                for p in vf_panels
            ]
        ),
        hide_index=True,
        use_container_width=True,
    )

    with st.expander(tr("virtual_farm.layers_heading"), expanded=False):
        layer_rows = []
        for p in vf_panels:
            for lay in p.get("layers") or []:
                layer_rows.append(
                    {
                        tr("table.strategy"): p["panel_id"],
                        "Layer": f"{lay['quarter_id']} ({lay['depth_band']})",
                        "Uptake (%)": lay["uptake_pct"],
                        tr("table.ece_ss"): lay["ece_mid_ds_m"],
                        tr("table.risk"): tr(f"risk_levels.{lay['status']}"),
                    }
                )
        st.dataframe(pd.DataFrame(layer_rows), hide_index=True, use_container_width=True)

    st.warning(tr("virtual_farm.conceptual_notice"))

elif active_page == "evidence":
    st.write(tr("evidence_page.summary"))
    st.subheader(tr("evidence_page.registry_heading"))
    reg_df = pd.DataFrame([x.model_dump() for x in thresholds.values()])
    st.dataframe(reg_df, hide_index=True, use_container_width=True)

    st.subheader(tr("evidence_page.ml_iot_heading"))
    fc, fc_err = safe_api_get("/forecast/status", timeout=8.0, max_retries=2)
    iot, iot_err = safe_api_get("/iot/contract", timeout=8.0, max_retries=2)
    ec1, ec2 = st.columns(2)
    if fc is not None:
        ec1.metric(tr("evidence_page.ml_status"), str(fc.get("predictions_served", False)))
        ec1.caption(fc.get("reason", ""))
    else:
        ec1.metric(tr("evidence_page.ml_status"), "Unavailable")
        ec1.warning(f"Forecast boundary check failed: {fc_err}")
    if iot is not None:
        ec2.metric(tr("evidence_page.iot_status"), str(iot.get("connected", False)))
        ec2.caption(iot.get("note", ""))
    else:
        ec2.metric(tr("evidence_page.iot_status"), "Unavailable")
        ec2.warning(f"IoT contract check failed: {iot_err}")
    st.info(tr("evidence_page.iot_arch_note"))

else:  # copilot
    st.info(tr("copilot.intro"))
    cp_status, cp_err = safe_api_get("/copilot/status", timeout=8.0, max_retries=2)
    if cp_status is None:
        cp_status = {"provider": "gemini", "model": "gemini-2.5-flash", "api_key_configured": False}
        st.warning(f"Copilot status check degraded ({cp_err}); defaulting to offline template mode.")

    creds_ok = bool(cp_status.get("api_key_configured"))
    mode_badge = (
        tr("copilot.mode_llm", provider=cp_status.get("provider", "gemini"), model=cp_status.get("model", ""))
        if creds_ok
        else tr("copilot.mode_offline")
    )
    st.markdown(
        f"<span class='og-badge badge-prov'>{mode_badge}</span>"
        f"<span class='og-badge badge-prov'>{tr('copilot.grounded_badge')}</span>",
        unsafe_allow_html=True,
    )
    st.caption(tr("copilot.creds_ok") if creds_ok else tr("copilot.creds_missing"))

    # Sync default offline checkbox if backend credential availability changed
    if st.session_state.get("copilot_last_creds_ok") != creds_ok:
        st.session_state["copilot_offline_toggle"] = not creds_ok
        st.session_state["copilot_last_creds_ok"] = creds_ok

    ctrl_l, ctrl_r = st.columns([2, 1])
    offline_only = ctrl_l.checkbox(
        tr("copilot.offline_toggle"),
        key="copilot_offline_toggle",
    )
    if ctrl_r.button(tr("copilot.clear_btn"), key="copilot_clear"):
        st.session_state["copilot_messages"] = []
        st.rerun()

    e_ctx_fp = compute_copilot_context_fingerprint(
        workspace="Advanced Analytics",
        source_mode=source_mode,
        state_tag=state_tag,
        lang=LANG,
        analysis_payload=payload,
        weather_provenance=weather_meta.get("provenance"),
    )
    if sync_copilot_context(
        st.session_state,
        "copilot_messages",
        "copilot_context_fp",
        e_ctx_fp,
    ):
        st.info(
            f"تم تحديث سياق المساعد للبيانات الحالية: **{profile_ctx.get('name', 'Active scenario')}**."
            if IS_AR
            else f"Copilot context refreshed for **{profile_ctx.get('name', 'Active scenario')}** (previous scenario history cleared)."
        )

    b_raw_lvl = (baseline_assess.get("risk") or {}).get("level", "insufficient_evidence")
    b_lvl_str = b_raw_lvl.value if hasattr(b_raw_lvl, "value") else str(b_raw_lvl)
    e_dash_ctx = build_dashboard_context(
        workspace="Advanced Analytics",
        active_page=active_page,
        source_mode=source_mode,
        active_scenario=str(profile_ctx.get("name", "Active scenario")),
        salinity_level=b_lvl_str,
        salinity_label=tr(f"farmer.salinity_badge.{b_lvl_str}"),
        salinity_reading=result.get("salinity"),
        modeled_baseline_ece=(baseline_assess.get("risk") or {}).get("ece_projected_ds_m"),
    )

    st.markdown(f"**{tr('copilot.quick_heading')}**")
    q_cols = st.columns(2)
    quick_keys = ["q_demand", "q_salinity", "q_conservation", "q_science"]
    queued_question = None
    for idx, qk in enumerate(quick_keys):
        q_label = tr(f"copilot.{qk}")
        if q_cols[idx % 2].button(q_label, key=f"copilot_quick_{qk}", use_container_width=True):
            queued_question = q_label

    for msg in st.session_state["copilot_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("meta"):
                st.caption(msg["meta"])

    user_input = st.chat_input(tr("copilot.input_placeholder"), key="copilot_chat_input")
    active_question = queued_question or user_input

    if active_question:
        history_payload = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state["copilot_messages"][-8:]
        ]
        st.session_state["copilot_messages"].append({"role": "user", "content": active_question})
        with st.chat_message("user"):
            st.markdown(active_question)

        with st.chat_message("assistant"):
            try:
                cp_resp = api_post(
                    "/copilot/chat",
                    {
                        "question": active_question,
                        "lang": LANG,
                        "audience": "expert",
                        "analysis": payload,
                        "farm_profile": profile_ctx,
                        "weather_meta": weather_meta,
                        "dashboard_context": e_dash_ctx,
                        "history": history_payload,
                        "offline_only": offline_only,
                    },
                    timeout=30,
                )
                reply_text = cp_resp["reply"]
                st.markdown(reply_text)
                st.session_state["copilot_messages"].append(
                    {"role": "assistant", "content": reply_text}
                )
                st.session_state["copilot_last_diagnostics"] = {
                    "mode_used": cp_resp.get("mode_used"),
                    "provider": cp_resp.get("provider"),
                    "model": cp_resp.get("model"),
                    "audience": cp_resp.get("audience"),
                    "fallback_reason": cp_resp.get("fallback_reason"),
                    "guardrail_flags": cp_resp.get("guardrail_flags", []),
                    "recommendation_status": cp_resp.get("recommendation_status"),
                }
            except (requests.RequestException, ValueError) as exc:
                st.error(f"{tr('copilot.error_msg')} ({exc})")

    with st.expander(tr("copilot.context_expander"), expanded=False):
        st.json(
            {
                "last_copilot_diagnostics": st.session_state.get("copilot_last_diagnostics"),
                "farm_profile": profile_ctx,
                "weather_meta": weather_meta,
                "crop": result["crop"],
                "baseline_s0": baseline_assess,
                "recommendation_status": rec_status,
                "recommended_candidate_id": selected,
                "best_feasible_alternative": best_feasible,
            }
        )

st.divider()

# Lightweight Anonymous Usability Feedback (Desktop & Mobile, EN & AR)
with st.expander(tr("feedback.expander_title"), expanded=False):
    st.caption(tr("feedback.privacy_note"))
    ext_form_url = (meta_resp or {}).get("feedback_external_form_url") if backend_online else None
    if ext_form_url:
        st.link_button(tr("feedback.external_form_btn"), ext_form_url, use_container_width=True)

    with st.form("anonymous_feedback_form", clear_on_submit=False):
        fb_c1, fb_c2 = st.columns(2)
        fb_role = fb_c1.selectbox(
            tr("feedback.role_label"),
            ["grower", "agronomist", "student_reviewer", "other"],
            index=None,
            placeholder=tr("feedback.role_placeholder"),
            format_func=lambda k: tr(f"feedback.roles.{k}"),
            key="fb_role",
        )
        fb_device = fb_c2.selectbox(
            tr("feedback.device_label"),
            ["desktop", "mobile", "tablet"],
            index=None,
            placeholder=tr("feedback.device_placeholder"),
            format_func=lambda k: tr(f"feedback.devices.{k}"),
            key="fb_device",
        )
        fb_c3, fb_c4 = st.columns(2)
        with fb_c3:
            fb_ease = st.segmented_control(
                tr("feedback.ease_label"),
                options=[1, 2, 3, 4, 5],
                selection_mode="single",
                default=None,
                format_func=str,
                key="fb_ease",
            )
        with fb_c4:
            fb_clarity = st.segmented_control(
                tr("feedback.clarity_label"),
                options=[1, 2, 3, 4, 5],
                selection_mode="single",
                default=None,
                format_func=str,
                key="fb_clarity",
            )

        fb_tasks = st.selectbox(
            tr("feedback.tasks_label"),
            ["all", "most", "some", "exploring"],
            index=None,
            placeholder=tr("feedback.tasks_placeholder"),
            format_func=lambda k: tr(f"feedback.tasks.{k}"),
            key="fb_tasks",
        )
        fb_used_ai = st.radio(
            tr("feedback.assistant_used_label"),
            ["yes", "no"],
            index=None,
            horizontal=True,
            format_func=lambda k: tr("feedback.assistant_yes") if k == "yes" else tr("feedback.assistant_no"),
            key="fb_used_ai",
        )
        fb_ai_rating = st.segmented_control(
            tr("feedback.assistant_label"),
            options=[1, 2, 3, 4, 5],
            selection_mode="single",
            default=None,
            format_func=str,
            key="fb_ai_rating",
        )

        fb_useful = st.text_area(
            tr("feedback.useful_label"),
            placeholder=tr("feedback.useful_placeholder"),
            max_chars=1000,
            key="fb_useful",
        )
        fb_no_issues = st.checkbox(tr("feedback.no_issues_label"), value=False, key="fb_no_issues")
        fb_issues = st.text_area(
            tr("feedback.issues_label"),
            placeholder=tr("feedback.issues_placeholder"),
            max_chars=1000,
            key="fb_issues",
        )
        fb_suggestions = st.text_area(
            tr("feedback.suggestions_label"),
            placeholder=tr("feedback.suggestions_placeholder"),
            max_chars=1000,
            key="fb_suggestions",
        )
        fb_submit = st.form_submit_button(tr("feedback.submit_btn"), type="primary", use_container_width=True)

    if fb_submit:
        fb_payload, fb_missing = validate_feedback_submission(
            participant_role=fb_role,
            device_type=fb_device,
            ease_of_use=fb_ease,
            task_completion=fb_tasks,
            clarity_of_results=fb_clarity,
            assistant_used=fb_used_ai,
            assistant_quality=fb_ai_rating,
            what_was_useful=fb_useful,
            no_issues_encountered=fb_no_issues,
            encountered_issues=fb_issues,
            improvement_suggestions=fb_suggestions,
            workspace="Farm Dashboard" if ui_mode == "farmer" else "Advanced Analytics",
            lang=LANG,
        )
        if fb_missing:
            st.warning(tr("feedback.validation_missing"))
        elif not backend_online or fb_payload is None:
            st.error(tr("feedback.error_msg"))
        else:
            try:
                fb_resp = api_post("/feedback", fb_payload, timeout=12.0)
                if fb_resp.get("durable_external_stored"):
                    st.success(tr("feedback.success_durable"))
                else:
                    st.success(tr("feedback.success_local"))
                    if fb_resp.get("local_ephemeral_fallback"):
                        st.caption(tr("feedback.ephemeral_note"))
            except (requests.RequestException, ValueError) as exc:
                st.error(f"{tr('feedback.error_msg')} ({exc})")

    # Protected Team Export (Advanced Analytics only; requires OASISGUARD_FEEDBACK_ADMIN_TOKEN in cloud demo)
    if ui_mode == "expert" and backend_online:
        with st.expander(tr("feedback.team_export_title"), expanded=False):
            admin_tok = st.text_input(tr("feedback.admin_token_label"), type="password", key="fb_admin_token_in")
            if st.button(tr("feedback.load_summary_btn"), key="btn_load_fb_summary"):
                try:
                    hdrs = _session_headers()
                    if admin_tok.strip():
                        hdrs["X-OasisGuard-Admin-Token"] = admin_tok.strip()
                    summary_data = _client_get(API_SESSION, API_V1, "/feedback/summary", timeout=10.0, max_retries=1, headers=hdrs)
                    st.session_state["fb_team_summary"] = summary_data
                    csv_resp = API_SESSION.get(f"{API_V1}/feedback/export", params={"fmt": "csv"}, headers=hdrs, timeout=10.0)
                    csv_resp.raise_for_status()
                    md_resp = API_SESSION.get(f"{API_V1}/feedback/export", params={"fmt": "md"}, headers=hdrs, timeout=10.0)
                    md_resp.raise_for_status()
                    st.session_state["fb_team_csv"] = csv_resp.content
                    st.session_state["fb_team_md"] = md_resp.content
                except (requests.RequestException, ValueError) as exc:
                    st.error(f"Protected export unavailable ({exc})")
            if st.session_state.get("fb_team_summary") is not None:
                s_data = st.session_state["fb_team_summary"]
                st.metric("Total Real Submissions", s_data.get("total_responses", 0))
                st.json(s_data.get("averages", {}))
                ex1, ex2 = st.columns(2)
                if st.session_state.get("fb_team_csv"):
                    ex1.download_button(
                        tr("feedback.dl_csv"),
                        data=st.session_state["fb_team_csv"],
                        file_name="oasisguard_feedback_summary.csv",
                        mime="text/csv",
                        key="dl_fb_csv",
                        use_container_width=True,
                    )
                if st.session_state.get("fb_team_md"):
                    ex2.download_button(
                        tr("feedback.dl_md"),
                        data=st.session_state["fb_team_md"],
                        file_name="oasisguard_feedback_summary.md",
                        mime="text/markdown",
                        key="dl_fb_md",
                        use_container_width=True,
                    )

st.caption(tr("footer_text"))
