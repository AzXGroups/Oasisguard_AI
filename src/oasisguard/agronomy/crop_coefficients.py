"""Date palm crop-coefficient (Kc) helpers grounded in FAO-56 and UAE empirical literature.

References:
1. Allen et al. (1998), FAO Irrigation and Drainage Paper No. 56:
   - Table 12 (date palm sub-humid reference: Kc_ini=0.90, Kc_mid=0.95, Kc_end=0.95 at RHmin=45%, u2=2 m/s, h=8 m).
   - Equation 62 (climatic adjustment for non-standard RHmin and wind speed u2).
2. Al-Muaini et al. (2019b), Agricultural Water Management, 223, 105702
   (DOI: 10.1016/j.agwat.2019.105702):
   - Canopy light-interception relation on commercial UAE date palm farms: ETc = 0.95 * LI * ET0.

Honesty boundary:
- All outputs are uncalibrated screening helpers (`field_calibrated = False`) requiring local
  orchard canopy / lysimeter verification before operational prescription.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Literal

DatePalmStage = Literal["initial", "mid", "end", "late"]

FAO56_TABLE12_DATE_PALM_KC: Dict[str, float] = {
    "initial": 0.90,
    "mid": 0.95,
    "end": 0.95,
    "late": 0.95,
}


def fao56_date_palm_stage_kc(stage: DatePalmStage = "mid") -> float:
    """Return sub-humid reference FAO-56 Table 12 Kc for date palm."""
    if stage not in FAO56_TABLE12_DATE_PALM_KC:
        raise ValueError(f"Unsupported date palm growth stage: {stage!r}")
    return FAO56_TABLE12_DATE_PALM_KC[stage]


def adjust_kc_arid_climate(
    kc_table: float,
    *,
    u2_m_s: float,
    rh_min_pct: float,
    crop_height_m: float = 8.0,
) -> Dict[str, Any]:
    """Apply FAO-56 Equation 62 hyper-arid wind & minimum-humidity adjustment to Kc_mid / Kc_end.

    FAO-56 Eq. 62 (applicable when kc_table >= 0.45 or non-standard arid conditions):
      Kc_adj = Kc_tab + [0.04 * (u2 - 2) - 0.004 * (RHmin - 45)] * (h / 3) ** 0.3
    FAO-56 bounds: 1 <= u2 <= 6 m/s, 20 <= RHmin <= 80%, 0.1 <= h <= 10 m (clamped transparently).
    """
    if not math.isfinite(kc_table) or kc_table <= 0:
        raise ValueError("kc_table must be finite and positive.")
    if not math.isfinite(u2_m_s) or u2_m_s < 0:
        raise ValueError("u2_m_s must be finite and non-negative.")
    if not math.isfinite(rh_min_pct) or not (0.0 < rh_min_pct <= 100.0):
        raise ValueError("rh_min_pct must lie in (0, 100].")
    if not math.isfinite(crop_height_m) or crop_height_m <= 0:
        raise ValueError("crop_height_m must be finite and positive.")

    u2_clamped = min(6.0, max(1.0, float(u2_m_s)))
    rh_clamped = min(80.0, max(20.0, float(rh_min_pct)))
    h_clamped = min(10.0, max(0.1, float(crop_height_m)))

    delta_kc = (0.04 * (u2_clamped - 2.0) - 0.004 * (rh_clamped - 45.0)) * ((h_clamped / 3.0) ** 0.3)
    kc_adjusted = max(0.10, min(1.50, float(kc_table) + delta_kc))

    return {
        "kc_table": round(float(kc_table), 4),
        "kc_adjusted": round(kc_adjusted, 4),
        "delta_kc": round(delta_kc, 4),
        "u2_m_s_used": round(u2_clamped, 2),
        "rh_min_pct_used": round(rh_clamped, 2),
        "crop_height_m_used": round(h_clamped, 2),
        "formula": "Kc_tab + [0.04*(u2 - 2) - 0.004*(RHmin - 45)] * (h/3)^0.3",
        "source_ref": "Allen et al. (1998), FAO-56 Table 12 & Eq. 62",
        "field_calibrated": False,
    }


def estimate_etc_canopy_light_interception(
    et0_mm_per_day: float,
    light_interception_fraction: float,
) -> Dict[str, Any]:
    """Estimate daily date palm ETc from fractional canopy light interception (Al-Muaini et al., 2019b).

    Formula: ETc = 0.95 * LI * ET0, implying effective canopy Kc_eff = 0.95 * LI.
    """
    if not math.isfinite(et0_mm_per_day) or et0_mm_per_day < 0:
        raise ValueError("et0_mm_per_day must be finite and non-negative.")
    if not math.isfinite(light_interception_fraction) or not (0.0 < light_interception_fraction <= 1.0):
        raise ValueError("light_interception_fraction must lie in (0.0, 1.0].")

    kc_eff = 0.95 * float(light_interception_fraction)
    etc_mm = kc_eff * float(et0_mm_per_day)
    return {
        "et0_mm_per_day": round(float(et0_mm_per_day), 4),
        "light_interception_fraction": round(float(light_interception_fraction), 4),
        "effective_kc": round(kc_eff, 4),
        "etc_mm_per_day": round(etc_mm, 4),
        "formula": "ETc = 0.95 * LI * ET0",
        "source_ref": "Al-Muaini et al. (2019b), Agric. Water Manage. 223:105702",
        "field_calibrated": False,
    }
