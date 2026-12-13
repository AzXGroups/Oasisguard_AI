"""FAO-56 crop water demand and an optional Ayers & Westcot leaching allowance.

Depths are millimetres for the same period. This service treats inputs as daily
depths and returns a daily volume. One millimetre over one square metre is one litre.

The single crop coefficient equation is used:

    ETc = Kc × ET0

The dual coefficient form (Kcb + Ke) is not calculated. Effective rainfall is an
input; this module does not convert precipitation into effective rainfall.
Root-zone storage change is not estimated.

Leaching fractions, when requested, follow Ayers and Westcot as published in
FAO Irrigation and Drainage Paper 29:

    conventional 40-30-20-10 uptake: LR = ECw / (5 × ECe − ECw)
    high-frequency irrigation:       LR = ECw / (2 × ECe)

ECe in those equations is the root-zone salinity the user is managing toward.
It is not a universal date-palm tolerance, and it is not a bulk sensor reading.
"""

from enum import Enum
import math

import numpy as np
import pandas as pd

LIMITATIONS: tuple[str, ...] = (
    "Uses the FAO-56 single crop coefficient equation ETc = Kc × ET0. The dual crop coefficient (Kcb + Ke) is not calculated.",
    "Effective rainfall is an input. Weather-model precipitation is not converted into effective rainfall.",
    "Root-zone soil-water storage change is not estimated.",
    "Application efficiency is supplied by the user. This service does not measure distribution uniformity.",
    "Salt leaching is excluded unless a leaching method, irrigation-water ECw, and target root-zone ECe are supplied.",
    "The leaching fraction follows Ayers and Westcot (FAO Irrigation and Drainage Paper 29) for the selected method. It is not a date-palm-specific threshold.",
    "A difference between reported irrigation and modeled demand is a scenario comparison, not verified water savings.",
    "No prediction-accuracy or yield figure is produced. No model has been trained or validated on labeled farm data.",
)


class LeachingMethod(str, Enum):
    conventional_40_30_20_10 = "conventional_40_30_20_10"
    high_frequency = "high_frequency"


class IrrigationError(ValueError):
    """The inputs cannot support the requested water calculation."""


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or isinstance(value, np.bool_):
        raise IrrigationError(f"{name} must be a finite number.")
    number = float(value)
    if not math.isfinite(number):
        raise IrrigationError(f"{name} must be a finite number.")
    return number


def crop_evapotranspiration_mm(et0_mm: float, kc: float) -> float:
    """FAO-56 single crop coefficient: ETc = Kc × ET0, in millimetres."""
    et0 = _finite("et0_mm", et0_mm)
    coefficient = _finite("kc", kc)
    if et0 < 0 or coefficient < 0:
        raise IrrigationError("ET0 and Kc must be nonnegative.")
    return float(np.multiply(et0, coefficient))


def net_irrigation_depth_mm(etc_mm: float, effective_rain_mm: float) -> float:
    """Net depth after subtracting user-supplied effective rainfall. Storage is ignored."""
    etc = _finite("etc_mm", etc_mm)
    rain = _finite("effective_rain_mm", effective_rain_mm)
    if etc < 0 or rain < 0:
        raise IrrigationError("Crop ET and effective rainfall must be nonnegative.")
    return float(np.maximum(0.0, np.subtract(etc, rain)))


def application_efficiency_fraction(efficiency_percent: float) -> float:
    percent = _finite("efficiency_percent", efficiency_percent)
    if not 0 < percent <= 100:
        raise IrrigationError("Irrigation efficiency must be greater than 0 and at most 100 percent.")
    return percent / 100.0


def gross_depth_mm(net_mm: float, efficiency_percent: float) -> float:
    """Gross applied depth so that net depth remains after application losses."""
    net = _finite("net_mm", net_mm)
    if net < 0:
        raise IrrigationError("Net irrigation depth must be nonnegative.")
    efficiency = application_efficiency_fraction(efficiency_percent)
    return float(np.divide(net, efficiency))


def volume_litres(depth_mm: float, area_m2: float) -> float:
    """Convert a millimetre depth over a square-metre area to litres."""
    depth = _finite("depth_mm", depth_mm)
    area = _finite("area_m2", area_m2)
    if area <= 0:
        raise IrrigationError("Area must be greater than 0 square metres.")
    if depth < 0:
        raise IrrigationError("Depth must be nonnegative.")
    return float(np.multiply(depth, area))


def leaching_fraction(ecw_ds_m: float, target_ece_ds_m: float, method: LeachingMethod) -> float:
    """Return LR in [0, 1). Raises when the equation is not usable for these inputs."""
    ecw = _finite("ecw_ds_m", ecw_ds_m)
    target = _finite("target_ece_ds_m", target_ece_ds_m)
    if ecw < 0 or target <= 0:
        raise IrrigationError("ECw must be nonnegative and the leaching-target ECe must be greater than 0.")
    if method is LeachingMethod.conventional_40_30_20_10:
        denominator = 5.0 * target - ecw
        formula = "LR = ECw / (5 × ECe − ECw)"
    elif method is LeachingMethod.high_frequency:
        denominator = 2.0 * target
        formula = "LR = ECw / (2 × ECe)"
    else:
        raise IrrigationError("Unknown leaching method.")
    if denominator <= 0 or ecw >= denominator:
        raise IrrigationError(
            f"The leaching fraction cannot be computed with {formula}. "
            "For this target ECe the supplied irrigation-water ECw does not yield a fraction below 1."
        )
    fraction = float(np.divide(ecw, denominator))
    if fraction < 0 or fraction >= 1:
        raise IrrigationError("The leaching fraction must be in the range [0, 1).")
    return fraction


def leaching_formula(method: LeachingMethod) -> str:
    if method is LeachingMethod.conventional_40_30_20_10:
        return "LR = ECw / (5 × ECe − ECw)"
    if method is LeachingMethod.high_frequency:
        return "LR = ECw / (2 × ECe)"
    raise IrrigationError("Unknown leaching method.")


def infiltrated_depth_with_leaching_mm(net_crop_mm: float, fraction: float) -> float | None:
    """Depth that must infiltrate so crop use is net_crop and drainage/infiltration = LR.

    Returns None when net crop demand is zero. This equation is not used to invent
    a leaching depth for a day when rainfall already meets ETc.
    """
    net = _finite("net_crop_mm", net_crop_mm)
    lr = _finite("leaching_fraction", fraction)
    if net < 0 or not 0 <= lr < 1:
        raise IrrigationError("Leaching depth needs a nonnegative net crop depth and LR in [0, 1).")
    if net == 0:
        return None
    return float(np.divide(net, 1.0 - lr))


def et0_sensitivity(
    et0_mm: float,
    kc: float,
    effective_rain_mm: float,
    efficiency_percent: float,
    area_m2: float,
) -> list[dict[str, float]]:
    """Calculated partial sensitivity of crop-only gross volume to ET0.

    Factors run from 0.5 to 1.5. This is not a weather forecast and not a
    trained prediction. Rain, Kc, efficiency, and area stay fixed.
    """
    base = _finite("et0_mm", et0_mm)
    factors = np.linspace(0.5, 1.5, 5)
    rows: list[dict[str, float]] = []
    for factor in factors:
        scaled = float(np.multiply(base, factor))
        etc = crop_evapotranspiration_mm(scaled, kc)
        net = net_irrigation_depth_mm(etc, effective_rain_mm)
        gross = gross_depth_mm(net, efficiency_percent)
        rows.append(
            {
                "factor": round(float(factor), 2),
                "et0_mm": scaled,
                "etc_mm": etc,
                "gross_volume_l": volume_litres(gross, area_m2),
            }
        )
    return rows


def strategy_frame(strategies: list[dict[str, object]]) -> list[dict[str, object]]:
    """Build the strategy comparison table with pandas. Missing volumes stay null."""
    frame = pd.DataFrame(strategies, columns=["strategy", "volume_l", "includes_leaching", "kind"])
    cleaned: list[dict[str, object]] = []
    for record in frame.to_dict(orient="records"):
        item: dict[str, object] = {}
        for key, value in record.items():
            if value is None or pd.isna(value):
                item[key] = None
            elif key == "includes_leaching":
                item[key] = bool(value)
            elif key == "volume_l":
                item[key] = float(value)
            else:
                item[key] = value
        cleaned.append(item)
    return cleaned
