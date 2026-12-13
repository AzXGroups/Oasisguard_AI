from typing import Tuple, List
from ..models import SalinityReading, ECType

_EC_UNIT_FACTORS = {
    "ds/m": 1.0,
    "ms/cm": 1.0,
    "us/cm": 0.001,
    "µs/cm": 0.001,
    "μs/cm": 0.001,
}


class ValidationIssue:
    def __init__(self, field: str, severity: str, message: str):
        self.field = field
        self.severity = severity
        self.message = message


def to_ds_per_m(value: float, unit: str) -> float:
    """Normalize electrical conductivity from dS/m, mS/cm, or µS/cm to dS/m."""
    if value < 0:
        raise ValueError("Electrical conductivity cannot be negative.")
    key = unit.strip().lower()
    if key not in _EC_UNIT_FACTORS:
        raise ValueError(f"Unsupported EC unit '{unit}'. Expected dS/m, mS/cm, or µS/cm.")
    return float(value) * _EC_UNIT_FACTORS[key]


def temp_correct_ec25(ec_t: float, temp_c: float, alpha: float = 0.02) -> float:
    """Correct electrical conductivity to 25°C reference: EC25 = ECt / (1 + alpha * (T - 25))."""
    if ec_t < 0:
        raise ValueError("EC value cannot be negative.")
    divisor = 1.0 + alpha * (temp_c - 25.0)
    if divisor <= 0:
        raise ValueError("Temperature correction factor must be positive.")
    return ec_t / divisor


def validate_reading(reading: SalinityReading) -> Tuple[SalinityReading, List[ValidationIssue]]:
    issues = []

    if reading.ec_value_ds_m < 0:
        issues.append(ValidationIssue("ec_value_ds_m", "error", "EC cannot be negative."))

    if reading.temperature_c is not None and not reading.temperature_corrected:
        try:
            reading.ec_value_ds_m = temp_correct_ec25(reading.ec_value_ds_m, reading.temperature_c)
            reading.temperature_corrected = True
            issues.append(ValidationIssue("temperature_c", "info", "EC corrected to 25°C reference."))
        except ValueError as exc:
            issues.append(ValidationIssue("temperature_c", "error", str(exc)))

    if reading.ec_type == ECType.EC_bulk and not reading.calibration_note:
        issues.append(
            ValidationIssue(
                "ec_type",
                "warning",
                "Bulk sensor EC requires site-specific calibration to be used as ECe.",
            )
        )

    return reading, issues
