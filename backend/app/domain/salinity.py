"""Salinity screening that keeps ECw, ECe, and bulk sensor EC distinct.

ECe is electrical conductivity of a saturated-paste extract (dS/m).
ECw is electrical conductivity of irrigation water (dS/m).
A bulk sensor reading is the instrument's raw soil EC. It is not converted
to ECe here, and it is not compared with an ECe or ECw threshold.

Alert thresholds are supplied by the caller. This module does not embed a
date-palm tolerance.
"""

from enum import Enum
import math


class MeasurementKind(str, Enum):
    ece = "ece"
    ecw = "ecw"
    bulk_sensor = "bulk_sensor"


class SalinityStatus(str, Enum):
    not_assessed = "not_assessed"
    below_configured_ece_threshold = "below_configured_ece_threshold"
    review_ece_threshold_met = "review_ece_threshold_met"
    review_ece_increase = "review_ece_increase"
    uncalibrated_bulk = "uncalibrated_bulk"
    ecw_threshold_not_configured = "ecw_threshold_not_configured"
    below_configured_ecw_threshold = "below_configured_ecw_threshold"
    review_ecw_threshold_met = "review_ecw_threshold_met"


class SalinityError(ValueError):
    """The salinity inputs cannot be assessed as specified."""


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SalinityError(f"{name} must be a finite number.")
    number = float(value)
    if not math.isfinite(number):
        raise SalinityError(f"{name} must be a finite number.")
    return number


def assess_salinity(
    kind: MeasurementKind,
    value_ds_m: float,
    ece_alert_ds_m: float | None = None,
    ecw_alert_ds_m: float | None = None,
    previous_ece_ds_m: float | None = None,
    caution_on_ece_increase: bool = True,
) -> dict[str, object]:
    """Screen one reading. `caution` is True, False, or None when it cannot be judged."""
    value = _finite("value_ds_m", value_ds_m)
    if value < 0:
        raise SalinityError("Electrical conductivity cannot be negative.")

    if kind is MeasurementKind.bulk_sensor:
        if previous_ece_ds_m is not None:
            raise SalinityError("A previous ECe applies only to a saturated-paste ECe reading.")
        return {
            "kind": kind.value,
            "value_ds_m": value,
            "unit": "dS/m",
            "status": SalinityStatus.uncalibrated_bulk.value,
            "caution": None,
            "comparable_to_ece_threshold": False,
            "comparable_to_ecw_threshold": False,
            "trend_ds_m": None,
            "message": (
                "This is a raw bulk soil EC reading. It was not compared with the ECe or ECw "
                "alert thresholds. A site-specific calibration to saturated-paste ECe is required "
                "before that comparison is meaningful."
            ),
        }

    if kind is MeasurementKind.ecw:
        if previous_ece_ds_m is not None:
            raise SalinityError("A previous ECe applies only to a saturated-paste ECe reading.")
        if ece_alert_ds_m is not None:
            ignored = " The ECe alert was not applied to this irrigation-water reading."
        else:
            ignored = ""
        if ecw_alert_ds_m is None:
            return {
                "kind": kind.value,
                "value_ds_m": value,
                "unit": "dS/m",
                "status": SalinityStatus.ecw_threshold_not_configured.value,
                "caution": None,
                "comparable_to_ece_threshold": False,
                "comparable_to_ecw_threshold": False,
                "trend_ds_m": None,
                "message": (
                    "Irrigation-water ECw is recorded, and no ECw alert threshold is configured. "
                    "It was not compared with an ECe threshold."
                    + ignored
                ),
            }
        alert = _finite("ecw_alert_ds_m", ecw_alert_ds_m)
        if alert <= 0:
            raise SalinityError("The ECw alert threshold must be greater than 0.")
        met = value >= alert
        return {
            "kind": kind.value,
            "value_ds_m": value,
            "unit": "dS/m",
            "status": (
                SalinityStatus.review_ecw_threshold_met.value
                if met
                else SalinityStatus.below_configured_ecw_threshold.value
            ),
            "caution": met,
            "comparable_to_ece_threshold": False,
            "comparable_to_ecw_threshold": True,
            "threshold_ds_m": alert,
            "trend_ds_m": None,
            "message": (
                (
                    "Irrigation-water ECw is at or above the configured ECw alert. "
                    "This reading was not treated as soil ECe."
                )
                if met
                else "Irrigation-water ECw is below the configured ECw alert. This reading was not treated as soil ECe."
            )
            + ignored,
        }

    if kind is not MeasurementKind.ece:
        raise SalinityError("Unknown measurement kind.")

    if ece_alert_ds_m is None:
        raise SalinityError("An ECe alert threshold is required to screen a saturated-paste ECe reading.")
    alert = _finite("ece_alert_ds_m", ece_alert_ds_m)
    if alert <= 0:
        raise SalinityError("The ECe alert threshold must be greater than 0.")

    trend: float | None = None
    if previous_ece_ds_m is not None:
        previous = _finite("previous_ece_ds_m", previous_ece_ds_m)
        if previous < 0:
            raise SalinityError("Previous ECe cannot be negative.")
        trend = value - previous

    threshold_met = value >= alert
    rising = bool(caution_on_ece_increase and trend is not None and trend > 0)
    if threshold_met:
        status = SalinityStatus.review_ece_threshold_met
        message = (
            "Saturated-paste ECe is at or above the configured alert. "
            "The threshold is a project setting, not a built-in date-palm standard."
        )
    elif rising:
        status = SalinityStatus.review_ece_increase
        message = (
            "Saturated-paste ECe is below the configured alert and higher than the previous "
            "comparable ECe reading. The increase rule is a monitoring policy and can respond "
            "to measurement noise."
        )
    else:
        status = SalinityStatus.below_configured_ece_threshold
        message = "Saturated-paste ECe is below the configured alert."
        if trend is not None and trend > 0 and not caution_on_ece_increase:
            message += " An increase versus the previous reading was not flagged because that policy is off."

    return {
        "kind": kind.value,
        "value_ds_m": value,
        "unit": "dS/m",
        "status": status.value,
        "caution": threshold_met or rising,
        "comparable_to_ece_threshold": True,
        "comparable_to_ecw_threshold": False,
        "threshold_ds_m": alert,
        "trend_ds_m": trend,
        "message": message,
    }
