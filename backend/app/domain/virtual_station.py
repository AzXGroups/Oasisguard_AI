"""Deterministic ESP32 Virtual Field Station telemetry simulator & validation boundary.

HONESTY & SCOPE BOUNDARY (Phase 9):
- This module is a SIMULATED integration prototype, NOT a physically constructed or
  field-validated hardware device.
- No physical ESP32 microcontroller, soil probe, inline EC sensor, flow meter, or MQTT
  broker is connected.
- No pump, solenoid, or valve actuation is implemented or permitted.
- Bulk soil EC (`bulk_sensor`) is NEVER treated as or converted to saturated-paste
  laboratory ECe without documented site-specific calibration and paired lab evidence.
"""

from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from enum import Enum
import math
import threading
from typing import Any


MAX_TELEMETRY_AGE_SECONDS = 3600
MAX_HISTORY_FRAMES = 24
MAX_SESSIONS = 256
SIM_STEP_INTERVAL_SECONDS = 900  # 15-minute deterministic telemetry cadence
BASE_SIM_TIMESTAMP = datetime(2026, 12, 17, 6, 0, 0, tzinfo=timezone.utc)
DEFAULT_IRRIGATION_HOURS_PER_DAY = 5.0

BULK_EC_GUARDRAIL_NOTE = (
    "Raw bulk soil EC (measurement_kind='bulk_sensor') is NOT equivalent to saturated-paste "
    "laboratory ECe. Site-specific calibration with paired laboratory soil-extract samples "
    "and documented field evidence is required before any soil-salinity threshold comparison."
)

HARDWARE_HONESTY_NOTE = (
    "SIMULATED TELEMETRY — Virtual Field Station integration prototype only. "
    "No physical ESP32 hardware is constructed or connected, no live sensors are deployed, "
    "and no pump or valve actuation is enabled."
)


class TelemetryValidationError(ValueError):
    """Raised when simulated telemetry is invalid, stale, or in sensor fault."""


class VirtualStationScenario(str, Enum):
    normal = "normal"
    excess_irrigation = "excess_irrigation"
    high_salinity = "high_salinity"
    sensor_failure = "sensor_failure"


SCENARIO_METADATA: dict[str, dict[str, str]] = {
    VirtualStationScenario.normal.value: {
        "id": "normal",
        "title_en": "Normal Conditions",
        "title_ar": "ظروف عادية",
        "summary_en": "Balanced Al Dhafra drip block with moderate water ECw (~2.4 dS/m), steady flow, and healthy solar power.",
        "summary_ar": "قطاع ري بالتنقيط متوازن في الظفرة بملوحة مياه معتدلة (~2.4 dS/m) وتدفق مستقر وطاقة شمسية سليمة.",
    },
    VirtualStationScenario.excess_irrigation.value: {
        "id": "excess_irrigation",
        "title_en": "Excess Irrigation",
        "title_ar": "ري مفرط",
        "summary_en": "Elevated flow rate and daily delivered volume (~15,000+ L/day) with rising root-zone soil moisture.",
        "summary_ar": "ارتفاع معدل التدفق وحجم المياه اليومي (~15,000+ لتر/يوم) مع تزايد رطوبة التربة.",
    },
    VirtualStationScenario.high_salinity.value: {
        "id": "high_salinity",
        "title_en": "High Salinity",
        "title_ar": "ملوحة عالية",
        "summary_en": "Saline groundwater intrusion (~7.4 dS/m ECw) with elevated bulk soil EC (still uncalibrated, not lab ECe).",
        "summary_ar": "ارتفاع ملوحة مياه الري (~7.4 dS/m ECw) مع زيادة الموصلية الظاهرية للتربة (غير معايرة كـ ECe مخبري).",
    },
    VirtualStationScenario.sensor_failure.value: {
        "id": "sensor_failure",
        "title_en": "Sensor Failure",
        "title_ar": "عطل الحساسات",
        "summary_en": "Simulated probe fault, out-of-range readings, stale timestamps, and degraded link — safely blocked from analysis.",
        "summary_ar": "محاكاة عطل الحساسات وقراءات غير صالحة وبيانات قديمة وضعف اتصال — يتم حجبها بأمان عن التحليل.",
    },
}


def _ensure_finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TelemetryValidationError(f"{name} must be a finite number.")
    num = float(value)
    if not math.isfinite(num):
        raise TelemetryValidationError(f"{name} must be a finite number.")
    return num


def us_cm_to_ds_m(value_us_cm: float) -> float:
    """Convert electrical conductivity from uS/cm to dS/m (1 dS/m = 1000 uS/cm)."""
    val = _ensure_finite("value_us_cm", value_us_cm)
    if val < 0:
        raise TelemetryValidationError("Electrical conductivity (uS/cm) cannot be negative.")
    return round(val / 1000.0, 4)


def ds_m_to_us_cm(value_ds_m: float) -> float:
    """Convert electrical conductivity from dS/m to uS/cm."""
    val = _ensure_finite("value_ds_m", value_ds_m)
    if val < 0:
        raise TelemetryValidationError("Electrical conductivity (dS/m) cannot be negative.")
    return round(val * 1000.0, 2)


def temp_correct_ec25(ec_raw_ds_m: float, temp_c: float, alpha: float = 0.02) -> float:
    """USDA Handbook No. 60 linear temperature compensation to 25 C: EC25 = ECt / (1 + alpha * (T - 25))."""
    ec = _ensure_finite("ec_raw_ds_m", ec_raw_ds_m)
    temp = _ensure_finite("temp_c", temp_c)
    a = _ensure_finite("alpha", alpha)
    if ec < 0:
        raise TelemetryValidationError("Electrical conductivity cannot be negative.")
    if temp < -10.0 or temp > 80.0:
        raise TelemetryValidationError("Temperature out of valid EC compensation range (-10 to 80 C).")
    denom = 1.0 + a * (temp - 25.0)
    if denom <= 0.1:
        raise TelemetryValidationError("Invalid temperature compensation factor.")
    return round(ec / denom, 3)


def flow_l_min_to_m3_hr(flow_l_min: float) -> float:
    """Convert water flow from L/min to m3/hr."""
    flow = _ensure_finite("flow_l_min", flow_l_min)
    if flow < 0:
        raise TelemetryValidationError("Water flow rate cannot be negative.")
    return round(flow * 60.0 / 1000.0, 3)


def flow_l_min_to_daily_liters(
    flow_l_min: float,
    irrigation_hours_per_day: float = DEFAULT_IRRIGATION_HOURS_PER_DAY,
) -> float:
    """Convert inline flow rate (L/min) and daily drip runtime (h/day) to daily delivered volume (L/day)."""
    flow = _ensure_finite("flow_l_min", flow_l_min)
    hours = _ensure_finite("irrigation_hours_per_day", irrigation_hours_per_day)
    if flow < 0:
        raise TelemetryValidationError("Water flow rate cannot be negative.")
    if hours < 0 or hours > 24.0:
        raise TelemetryValidationError("Daily irrigation runtime must be between 0 and 24 hours.")
    return round(flow * 60.0 * hours, 1)


def validate_telemetry_frame(
    frame: dict[str, Any],
    max_age_seconds: int = MAX_TELEMETRY_AGE_SECONDS,
) -> dict[str, Any]:
    """Validate a simulated telemetry frame before any input is forwarded to the analysis pipeline.

    Rejects:
    - Non-finite (NaN/Inf), missing, or physically impossible sensor values
    - Stale telemetry exceeding `max_age_seconds`
    - Sensor fault or offline connection statuses

    Always enforces `bulk_ec_excluded_from_ece_screening = True`.
    """
    issues: list[str] = []
    rejected_fields: list[str] = []

    conn = str(frame.get("connection_status") or "offline_simulated")
    sensor_fault_active = conn in ("sensor_fault_simulated", "offline_simulated")
    if conn == "offline_simulated":
        issues.append("Station link is offline (simulated); telemetry cannot be forwarded to analysis.")
    elif conn == "sensor_fault_simulated":
        issues.append("Simulated sensor hardware fault active; readings quarantined from analysis.")

    age_raw = frame.get("age_seconds")
    stale_data = False
    if age_raw is None or isinstance(age_raw, bool) or not isinstance(age_raw, (int, float)) or not math.isfinite(float(age_raw)):
        stale_data = True
        issues.append("Telemetry age_seconds is missing or non-finite.")
        rejected_fields.append("timestamp")
    elif float(age_raw) < 0:
        stale_data = True
        issues.append("Telemetry timestamp is in the future (negative age).")
        rejected_fields.append("timestamp")
    elif float(age_raw) > max_age_seconds or conn == "stale_simulated":
        stale_data = True
        issues.append(
            f"Telemetry is stale ({int(float(age_raw))}s old > {max_age_seconds}s limit); excluded from analysis."
        )
        rejected_fields.append("timestamp")

    def _check_range(field: str, low: float, high: float, label: str) -> None:
        val = frame.get(field)
        if val is None or isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)):
            issues.append(f"{label} is missing or non-finite.")
            rejected_fields.append(field)
            return
        fval = float(val)
        if fval < low or fval > high:
            issues.append(f"{label} ({fval}) is outside valid range [{low}, {high}].")
            rejected_fields.append(field)

    _check_range("soil_moisture_pct", 0.0, 100.0, "Soil moisture (%)")
    _check_range("soil_temperature_c", -10.0, 70.0, "Soil temperature (C)")
    _check_range("bulk_soil_ec_raw_ds_m", 0.0, 40.0, "Bulk soil EC (dS/m)")
    _check_range("irrigation_water_ec_raw_ds_m", 0.0, 30.0, "Irrigation water EC raw (dS/m)")
    _check_range("irrigation_water_ec25_ds_m", 0.0, 30.0, "Irrigation water EC25 (dS/m)")
    _check_range("irrigation_water_temp_c", 0.0, 65.0, "Irrigation water temperature (C)")
    _check_range("water_flow_l_min", 0.0, 500.0, "Water flow (L/min)")
    _check_range("delivered_irrigation_volume_l", 0.0, 250000.0, "Delivered irrigation volume (L/day)")

    probe_statuses = ((frame.get("device_health") or {}).get("sensors") or {})
    for probe_name, probe_state in probe_statuses.items():
        if probe_state == "fault":
            sensor_fault_active = True
            issues.append(f"Probe '{probe_name}' reported fault status.")
            if probe_name not in rejected_fields:
                rejected_fields.append(probe_name)

    valid_for_pipeline = (not issues) and (not stale_data) and (not sensor_fault_active)
    return {
        "valid_for_pipeline": valid_for_pipeline,
        "stale_data": stale_data,
        "sensor_fault_active": sensor_fault_active,
        "issues": issues,
        "rejected_fields": rejected_fields,
        "bulk_ec_excluded_from_ece_screening": True,
        "bulk_ec_note": BULK_EC_GUARDRAIL_NOTE,
    }


def generate_telemetry_frame(
    scenario: VirtualStationScenario | str = VirtualStationScenario.normal,
    step: int = 0,
    seed: int = 42,
    irrigation_hours_per_day: float = DEFAULT_IRRIGATION_HOURS_PER_DAY,
) -> dict[str, Any]:
    """Generate one strictly deterministic ESP32-style simulated telemetry frame."""
    scen = VirtualStationScenario(scenario)
    idx = max(0, int(step))
    phase = (idx * 0.65) + (int(seed) % 17) * 0.13
    wave_a = math.sin(phase)
    wave_b = math.cos(phase * 0.7)

    observed_dt = BASE_SIM_TIMESTAMP + timedelta(seconds=idx * SIM_STEP_INTERVAL_SECONDS)
    observed_iso = observed_dt.isoformat().replace("+00:00", "Z")

    # Defaults for healthy simulated node
    age_seconds = 18 + (idx % 4) * 7
    connection_status = "connected_simulated"
    battery_v = round(3.32 + 0.04 * wave_b, 2)
    solar_charge_w = round(max(0.4, 4.8 + 1.4 * wave_a), 2)
    rssi_dbm = int(round(-72 + 4 * wave_b))
    enclosure_temp_c = round(36.5 + 3.2 * wave_a, 1)

    sensor_health = {
        "soil_moisture": "ok",
        "soil_temperature": "ok",
        "bulk_soil_ec": "ok",
        "irrigation_water_ec": "ok",
        "water_flow": "ok",
    }

    if scen is VirtualStationScenario.normal:
        soil_moisture_pct = round(25.5 + 1.8 * wave_a, 1)
        soil_temp_c = round(28.5 + 1.6 * wave_b, 1)
        bulk_ec_raw = round(1.48 + 0.12 * wave_a, 3)
        water_temp_c = round(27.0 + 1.2 * wave_b, 1)
        water_ec_raw = round(2.50 + 0.14 * wave_a, 3)
        flow_l_min = round(26.7 + 1.1 * wave_b, 2)
    elif scen is VirtualStationScenario.excess_irrigation:
        soil_moisture_pct = round(min(48.0, 36.0 + 0.9 * min(idx, 10) + 1.2 * wave_a), 1)
        soil_temp_c = round(25.2 + 0.9 * wave_b, 1)
        bulk_ec_raw = round(1.05 + 0.08 * wave_a, 3)
        water_temp_c = round(26.2 + 0.8 * wave_b, 1)
        water_ec_raw = round(2.42 + 0.10 * wave_a, 3)
        flow_l_min = round(50.5 + 2.2 * wave_a, 2)
        sensor_health["soil_moisture"] = "warning"
        sensor_health["water_flow"] = "warning"
    elif scen is VirtualStationScenario.high_salinity:
        soil_moisture_pct = round(21.4 + 1.3 * wave_a, 1)
        soil_temp_c = round(32.8 + 1.8 * wave_b, 1)
        bulk_ec_raw = round(4.25 + 0.35 * wave_a, 3)
        water_temp_c = round(31.2 + 1.4 * wave_b, 1)
        water_ec_raw = round(8.35 + 0.45 * wave_a, 3)
        flow_l_min = round(28.0 + 1.0 * wave_b, 2)
        sensor_health["bulk_soil_ec"] = "warning"
        sensor_health["irrigation_water_ec"] = "warning"
    else:
        # Sensor Failure scenario: deterministic fault progression
        # Step 0: degraded link & stale reading; Step 1+: probe faults & invalid sentinel values
        if idx == 0:
            soil_moisture_pct = 24.8
            soil_temp_c = 29.4
            bulk_ec_raw = 1.62
            water_temp_c = 28.0
            water_ec_raw = 2.65
            flow_l_min = 25.0
            age_seconds = 5400  # 90 min stale (> 3600s)
            connection_status = "stale_simulated"
            battery_v = 3.04
            solar_charge_w = 0.6
            rssi_dbm = -95
            sensor_health["soil_moisture"] = "stale"
            sensor_health["irrigation_water_ec"] = "stale"
        elif idx % 2 == 1:
            soil_moisture_pct = -99.0  # Open-circuit sentinel
            soil_temp_c = 29.8
            bulk_ec_raw = -1.0  # Probe short/fault sentinel
            water_temp_c = 28.5
            water_ec_raw = 42.5  # Out-of-range spike
            flow_l_min = 0.0  # Flow dropout
            age_seconds = 4200
            connection_status = "sensor_fault_simulated"
            battery_v = 2.86
            solar_charge_w = 0.1
            rssi_dbm = -104
            sensor_health["soil_moisture"] = "fault"
            sensor_health["bulk_soil_ec"] = "fault"
            sensor_health["irrigation_water_ec"] = "fault"
            sensor_health["water_flow"] = "fault"
        else:
            soil_moisture_pct = 118.5  # Out of 0-100% range
            soil_temp_c = 85.0  # Over-range thermal fault
            bulk_ec_raw = 1.95
            water_temp_c = 28.2
            water_ec_raw = -0.5  # Negative invalid EC
            flow_l_min = -4.0  # Negative invalid flow
            age_seconds = 7200
            connection_status = "offline_simulated"
            battery_v = 2.74
            solar_charge_w = 0.0
            rssi_dbm = -112
            sensor_health["soil_moisture"] = "fault"
            sensor_health["soil_temperature"] = "fault"
            sensor_health["irrigation_water_ec"] = "fault"
            sensor_health["water_flow"] = "fault"

    # Compute temperature-compensated EC25 & unit conversions safely (never fabricate on invalid inputs)
    try:
        bulk_ec25 = temp_correct_ec25(bulk_ec_raw, soil_temp_c)
    except TelemetryValidationError:
        bulk_ec25 = None

    try:
        water_ec25 = temp_correct_ec25(water_ec_raw, water_temp_c)
        water_ec_us_cm = ds_m_to_us_cm(water_ec25)
    except TelemetryValidationError:
        water_ec25 = None
        water_ec_us_cm = None

    try:
        flow_m3_hr = flow_l_min_to_m3_hr(flow_l_min)
        delivered_daily_l = flow_l_min_to_daily_liters(flow_l_min, irrigation_hours_per_day)
    except TelemetryValidationError:
        flow_m3_hr = None
        delivered_daily_l = None

    overall_health = "healthy"
    if any(v == "fault" for v in sensor_health.values()) or connection_status in ("sensor_fault_simulated", "offline_simulated"):
        overall_health = "fault"
    elif any(v in ("warning", "stale") for v in sensor_health.values()) or connection_status in ("stale_simulated", "degraded_simulated"):
        overall_health = "degraded"

    frame: dict[str, Any] = {
        "station_id": "esp32-s3-sim-aldhafra-01",
        "firmware_version": "v0.9.0-sim",
        "scenario": scen.value,
        "step": idx,
        "seed": int(seed),
        "timestamp": observed_iso,
        "observed_at": observed_iso,
        "age_seconds": age_seconds,
        "connection_status": connection_status,
        "soil_moisture_pct": soil_moisture_pct,
        "soil_temperature_c": soil_temp_c,
        "bulk_soil_ec_raw_ds_m": bulk_ec_raw,
        "bulk_soil_ec25_ds_m": bulk_ec25,
        "bulk_soil_ec_measurement_kind": "bulk_sensor",
        "bulk_soil_ec_equivalent_to_lab_ece": False,
        "bulk_soil_ec_calibration_required": True,
        "irrigation_water_ec_raw_ds_m": water_ec_raw,
        "irrigation_water_temp_c": water_temp_c,
        "irrigation_water_ec25_ds_m": water_ec25,
        "irrigation_water_ec_us_cm": water_ec_us_cm,
        "irrigation_water_ec_measurement_kind": "ecw",
        "water_flow_l_min": flow_l_min,
        "water_flow_m3_hr": flow_m3_hr,
        "daily_irrigation_runtime_hours": irrigation_hours_per_day,
        "delivered_irrigation_volume_l": delivered_daily_l,
        "device_health": {
            "overall_health": overall_health,
            "battery_v": battery_v,
            "solar_charge_w": solar_charge_w,
            "rssi_dbm": rssi_dbm,
            "enclosure_temp_c": enclosure_temp_c,
            "sensors": sensor_health,
        },
        "provenance": {
            "origin": "simulated_telemetry",
            "label": "SIMULATED TELEMETRY",
            "is_simulated": True,
            "physical_hardware_connected": False,
            "actuation_enabled": False,
            "hardware_note": HARDWARE_HONESTY_NOTE,
        },
    }
    frame["validation"] = validate_telemetry_frame(frame)
    return frame


class VirtualStationSessionStore:
    """Thread-safe, session-isolated in-memory store for Virtual Field Station simulations.

    Ensures concurrent demo users/testers never share or overwrite each other's
    simulated scenario, step counter, playback state, or telemetry history.
    """

    def __init__(self, max_sessions: int = MAX_SESSIONS) -> None:
        self._lock = threading.Lock()
        self._max_sessions = max(8, int(max_sessions))
        self._sessions: OrderedDict[str, dict[str, Any]] = OrderedDict()

    def _default_state(self, scenario: VirtualStationScenario = VirtualStationScenario.normal, seed: int = 42) -> dict[str, Any]:
        initial_frame = generate_telemetry_frame(scenario=scenario, step=0, seed=seed)
        return {
            "scenario": scenario.value,
            "step": 0,
            "seed": int(seed),
            "running": False,
            "history": [initial_frame],
        }

    def _get_or_create_unlocked(self, session_key: str) -> dict[str, Any]:
        key = (session_key or "default").strip() or "default"
        if key in self._sessions:
            self._sessions.move_to_end(key)
            return self._sessions[key]
        state = self._default_state()
        self._sessions[key] = state
        while len(self._sessions) > self._max_sessions:
            self._sessions.popitem(last=False)
        return state

    def _serialize_unlocked(self, session_key: str, st: dict[str, Any]) -> dict[str, Any]:
        history = list(st["history"])
        latest = history[-1]
        return {
            "session_isolated": True,
            "origin": "simulated_telemetry",
            "label": "SIMULATED TELEMETRY",
            "is_simulated": True,
            "physical_hardware_connected": False,
            "actuation_enabled": False,
            "hardware_note": HARDWARE_HONESTY_NOTE,
            "bulk_ec_guardrail": BULK_EC_GUARDRAIL_NOTE,
            "scenario": st["scenario"],
            "scenario_meta": SCENARIO_METADATA[st["scenario"]],
            "available_scenarios": list(SCENARIO_METADATA.values()),
            "step": st["step"],
            "seed": st["seed"],
            "running": st["running"],
            "latest": latest,
            "history": history,
        }

    def get_state(self, session_key: str) -> dict[str, Any]:
        with self._lock:
            st = self._get_or_create_unlocked(session_key)
            return self._serialize_unlocked(session_key, st)

    def apply_control(
        self,
        session_key: str,
        action: str,
        scenario: VirtualStationScenario | str | None = None,
        seed: int | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            st = self._get_or_create_unlocked(session_key)
            if seed is not None:
                st["seed"] = int(seed)

            if scenario is not None:
                scen_enum = VirtualStationScenario(scenario)
                if scen_enum.value != st["scenario"] or action == "set_scenario":
                    new_st = self._default_state(scenario=scen_enum, seed=st["seed"])
                    new_st["running"] = (action == "start")
                    self._sessions[session_key] = new_st
                    st = new_st

            if action == "start":
                st["running"] = True
            elif action == "pause":
                st["running"] = False
            elif action == "reset":
                scen_enum = VirtualStationScenario(st["scenario"])
                new_st = self._default_state(scenario=scen_enum, seed=st["seed"])
                self._sessions[session_key] = new_st
                st = new_st
            elif action == "step":
                st["step"] += 1
                frame = generate_telemetry_frame(
                    scenario=st["scenario"],
                    step=st["step"],
                    seed=st["seed"],
                )
                st["history"].append(frame)
                if len(st["history"]) > MAX_HISTORY_FRAMES:
                    st["history"] = st["history"][-MAX_HISTORY_FRAMES:]
            elif action == "set_scenario":
                pass
            else:
                raise ValueError(f"Unsupported virtual station control action: {action}")

            return self._serialize_unlocked(session_key, st)
