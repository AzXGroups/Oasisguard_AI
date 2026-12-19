"""Phase D: Historical Al Dhafra Weather Simulation & Multi-Policy Comparison Engine.

Compares three irrigation policies across identical verified historical Al Dhafra daily
weather records (Open-Meteo ERA5 / ERA5-Land reanalysis):
  1. Fixed Baseline (S0): constant daily irrigation volume.
  2. Crop-Only (S1): daily FAO-56 crop evapotranspiration demand with zero leaching (LF = 0).
  3. Uncertainty-Aware Robust Policy (Phase B): daily minimum-water fixed candidate
     meeting configurable Monte Carlo screening constraints under shared CRN samples.

Scientific safeguards:
- Daily steady-state FAO-29 ECe_ss estimates are NEVER interpreted as a validated dynamic
  or transient soil-salinity trajectory.
- Infeasible days (where no candidate satisfies constraints within LF <= 0.45) are reported
  transparently as `withheld_infeasible` (`daily_liters = None`) and are NEVER counted as
  0 L/day water savings.
- Weather reanalysis provenance, synthetic/measured farm parameters, and calculated modeled
  outcomes are strictly separated.
- Specialist-review gates and uncalibrated uncertainty disclosures are preserved throughout.
"""

from __future__ import annotations

import copy
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from ..agronomy.et0_fallback import hargreaves_et0
from ..agronomy.leaching import invert_steady_state_ece, leaching_requirement, steady_state_ece
from ..config import load_thresholds
from ..models import IrrigationMethod
from ..virtual_farm import compute_root_zone_layer_profile
from .uncertainty import (
    ASSUMED_PROBABILITY_DISCLAIMER,
    GUARDRAIL_PRESERVATION_NOTE,
    UncertaintyConfig,
    evaluate_historical_day_mc_fast,
)

DEFAULT_ARCHIVE_PATH = (
    Path(__file__).resolve().parents[3] / "data" / "historical" / "al_dhafra_liwa_2025.json"
)

STEADY_STATE_TRAJECTORY_DISCLAIMER = (
    "Daily modeled ECe_ss values are independent FAO-29 steady-state equilibrium screening estimates "
    "for each day's meteorological demand. They must NEVER be interpreted as a validated dynamic or "
    "transient root-zone soil-salinity trajectory (no soil salt storage, dispersion, or multi-day mass balance is simulated)."
)

DRAINAGE_AND_SALT_FATE_LIMITATION = (
    "Leaching volumes assume unobstructed subsurface drainage below the palm root zone. Site-specific "
    "drainage capacity, hardpan/waterlogging risk, perched water tables, and downstream environmental fate "
    "of leached saline drainage water are not modeled and require local hydrogeological and agronomic verification."
)

SEASON_ORDER = ("winter", "spring", "summer", "autumn")


def season_for_date(iso_date: str) -> str:
    """Assign meteorological season for Al Dhafra / UAE (Dec-Feb winter, Mar-May spring, Jun-Aug summer, Sep-Nov autumn)."""
    month = int(iso_date.split("-")[1])
    if month in (12, 1, 2):
        return "winter"
    if month in (3, 4, 5):
        return "spring"
    if month in (6, 7, 8):
        return "summer"
    return "autumn"


def compute_archive_days_sha256(days: List[Dict[str, Any]]) -> str:
    """Compute canonical SHA-256 checksum over historical daily weather records."""
    canonical = json.dumps(days, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_historical_weather_archive(path: Optional[Path] = None) -> Dict[str, Any]:
    """Load and validate a cached historical Al Dhafra weather archive from disk."""
    target = Path(path) if path is not None else DEFAULT_ARCHIVE_PATH
    if not target.exists():
        raise FileNotFoundError(f"Historical weather archive not found: {target}")
    raw = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not isinstance(raw.get("days"), list) or not raw["days"]:
        raise ValueError(f"Invalid historical weather archive structure: {target}")
    expected_hash = raw.get("days_sha256")
    if expected_hash:
        actual_hash = compute_archive_days_sha256(raw["days"])
        if actual_hash != expected_hash:
            raise ValueError(
                f"Historical weather archive checksum mismatch: expected {expected_hash}, got {actual_hash}"
            )
    return raw


@dataclass(frozen=True)
class HistoricalSimulationConfig:
    """Explicit farm and screening parameters for historical multi-policy simulation."""

    area_m2: float = 1000.0
    tree_count: int = 50
    kc: float = 0.9
    effective_rain_mm_per_day: float = 0.0
    efficiency_percent: float = 85.0
    baseline_daily_liters: float = 8000.0
    ecw_ds_m: float = 2.5
    irrigation_method: IrrigationMethod = IrrigationMethod.drip
    farm_parameters_origin: str = "synthetic_demonstration"
    drainage_evidence_confirmed: bool = False
    has_recent_lab_ece: bool = False
    mc_samples: int = 400
    seed: int = 42
    min_satisfaction_fraction: float = 0.85
    max_water_failure_fraction: float = 0.05
    ecw_rel_std: float = 0.15
    et0_rel_std: float = 0.12
    kc_half_width: float = 0.10
    eff_minus: float = 7.5
    eff_plus: float = 5.0
    include_daily_timeline: bool = True
    include_visual_farm_frames: bool = False
    include_transient_salt_balance: bool = False
    initial_root_zone_ece_ds_m: float = 2.0
    root_zone_water_capacity_mm: float = 180.0


TRANSIENT_PREVIEW_DISCLAIMER = (
    "Exploratory uncalibrated 4-layer (40-30-20-10) daily transient water- and salt-mass balance preview. "
    "Assumes well-mixed piston percolation above conceptual field capacity without hydrodynamic dispersion, "
    "preferential flow, precipitation/dissolution reactions, or perched water-table rise. "
    "field_calibrated = False; does NOT replace primary FAO-29 steady-state screening or specialist field review."
)


def simulate_transient_root_zone_salt_balance(
    *,
    daily_records: List[Dict[str, Any]],
    area_m2: float,
    efficiency_percent: float,
    ecw_ds_m: float,
    initial_ece_ds_m: float = 2.0,
    root_zone_water_capacity_mm: float = 180.0,
    ece_threshold_ds_m: float = 4.0,
) -> Dict[str, Any]:
    """
    Simulate daily transient salt-mass storage and leaching across 4 root-zone quarters
    (FAO-29 40-30-20-10 crop water uptake fractions) with exact salt-mass conservation.

    Each entry in `daily_records` expects:
      - date: ISO date string
      - gross_irrigation_l: applied daily irrigation volume (L/day)
      - net_crop_demand_l: daily crop water demand after effective rain (L/day)
    """
    if area_m2 <= 0 or not (0 < efficiency_percent <= 100) or root_zone_water_capacity_mm <= 0:
        raise ValueError("area_m2, efficiency_percent, and root_zone_water_capacity_mm must be positive.")
    if ecw_ds_m < 0 or initial_ece_ds_m < 0:
        raise ValueError("ecw_ds_m and initial_ece_ds_m must be non-negative.")

    uptake_fractions = (0.40, 0.30, 0.20, 0.10)
    eff_dec = efficiency_percent / 100.0
    layer_cap_l = (root_zone_water_capacity_mm / 4.0) * area_m2
    min_residual_l = 0.10 * layer_cap_l

    # FAO-29 / USDA HB-60 saturation-to-field-capacity pore-water relation: EC_sw = 2 * ECe
    init_pore_ec_ds_m = 2.0 * initial_ece_ds_m
    water_l = [layer_cap_l for _ in range(4)]
    salt_mass_ds_m_l = [layer_cap_l * init_pore_ec_ds_m for _ in range(4)]

    initial_total_salt = float(sum(salt_mass_ds_m_l))
    cumulative_salt_in = 0.0
    cumulative_salt_leached = 0.0
    cumulative_deep_drainage_l = 0.0
    exceedance_days = 0
    peak_weighted_ece = initial_ece_ds_m
    trajectory: List[Dict[str, Any]] = []

    for rec in daily_records:
        gross_l = max(0.0, float(rec.get("gross_irrigation_l") or 0.0))
        net_demand_l = max(0.0, float(rec.get("net_crop_demand_l") or 0.0))

        inflow_l = gross_l * eff_dec
        salt_in = inflow_l * ecw_ds_m
        cumulative_salt_in += salt_in

        perc_l = inflow_l
        perc_salt = salt_in
        for q, f_q in enumerate(uptake_fractions):
            avail_w = water_l[q] + perc_l
            req_uptake = f_q * net_demand_l
            actual_uptake = min(req_uptake, max(0.0, avail_w - min_residual_l))
            w_after_uptake = avail_w - actual_uptake
            s_mixed = salt_mass_ds_m_l[q] + perc_salt

            drain_q = max(0.0, w_after_uptake - layer_cap_l)
            new_w = w_after_uptake - drain_q
            salt_out_q = s_mixed * (drain_q / w_after_uptake) if (drain_q > 0.0 and w_after_uptake > 0.0) else 0.0
            new_s = s_mixed - salt_out_q

            water_l[q] = new_w
            salt_mass_ds_m_l[q] = new_s
            perc_l = drain_q
            perc_salt = salt_out_q

        cumulative_deep_drainage_l += perc_l
        cumulative_salt_leached += perc_salt

        # Equivalent saturated-paste ECe referenced to layer field-capacity water volume (ECe = 0.5 * EC_fc)
        layer_ece = [0.5 * (salt_mass_ds_m_l[q] / layer_cap_l) for q in range(4)]
        weighted_ece = sum(f_q * e_q for f_q, e_q in zip(uptake_fractions, layer_ece))
        mean_ece = sum(layer_ece) / 4.0
        if weighted_ece > peak_weighted_ece:
            peak_weighted_ece = weighted_ece
        if weighted_ece > ece_threshold_ds_m:
            exceedance_days += 1

        trajectory.append(
            {
                "date": rec.get("date"),
                "gross_irrigation_l": round(gross_l, 2),
                "deep_drainage_l": round(perc_l, 2),
                "salt_added_ds_m_l": round(salt_in, 4),
                "salt_leached_ds_m_l": round(perc_salt, 4),
                "uptake_weighted_ece_ds_m": round(weighted_ece, 3),
                "profile_mean_ece_ds_m": round(mean_ece, 3),
                "layer_ece_ds_m": [round(v, 3) for v in layer_ece],
            }
        )

    final_total_salt = float(sum(salt_mass_ds_m_l))
    mass_balance_error = abs((initial_total_salt + cumulative_salt_in - cumulative_salt_leached) - final_total_salt)
    final_layer_ece = [round(0.5 * (salt_mass_ds_m_l[q] / layer_cap_l), 3) for q in range(4)]
    final_weighted_ece = sum(f_q * (0.5 * (salt_mass_ds_m_l[q] / layer_cap_l)) for q, f_q in enumerate(uptake_fractions))

    return {
        "evaluated_days": len(daily_records),
        "initial_ece_ds_m": round(initial_ece_ds_m, 3),
        "final_uptake_weighted_ece_ds_m": round(final_weighted_ece, 3),
        "final_profile_mean_ece_ds_m": round(sum(final_layer_ece) / 4.0, 3),
        "peak_uptake_weighted_ece_ds_m": round(peak_weighted_ece, 3),
        "final_layer_ece_ds_m": final_layer_ece,
        "transient_ece_exceedance_days": exceedance_days,
        "initial_salt_mass_ds_m_l": round(initial_total_salt, 4),
        "cumulative_salt_added_ds_m_l": round(cumulative_salt_in, 4),
        "cumulative_salt_leached_ds_m_l": round(cumulative_salt_leached, 4),
        "final_salt_mass_ds_m_l": round(final_total_salt, 4),
        "net_salt_change_ds_m_l": round(final_total_salt - initial_total_salt, 4),
        "mass_balance_closure_error_ds_m_l": mass_balance_error,
        "cumulative_deep_drainage_m3": round(cumulative_deep_drainage_l / 1000.0, 3),
        "exploratory_uncalibrated_transient_preview": True,
        "field_calibrated": False,
        "replaces_primary_steady_state_advisory": False,
        "disclaimer": TRANSIENT_PREVIEW_DISCLAIMER,
        "daily_trajectory": trajectory,
    }


def _empty_season_bucket() -> Dict[str, Any]:
    return {
        "day_count": 0,
        "feasible_days": 0,
        "infeasible_days": 0,
        "volume_l": 0.0,
        "volume_with_baseline_fallback_l": 0.0,
        "water_demand_failure_days": 0,
        "salinity_exceedance_days": 0,
    }


def _finalize_seasonal(
    buckets: Dict[str, Dict[str, Any]],
    *,
    allow_null_on_infeasible: bool = False,
) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for s in SEASON_ORDER:
        b = buckets[s]
        dc = b["day_count"]
        fd = b["feasible_days"]
        inf_d = b["infeasible_days"]
        vol_l = None if (allow_null_on_infeasible and inf_d > 0) else round(b["volume_l"], 2)
        out[s] = {
            "day_count": dc,
            "feasible_days": fd,
            "infeasible_days": inf_d,
            "volume_l": vol_l,
            "volume_m3": round(vol_l / 1000.0, 3) if vol_l is not None else None,
            "feasible_days_modeled_volume_l": round(b["volume_l"], 2),
            "volume_with_baseline_fallback_l": round(b["volume_with_baseline_fallback_l"], 2),
            "mean_daily_liters": round(b["volume_l"] / fd, 1) if fd > 0 else None,
            "water_demand_failure_days": b["water_demand_failure_days"],
            "salinity_exceedance_days": b["salinity_exceedance_days"],
        }
    return out


def _validate_consecutive_full_year(
    evaluated_dates: List[str],
    missing_weather_days: int,
) -> tuple[bool, str]:
    """Validate complete-year coverage using actual consecutive calendar dates, not record count alone."""
    if missing_weather_days > 0:
        return False, "missing_weather_days"
    if len(evaluated_dates) < 365:
        return False, "insufficient_calendar_span"
    try:
        parsed = [date.fromisoformat(d) for d in evaluated_dates]
    except ValueError:
        return False, "invalid_iso_date"
    if len(set(parsed)) != len(parsed):
        return False, "duplicate_dates_detected"
    parsed.sort()
    for i in range(1, len(parsed)):
        if (parsed[i] - parsed[i - 1]) != timedelta(days=1):
            return False, "non_consecutive_date_gap"
    if len({d.month for d in parsed}) != 12:
        return False, "missing_calendar_months"
    # If Jan 1..Dec 31 of a leap year, require all 366 days; otherwise >= 365 consecutive days spanning 12 months
    first_d, last_d = parsed[0], parsed[-1]
    if first_d.month == 1 and first_d.day == 1 and last_d.month == 12 and last_d.day == 31 and first_d.year == last_d.year:
        expected_len = (date(first_d.year, 12, 31) - date(first_d.year, 1, 1)).days + 1
        if len(parsed) != expected_len:
            return False, "incomplete_leap_year"
    return True, "complete_consecutive_year"


def run_historical_simulation(
    *,
    config: Optional[HistoricalSimulationConfig] = None,
    archive_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Run reproducible multi-policy comparison over a cached verified Al Dhafra historical year."""
    cfg = config or HistoricalSimulationConfig()
    if cfg.area_m2 <= 0 or cfg.tree_count <= 0 or cfg.kc < 0 or not (0 < cfg.efficiency_percent <= 100):
        raise ValueError("Invalid farm area, tree count, Kc, or efficiency parameters.")
    if cfg.baseline_daily_liters < 0 or cfg.ecw_ds_m < 0:
        raise ValueError("Baseline irrigation volume and ECw must be non-negative.")

    target = Path(archive_path).resolve() if archive_path is not None else DEFAULT_ARCHIVE_PATH.resolve()
    if not target.exists():
        raise FileNotFoundError(f"Historical weather archive not found: {target}")
    stat = target.stat()
    cached = _run_historical_simulation_cached(cfg, str(target), stat.st_mtime_ns, stat.st_size)
    return copy.deepcopy(cached)


@lru_cache(maxsize=64)
def _run_historical_simulation_cached(
    cfg: HistoricalSimulationConfig,
    archive_path_str: str,
    _mtime_ns: int,
    _size_bytes: int,
) -> Dict[str, Any]:
    """Bounded deterministic cache for historical multi-policy simulation."""
    archive = load_historical_weather_archive(Path(archive_path_str))
    thresholds = load_thresholds()
    ece_t = float(thresholds["ece_t"].value)
    ece_max = float(thresholds["ece_max"].value)
    min_lf = float(thresholds["min_operational_lf"].value) if "min_operational_lf" in thresholds else 0.01
    max_lf = float(thresholds["max_operational_lf"].value) if "max_operational_lf" in thresholds else 0.45
    method = (
        cfg.irrigation_method
        if isinstance(cfg.irrigation_method, IrrigationMethod)
        else IrrigationMethod(cfg.irrigation_method)
    )
    lat_deg = float((archive.get("requested_coordinates") or {}).get("latitude", 23.1333))
    mc_cfg = UncertaintyConfig(
        n_samples=cfg.mc_samples,
        seed=cfg.seed,
        ecw_rel_std=cfg.ecw_rel_std,
        et0_rel_std=cfg.et0_rel_std,
        kc_half_width=cfg.kc_half_width,
        eff_minus=cfg.eff_minus,
        eff_plus=cfg.eff_plus,
        min_satisfaction_fraction=cfg.min_satisfaction_fraction,
        max_water_failure_fraction=cfg.max_water_failure_fraction,
    )

    # Precompute ECw-only constants ONCE across the year (exact match to build_candidates & evaluate_tradeoff_frontier)
    try:
        method_lr: Optional[float] = float(leaching_requirement(cfg.ecw_ds_m, method, thresholds))
    except ValueError:
        method_lr = None

    target_lf: Optional[float] = None
    if method_lr is not None:
        inv = invert_steady_state_ece(
            ecw=cfg.ecw_ds_m,
            target_ece=ece_t,
            min_lf=min_lf,
            max_lf=max_lf,
            min_required_lr=method_lr,
            strict_below=True,
        )
        if inv.get("feasible") and inv.get("lf_required") is not None:
            target_lf = float(inv["lf_required"])

    frontier_lfs = [float(x) for x in np.linspace(0.05, max_lf, 20)]
    frontier_specs = [(f"Frontier (LF={lf * 100:.0f}%)", 1.0 - lf) for lf in frontier_lfs]

    days = archive["days"]
    evaluated_days = 0
    evaluated_dates: List[str] = []
    hargreaves_fallback_days = 0
    missing_weather_days = 0

    weather_season_et0: Dict[str, List[float]] = {s: [] for s in SEASON_ORDER}
    weather_season_tmax: Dict[str, List[float]] = {s: [] for s in SEASON_ORDER}
    weather_season_precip: Dict[str, float] = {s: 0.0 for s in SEASON_ORDER}
    all_et0: List[float] = []

    s0_seasons = {s: _empty_season_bucket() for s in SEASON_ORDER}
    s1_seasons = {s: _empty_season_bucket() for s in SEASON_ORDER}
    rob_seasons = {s: _empty_season_bucket() for s in SEASON_ORDER}

    rob_feasible_baseline_sum = 0.0
    rob_feasible_modeled_sum = 0.0
    s0_mc_sat: List[float] = []
    s0_mc_wf: List[float] = []
    s0_mc_sal: List[float] = []
    s0_mc_target_days = 0
    s1_mc_sat: List[float] = []
    s1_mc_wf: List[float] = []
    s1_mc_sal: List[float] = []
    s1_mc_target_days = 0
    rob_sat_rates: List[float] = []
    rob_mc_wf: List[float] = []
    rob_mc_sal: List[float] = []
    rob_mc_target_days = 0

    daily_timeline: List[Dict[str, Any]] = []
    visual_farm_frames: List[Dict[str, Any]] = []
    transient_s0_days: List[Dict[str, Any]] = []
    transient_s1_days: List[Dict[str, Any]] = []
    transient_rob_days: List[Dict[str, Any]] = []

    for day in days:
        dt_str = str(day["date"])
        season = season_for_date(dt_str)
        raw_et0 = day.get("et0_fao_evapotranspiration_mm")
        tmax = day.get("temperature_2m_max_c")
        tmin = day.get("temperature_2m_min_c")
        precip = day.get("precipitation_sum_mm")

        if raw_et0 is not None:
            et0_mm = float(raw_et0)
            et0_origin = "weather_model_reanalysis"
        elif tmax is not None and tmin is not None:
            doy = date.fromisoformat(dt_str).timetuple().tm_yday
            et0_mm = float(hargreaves_et0(float(tmax), float(tmin), lat_deg, doy))
            et0_origin = "hargreaves_fallback"
            hargreaves_fallback_days += 1
        else:
            missing_weather_days += 1
            if cfg.include_daily_timeline:
                daily_timeline.append(
                    {
                        "date": dt_str,
                        "season": season,
                        "et0_mm_per_day": None,
                        "et0_origin": "missing_excluded",
                        "temperature_2m_max_c": tmax,
                        "temperature_2m_min_c": tmin,
                        "precipitation_sum_mm": precip,
                        "policies": {
                            "fixed_baseline": {"status": "missing_weather", "daily_liters": None},
                            "crop_only": {"status": "missing_weather", "daily_liters": None},
                            "uncertainty_aware": {
                                "status": "missing_weather",
                                "daily_liters": None,
                                "specialist_review_required": True,
                            },
                        },
                    }
                )
            continue

        evaluated_days += 1
        evaluated_dates.append(dt_str)
        all_et0.append(et0_mm)
        weather_season_et0[season].append(et0_mm)
        if tmax is not None:
            weather_season_tmax[season].append(float(tmax))
        if precip is not None:
            weather_season_precip[season] += float(precip)

        etc_mm = et0_mm * cfg.kc
        net_mm = max(0.0, etc_mm - cfg.effective_rain_mm_per_day)
        net_demand_l = net_mm * cfg.area_m2
        eff_frac = cfg.efficiency_percent / 100.0

        # --- Policy 1: Fixed Baseline (S0) ---
        s0_vol = float(cfg.baseline_daily_liters)
        s0_inf = s0_vol * eff_frac
        s0_wf = (net_demand_l > 0.0) and ((s0_inf + 1e-9) < net_demand_l)
        s0_lf = ((s0_inf - net_demand_l) / s0_inf) if (net_demand_l > 0.0 and s0_inf > net_demand_l + 1e-9) else 0.0
        s0_ece = steady_state_ece(cfg.ecw_ds_m, s0_lf) if s0_lf > 1e-9 else (0.0 if cfg.ecw_ds_m == 0 else None)
        s0_sal_fail = (net_demand_l > 0.0) and (s0_ece is None or s0_ece >= ece_t)

        b0 = s0_seasons[season]
        b0["day_count"] += 1
        b0["feasible_days"] += 1
        b0["volume_l"] += s0_vol
        b0["volume_with_baseline_fallback_l"] += s0_vol
        if s0_wf:
            b0["water_demand_failure_days"] += 1
        if s0_sal_fail:
            b0["salinity_exceedance_days"] += 1

        # --- Policy 2: Crop-Only (S1, LF = 0) ---
        s1_vol = (net_demand_l / eff_frac) if net_demand_l > 0.0 else 0.0
        s1_wf = False
        s1_lf = 0.0
        s1_ece = 0.0 if (cfg.ecw_ds_m == 0.0 or net_demand_l == 0.0) else None
        s1_sal_fail = (net_demand_l > 0.0) and (cfg.ecw_ds_m > 0.0)

        b1 = s1_seasons[season]
        b1["day_count"] += 1
        b1["feasible_days"] += 1
        b1["volume_l"] += s1_vol
        b1["volume_with_baseline_fallback_l"] += s1_vol
        if s1_sal_fail:
            b1["salinity_exceedance_days"] += 1

        # --- Policy 3: Uncertainty-Aware Robust Alternative (exact Phase B vectorized model) ---
        fixed_mc: List[Dict[str, Any]] = []
        if s0_vol > 0.0:
            fixed_mc.append({"option_id": "S0", "source": "candidate", "daily_liters": s0_vol})
        if s1_vol > 0.0:
            fixed_mc.append({"option_id": "S1", "source": "candidate", "daily_liters": s1_vol})
        if net_demand_l > 0.0:
            if method_lr is not None:
                vol_s2 = float((net_mm / (eff_frac * (1.0 - method_lr))) * cfg.area_m2)
                if vol_s2 > 0.0:
                    fixed_mc.append({"option_id": "S2", "source": "candidate", "daily_liters": vol_s2})
            if target_lf is not None:
                vol_target = float(net_demand_l / (eff_frac * (1.0 - target_lf)))
                if vol_target > 0.0:
                    fixed_mc.append({"option_id": "S2_target", "source": "candidate", "daily_liters": vol_target})
            for opt_id, one_minus_lf in frontier_specs:
                fixed_mc.append(
                    {
                        "option_id": opt_id,
                        "source": "frontier",
                        "daily_liters": float(net_demand_l / (eff_frac * one_minus_lf)),
                    }
                )

        mc_fast = evaluate_historical_day_mc_fast(
            ecw=cfg.ecw_ds_m,
            et0_mm=et0_mm,
            kc=cfg.kc,
            effective_rain_mm=cfg.effective_rain_mm_per_day,
            efficiency=cfg.efficiency_percent,
            area_m2=cfg.area_m2,
            method=method,
            ece_t=ece_t,
            ece_max=ece_max,
            fixed_candidates=fixed_mc,
            config=mc_cfg,
            need_rob_quantiles=cfg.include_daily_timeline,
        )
        rob = mc_fast["min_water_robust"]
        s0_mc = mc_fast["s0"]
        s1_mc = mc_fast["s1"]

        if s0_mc is not None:
            s0_mc_sat.append(float(s0_mc["constraint_satisfaction_fraction"]))
            s0_mc_wf.append(float(s0_mc["water_demand_failure_fraction"]))
            s0_mc_sal.append(float(s0_mc["salinity_exceedance_fraction"]))
            if s0_mc.get("meets_modeled_constraints"):
                s0_mc_target_days += 1
        if s1_mc is not None:
            s1_mc_sat.append(float(s1_mc["constraint_satisfaction_fraction"]))
            s1_mc_wf.append(float(s1_mc["water_demand_failure_fraction"]))
            s1_mc_sal.append(float(s1_mc["salinity_exceedance_fraction"]))
            if s1_mc.get("meets_modeled_constraints"):
                s1_mc_target_days += 1

        br = rob_seasons[season]
        br["day_count"] += 1

        if rob is not None:
            rob_vol = float(rob["daily_liters"])
            rob_inf = rob_vol * eff_frac
            rob_wf = (net_demand_l > 0.0) and ((rob_inf + 1e-9) < net_demand_l)
            rob_lf = ((rob_inf - net_demand_l) / rob_inf) if (net_demand_l > 0.0 and rob_inf > net_demand_l + 1e-9) else 0.0
            rob_ece = steady_state_ece(cfg.ecw_ds_m, rob_lf) if rob_lf > 1e-9 else (0.0 if cfg.ecw_ds_m == 0 else None)
            rob_sal_fail = (net_demand_l > 0.0) and (rob_ece is None or rob_ece >= ece_t)

            br["feasible_days"] += 1
            br["volume_l"] += rob_vol
            br["volume_with_baseline_fallback_l"] += rob_vol
            if rob_wf:
                br["water_demand_failure_days"] += 1
            if rob_sal_fail:
                br["salinity_exceedance_days"] += 1

            rob_feasible_baseline_sum += s0_vol
            rob_feasible_modeled_sum += rob_vol
            rob_sat_rates.append(float(rob["constraint_satisfaction_fraction"]))
            rob_mc_wf.append(float(rob["water_demand_failure_fraction"]))
            rob_mc_sal.append(float(rob["salinity_exceedance_fraction"]))
            rob_mc_target_days += 1

            # P0 #3: Enforce advisory-only historical screening consistently on EVERY daily record
            rob_day_obj = {
                "status": "modeled_robust_feasible",
                "option_id": rob["option_id"],
                "daily_liters": round(rob_vol, 2),
                "lf": round(rob_lf, 4),
                "modeled_ece_ss_ds_m": round(rob_ece, 3) if rob_ece is not None else None,
                "ece_ss_p50_ds_m": rob.get("ece_ss_p50_ds_m"),
                "ece_ss_p95_ds_m": rob.get("ece_ss_p95_ds_m"),
                "constraint_satisfaction_fraction": rob["constraint_satisfaction_fraction"],
                "mc_assumed_water_failure_fraction": rob["water_demand_failure_fraction"],
                "mc_assumed_salinity_exceedance_fraction": rob["salinity_exceedance_fraction"],
                "water_demand_failure": rob_wf,
                "salinity_exceedance": rob_sal_fail,
                "day_deterministic_feasible": True,
                "advisory_only": True,
                "specialist_review_required": True,
                "actionable": False,
            }
        else:
            # CRITICAL GUARDRAIL: Infeasible days are NEVER treated as 0 L/day savings!
            rob_lf = None
            br["infeasible_days"] += 1
            br["volume_with_baseline_fallback_l"] += s0_vol
            br["salinity_exceedance_days"] += 1
            rob_day_obj = {
                "status": "withheld_infeasible",
                "option_id": None,
                "daily_liters": None,
                "lf": None,
                "modeled_ece_ss_ds_m": None,
                "ece_ss_p50_ds_m": None,
                "ece_ss_p95_ds_m": None,
                "constraint_satisfaction_fraction": None,
                "mc_assumed_water_failure_fraction": None,
                "mc_assumed_salinity_exceedance_fraction": None,
                "water_demand_failure": False,
                "salinity_exceedance": True,
                "day_deterministic_feasible": False,
                "advisory_only": True,
                "specialist_review_required": True,
                "actionable": False,
            }

        if cfg.include_transient_salt_balance:
            rob_daily_val = rob_day_obj.get("daily_liters")
            transient_s0_days.append({"date": dt_str, "gross_irrigation_l": s0_vol, "net_crop_demand_l": net_demand_l})
            transient_s1_days.append({"date": dt_str, "gross_irrigation_l": s1_vol, "net_crop_demand_l": net_demand_l})
            transient_rob_days.append(
                {
                    "date": dt_str,
                    "gross_irrigation_l": float(rob_daily_val) if rob_daily_val is not None else s0_vol,
                    "net_crop_demand_l": net_demand_l,
                }
            )

        if cfg.include_daily_timeline:
            daily_timeline.append(
                {
                    "date": dt_str,
                    "season": season,
                    "et0_mm_per_day": round(et0_mm, 3),
                    "et0_origin": et0_origin,
                    "temperature_2m_max_c": tmax,
                    "temperature_2m_min_c": tmin,
                    "precipitation_sum_mm": precip,
                    "net_crop_demand_l": round(net_demand_l, 2),
                    "policies": {
                        "fixed_baseline": {
                            "status": "evaluated",
                            "daily_liters": round(s0_vol, 2),
                            "lf": round(s0_lf, 4),
                            "modeled_ece_ss_ds_m": round(s0_ece, 3) if s0_ece is not None else None,
                            "water_demand_failure": s0_wf,
                            "salinity_exceedance": s0_sal_fail,
                            "constraint_satisfaction_fraction": s0_mc["constraint_satisfaction_fraction"] if s0_mc else None,
                            "mc_assumed_water_failure_fraction": s0_mc["water_demand_failure_fraction"] if s0_mc else None,
                            "mc_assumed_salinity_exceedance_fraction": s0_mc["salinity_exceedance_fraction"] if s0_mc else None,
                            "advisory_only": True,
                            "specialist_review_required": True,
                            "actionable": False,
                        },
                        "crop_only": {
                            "status": "evaluated",
                            "daily_liters": round(s1_vol, 2),
                            "lf": 0.0,
                            "modeled_ece_ss_ds_m": round(s1_ece, 3) if s1_ece is not None else None,
                            "water_demand_failure": s1_wf,
                            "salinity_exceedance": s1_sal_fail,
                            "constraint_satisfaction_fraction": s1_mc["constraint_satisfaction_fraction"] if s1_mc else None,
                            "mc_assumed_water_failure_fraction": s1_mc["water_demand_failure_fraction"] if s1_mc else None,
                            "mc_assumed_salinity_exceedance_fraction": s1_mc["salinity_exceedance_fraction"] if s1_mc else None,
                            "advisory_only": True,
                            "specialist_review_required": True,
                            "actionable": False,
                        },
                        "uncertainty_aware": rob_day_obj,
                    },
                }
            )

        if cfg.include_visual_farm_frames:
            visual_farm_frames.append(
                {
                    "date": dt_str,
                    "season": season,
                    "et0_mm_per_day": round(et0_mm, 3),
                    "temperature_2m_max_c": tmax,
                    "temperature_2m_min_c": tmin,
                    "conceptual_illustration": True,
                    "dynamic_soil_simulation": False,
                    "steady_state_not_transient_trajectory": True,
                    "advisory_only": True,
                    "specialist_review_required": True,
                    "actionable": False,
                    "baseline_daily_liters": round(s0_vol, 2),
                    "crop_only_daily_liters": round(s1_vol, 2),
                    "uncertainty_aware_status": rob_day_obj["status"],
                    "uncertainty_aware_daily_liters": rob_day_obj["daily_liters"],
                    "baseline_root_zone_layers": compute_root_zone_layer_profile(cfg.ecw_ds_m, s0_lf),
                    "uncertainty_aware_root_zone_layers": compute_root_zone_layer_profile(cfg.ecw_ds_m, rob_lf),
                }
            )

    # P1 #6 + Phase 7: Strictly validate complete-year coverage using actual consecutive calendar dates
    is_complete_year, date_coverage_reason = _validate_consecutive_full_year(
        evaluated_dates, missing_weather_days
    )
    period_completeness = "complete_annual" if is_complete_year else "incomplete_period"

    def _mean_or_none(vals: List[float]) -> Optional[float]:
        return round(sum(vals) / len(vals), 4) if vals else None

    s0_period_l = round(sum(b["volume_l"] for b in s0_seasons.values()), 2)
    s1_period_l = round(sum(b["volume_l"] for b in s1_seasons.values()), 2)
    rob_feasible_days = sum(b["feasible_days"] for b in rob_seasons.values())
    rob_infeasible_days = sum(b["infeasible_days"] for b in rob_seasons.values())
    rob_fallback_period_l = round(sum(b["volume_with_baseline_fallback_l"] for b in rob_seasons.values()), 2)

    s0_annual_l = s0_period_l if is_complete_year else None
    s1_annual_l = s1_period_l if is_complete_year else None
    rob_period_l = round(rob_feasible_modeled_sum, 2) if (rob_infeasible_days == 0 and evaluated_days > 0) else None
    rob_annual_l = rob_period_l if is_complete_year else None

    rob_period_diff_l = round(rob_period_l - s0_period_l, 2) if rob_period_l is not None else None
    rob_period_diff_pct = (
        round(((s0_period_l - rob_period_l) / s0_period_l) * 100.0, 2)
        if (rob_period_l is not None and s0_period_l > 0)
        else None
    )
    rob_diff_vs_base_l = rob_period_diff_l if is_complete_year else None
    rob_diff_vs_base_pct = rob_period_diff_pct if is_complete_year else None
    rob_feasible_diff_l = (
        round(rob_feasible_modeled_sum - rob_feasible_baseline_sum, 2) if rob_feasible_days > 0 else None
    )

    s1_period_diff_l = round(s1_period_l - s0_period_l, 2)
    s1_period_diff_pct = round(((s0_period_l - s1_period_l) / s0_period_l) * 100.0, 2) if s0_period_l > 0 else None
    s1_diff_vs_base_l = s1_period_diff_l if is_complete_year else None
    s1_diff_vs_base_pct = s1_period_diff_pct if is_complete_year else None

    s0_wf_days = sum(b["water_demand_failure_days"] for b in s0_seasons.values())
    s0_sal_days = sum(b["salinity_exceedance_days"] for b in s0_seasons.values())
    s1_wf_days = sum(b["water_demand_failure_days"] for b in s1_seasons.values())
    s1_sal_days = sum(b["salinity_exceedance_days"] for b in s1_seasons.values())
    rob_wf_days = sum(b["water_demand_failure_days"] for b in rob_seasons.values())
    rob_sal_days = sum(b["salinity_exceedance_days"] for b in rob_seasons.values())

    # Governance & Specialist Review Preservation
    blocking_reasons: List[str] = []
    if cfg.farm_parameters_origin != "synthetic_demonstration":
        if not cfg.has_recent_lab_ece:
            blocking_reasons.append("missing_recent_soil_ece")
        if not cfg.drainage_evidence_confirmed:
            blocking_reasons.append("missing_drainage_evidence")
    if rob_infeasible_days > 0:
        blocking_reasons.append(f"infeasible_days_present:{rob_infeasible_days}")
    if not is_complete_year:
        blocking_reasons.append("incomplete_annual_weather_coverage")
    blocking_reasons.append("steady_state_historical_screening_only")
    specialist_review_required = True
    actionable = False

    weather_seasonal_summary = {}
    for s in SEASON_ORDER:
        et0_list = weather_season_et0[s]
        tmax_list = weather_season_tmax[s]
        weather_seasonal_summary[s] = {
            "day_count": len(et0_list),
            "mean_et0_mm": round(sum(et0_list) / len(et0_list), 2) if et0_list else None,
            "max_et0_mm": round(max(et0_list), 2) if et0_list else None,
            "min_et0_mm": round(min(et0_list), 2) if et0_list else None,
            "mean_tmax_c": round(sum(tmax_list) / len(tmax_list), 2) if tmax_list else None,
            "precipitation_sum_mm": round(weather_season_precip[s], 2),
        }

    return {
        "archive_id": archive.get("archive_id"),
        "location_name": archive.get("location_name"),
        "date_start": archive.get("date_start"),
        "date_end": archive.get("date_end"),
        "config": {
            **asdict(cfg),
            "irrigation_method": method.value,
        },
        "provenance": {
            "weather_data": {
                "origin": archive.get("data_origin", "weather_model_reanalysis"),
                "source": archive.get("source"),
                "attribution": archive.get("attribution"),
                "retrieved_at_utc": archive.get("retrieved_at_utc"),
                "requested_coordinates": archive.get("requested_coordinates"),
                "resolved_grid_coordinates": archive.get("resolved_grid_coordinates"),
                "units": archive.get("units"),
                "missing_data_policy": archive.get("missing_data_policy"),
                "days_sha256": archive.get("days_sha256"),
            },
            "farm_parameters": {
                "origin": cfg.farm_parameters_origin,
                "note": (
                    "Synthetic demonstration farm configuration — not measured field telemetry."
                    if cfg.farm_parameters_origin == "synthetic_demonstration"
                    else "User-entered farm parameters; requires dated lab ECe and field drainage confirmation."
                ),
            },
            "modeled_outcomes": {
                "origin": "calculated_modeled_screening",
                "note": "All irrigation volumes, water differences, and exceedance counts are deterministic/Monte Carlo modeled screening outcomes — never verified field water savings.",
            },
        },
        "weather_summary": {
            "total_archive_days": len(days),
            "evaluated_days": evaluated_days,
            "hargreaves_fallback_days": hargreaves_fallback_days,
            "missing_weather_days": missing_weather_days,
            "is_complete_year": is_complete_year,
            "date_coverage_reason": date_coverage_reason,
            "period_completeness": period_completeness,
            "period_et0_mm": round(sum(all_et0), 1),
            "annual_et0_mm": round(sum(all_et0), 1) if is_complete_year else None,
            "mean_et0_mm": round(sum(all_et0) / len(all_et0), 2) if all_et0 else None,
            "min_et0_mm": round(min(all_et0), 2) if all_et0 else None,
            "max_et0_mm": round(max(all_et0), 2) if all_et0 else None,
            "seasonal": weather_seasonal_summary,
        },
        "policies": {
            "fixed_baseline": {
                "policy_id": "S0",
                "label": "Fixed Baseline Irrigation (S0)",
                "evaluated_days": evaluated_days,
                "evaluated_on_identical_mc_samples": True,
                "period_volume_l": s0_period_l,
                "period_volume_m3": round(s0_period_l / 1000.0, 3),
                "annual_volume_l": s0_annual_l,
                "annual_volume_m3": round(s0_annual_l / 1000.0, 3) if s0_annual_l is not None else None,
                "per_palm_annual_m3": round((s0_annual_l / 1000.0) / cfg.tree_count, 3) if s0_annual_l is not None else None,
                "mean_daily_liters": round(s0_period_l / evaluated_days, 1) if evaluated_days else None,
                "nominal_water_demand_failure_days": s0_wf_days,
                "nominal_salinity_exceedance_days": s0_sal_days,
                "water_demand_failure_days": s0_wf_days,
                "salinity_exceedance_days": s0_sal_days,
                "mean_assumed_satisfaction_fraction": _mean_or_none(s0_mc_sat),
                "mean_assumed_water_failure_fraction": _mean_or_none(s0_mc_wf),
                "mean_assumed_salinity_exceedance_fraction": _mean_or_none(s0_mc_sal),
                "days_meeting_assumed_mc_target": s0_mc_target_days,
                "seasonal": _finalize_seasonal(s0_seasons),
            },
            "crop_only": {
                "policy_id": "S1",
                "label": "Crop-Only Irrigation (S1, Zero Leaching)",
                "evaluated_days": evaluated_days,
                "evaluated_on_identical_mc_samples": True,
                "period_volume_l": s1_period_l,
                "period_volume_m3": round(s1_period_l / 1000.0, 3),
                "period_water_difference_vs_baseline_l": s1_period_diff_l,
                "period_water_difference_vs_baseline_pct": s1_period_diff_pct,
                "annual_volume_l": s1_annual_l,
                "annual_volume_m3": round(s1_annual_l / 1000.0, 3) if s1_annual_l is not None else None,
                "per_palm_annual_m3": round((s1_annual_l / 1000.0) / cfg.tree_count, 3) if s1_annual_l is not None else None,
                "mean_daily_liters": round(s1_period_l / evaluated_days, 1) if evaluated_days else None,
                "water_difference_vs_baseline_l": s1_diff_vs_base_l,
                "water_difference_vs_baseline_pct": s1_diff_vs_base_pct,
                "nominal_water_demand_failure_days": s1_wf_days,
                "nominal_salinity_exceedance_days": s1_sal_days,
                "water_demand_failure_days": s1_wf_days,
                "salinity_exceedance_days": s1_sal_days,
                "mean_assumed_satisfaction_fraction": _mean_or_none(s1_mc_sat),
                "mean_assumed_water_failure_fraction": _mean_or_none(s1_mc_wf),
                "mean_assumed_salinity_exceedance_fraction": _mean_or_none(s1_mc_sal),
                "days_meeting_assumed_mc_target": s1_mc_target_days,
                "seasonal": _finalize_seasonal(s1_seasons),
            },
            "uncertainty_aware": {
                "policy_id": "robust_mc",
                "label": f"Uncertainty-Aware Robust Screening (Phase B, >= {cfg.min_satisfaction_fraction * 100:.0f}% assumed satisfaction)",
                "evaluated_days": evaluated_days,
                "evaluated_on_identical_mc_samples": True,
                "feasible_days": rob_feasible_days,
                "infeasible_days": rob_infeasible_days,
                "infeasible_days_never_counted_as_zero_savings": True,
                "period_volume_l": rob_period_l,
                "period_volume_m3": round(rob_period_l / 1000.0, 3) if rob_period_l is not None else None,
                "period_water_difference_vs_baseline_l": rob_period_diff_l,
                "period_water_difference_vs_baseline_pct": rob_period_diff_pct,
                "annual_volume_l": rob_annual_l,
                "annual_volume_m3": round(rob_annual_l / 1000.0, 3) if rob_annual_l is not None else None,
                "per_palm_annual_m3": round((rob_annual_l / 1000.0) / cfg.tree_count, 3) if rob_annual_l is not None else None,
                "feasible_days_modeled_volume_l": round(rob_feasible_modeled_sum, 2),
                "period_volume_with_baseline_fallback_l": rob_fallback_period_l,
                "annual_volume_with_baseline_fallback_l": rob_fallback_period_l if is_complete_year else None,
                "annual_volume_with_baseline_fallback_m3": round(rob_fallback_period_l / 1000.0, 3) if is_complete_year else None,
                "mean_daily_liters_on_feasible_days": round(rob_feasible_modeled_sum / rob_feasible_days, 1) if rob_feasible_days else None,
                "mean_assumed_satisfaction_fraction": _mean_or_none(rob_sat_rates),
                "mean_assumed_water_failure_fraction": _mean_or_none(rob_mc_wf),
                "mean_assumed_salinity_exceedance_fraction": _mean_or_none(rob_mc_sal),
                "days_meeting_assumed_mc_target": rob_mc_target_days,
                "water_difference_vs_baseline_l": rob_diff_vs_base_l,
                "water_difference_vs_baseline_pct": rob_diff_vs_base_pct,
                "feasible_days_difference_vs_baseline_l": rob_feasible_diff_l,
                "nominal_water_demand_failure_days": rob_wf_days,
                "nominal_salinity_exceedance_days": rob_sal_days,
                "water_demand_failure_days": rob_wf_days,
                "salinity_exceedance_days": rob_sal_days,
                "seasonal": _finalize_seasonal(rob_seasons, allow_null_on_infeasible=True),
            },
        },
        "governance": {
            "advisory_only": True,
            "specialist_review_required": specialist_review_required,
            "actionable": actionable,
            "blocking_reasons": blocking_reasons,
            "guardrail_note": GUARDRAIL_PRESERVATION_NOTE,
        },
        "disclosures": {
            "steady_state_not_transient_trajectory": True,
            "steady_state_disclaimer": STEADY_STATE_TRAJECTORY_DISCLAIMER,
            "drainage_and_salt_fate_limitation": DRAINAGE_AND_SALT_FATE_LIMITATION,
            "uncertainty_disclaimer": ASSUMED_PROBABILITY_DISCLAIMER,
            "field_calibrated": False,
        },
        "transient_salt_balance": (
            {
                "exploratory_uncalibrated_transient_preview": True,
                "field_calibrated": False,
                "replaces_primary_steady_state_advisory": False,
                "disclaimer": TRANSIENT_PREVIEW_DISCLAIMER,
                "initial_root_zone_ece_ds_m": cfg.initial_root_zone_ece_ds_m,
                "root_zone_water_capacity_mm": cfg.root_zone_water_capacity_mm,
                "policies": {
                    "fixed_baseline": simulate_transient_root_zone_salt_balance(
                        daily_records=transient_s0_days,
                        area_m2=cfg.area_m2,
                        efficiency_percent=cfg.efficiency_percent,
                        ecw_ds_m=cfg.ecw_ds_m,
                        initial_ece_ds_m=cfg.initial_root_zone_ece_ds_m,
                        root_zone_water_capacity_mm=cfg.root_zone_water_capacity_mm,
                        ece_threshold_ds_m=ece_t,
                    ),
                    "crop_only": simulate_transient_root_zone_salt_balance(
                        daily_records=transient_s1_days,
                        area_m2=cfg.area_m2,
                        efficiency_percent=cfg.efficiency_percent,
                        ecw_ds_m=cfg.ecw_ds_m,
                        initial_ece_ds_m=cfg.initial_root_zone_ece_ds_m,
                        root_zone_water_capacity_mm=cfg.root_zone_water_capacity_mm,
                        ece_threshold_ds_m=ece_t,
                    ),
                    "uncertainty_aware": simulate_transient_root_zone_salt_balance(
                        daily_records=transient_rob_days,
                        area_m2=cfg.area_m2,
                        efficiency_percent=cfg.efficiency_percent,
                        ecw_ds_m=cfg.ecw_ds_m,
                        initial_ece_ds_m=cfg.initial_root_zone_ece_ds_m,
                        root_zone_water_capacity_mm=cfg.root_zone_water_capacity_mm,
                        ece_threshold_ds_m=ece_t,
                    ),
                },
            }
            if cfg.include_transient_salt_balance
            else None
        ),
        "daily_timeline": daily_timeline if cfg.include_daily_timeline else [],
        "visual_farm_frames": visual_farm_frames if cfg.include_visual_farm_frames else [],
    }
