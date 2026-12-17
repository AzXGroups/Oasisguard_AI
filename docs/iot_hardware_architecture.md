# OasisGuard AI — Future ESP32 IoT Hardware Integration Architecture

> **Honesty & Scope Boundary (`v0.8` MVP)**:  
> **No physical hardware is connected**, **no MQTT broker is running**, **no live sensor readings are stored or fabricated**, and **no autonomous valve actuation is enabled**. This document reviews the existing `GET /api/v1/iot/contract` boundary (`backend/app/domain/iot.py`) and defines the reference hardware and telemetry architecture for a future Al Dhafra field pilot.

---

## 1. Review of Existing IoT Contract (`backend/app/domain/iot.py`)

The current FastAPI service already enforces strict honesty and scientific separation guardrails:

- `GET /api/v1/iot/contract` returns:
  - `connected: false`, `readings_stored: false`, `simulated_readings: false`
  - `hardware: "esp32"`, `transport: "mqtt"`
  - `topic_pattern: "oasisguard/{farm_id}/sensors/{sensor_id}"`
  - `payload_fields`: `measurement_kind` (`ece | ecw | bulk_sensor`), `value` (`dS/m`), `unit`, `observed_at` (ISO-8601 UTC), `sensor_id`, `farm_id`.
- `FUTURE_READING_DDL` defines a future `sensor_readings` SQL table with a strict `CHECK (measurement_kind IN ('ece', 'ecw', 'bulk_sensor'))` constraint.
- **Key Architectural Strength**: Bulk soil probe outputs (`bulk_sensor`) are structurally forbidden from being stored or compared as saturated-paste soil extract (`ece`), preventing uncalibrated sensor misuse.
- **Gaps Addressed by This Future Architecture**:
  1. Adding `temperature_c`, `moisture_pct`, `flow_liters_day`, `battery_v`, and `calibration_id` columns for full `EC25` temperature correction and real flow-meter baseline replacement.
  2. Specifying TLS authentication, power/connectivity resilience for Al Dhafra hyper-arid farms, and strict human-in-the-loop safety boundaries (advisory telemetry only — no closed-loop valve control).

---

## 2. Target Field Hardware Stack (Future Pilot Only)

| Subsystem | Recommended Component Class | Measurement / Role | Strict OasisGuard Data Mapping |
| :--- | :--- | :--- | :--- |
| **Field Node MCU** | **ESP32-S3** (solar + LiFePO4 battery, IP65 enclosure, deep-sleep duty cycle) | Samples sensors every 30–60 min, timestamps via NTP/RTC, publishes over TLS | `sensor_id`, `farm_id`, `observed_at` (UTC) |
| **Connectivity** | Wi-Fi / 4G LTE-M / NB-IoT or **LoRaWAN gateway** (for remote Al Dhafra palm blocks without Wi-Fi) | Store-and-forward ring buffer on flash during outages | `origin = "measured"` (or `measured_sensor`) |
| **Irrigation Water EC Sensor** | Industrial RS-485 Modbus / 4–20 mA inline conductivity probe (`0–20 dS/m`, isolated) installed on mainline/sub-main | Measures actual irrigation-water salinity | `measurement_kind = "ecw"` + `temp_correct_ec25` |
| **Soil Moisture & Bulk EC Sensors** | SDI-12 / RS-485 capacitive or TDR multi-depth probes (30 cm, 60 cm, 90 cm in root zone) | Tracks volumetric soil water content (`%`) and raw bulk soil conductivity | **Strictly `measurement_kind = "bulk_sensor"`** (never converted to `ECe` without documented site-specific lab calibration!) |
| **Temperature Sensors** | Waterproof **DS18B20** / PT100 (water line + soil depth) | Enables `EC25 = ECt / (1 + 0.02 × (T − 25))` correction and heat-stress diagnostics | `temperature_c` + `temperature_corrected: true` |
| **Inline Flow Meter** | Ultrasonic or Hall-effect pulse / Modbus flow meter on block sub-main | Measures actual applied daily irrigation volume (`L/day`) & detects line leaks/clogging | Replaces manual `baseline_daily_liters` with measured applied volume & feeds efficiency audit |

---

## 3. End-to-End Telemetry & Validation Architecture

```mermaid
flowchart LR
  subgraph Field["Al Dhafra Date Palm Block (Future Pilot)"]
    WEC["Water ECw + Temp Probe"] --> MCU["ESP32-S3 Node (Solar / Deep Sleep)"]
    SM["Soil Moisture + Bulk EC Probes (30/60/90 cm)"] --> MCU
    FM["Inline Flow Meter (L/day)"] --> MCU
  end

  MCU -->|"MQTT over TLS 1.2+ (Client Cert / Token)"| BROKER["Managed MQTT Broker"]
  BROKER -->|"Webhook / Worker"| API["FastAPI Ingestion Endpoint (/api/v1/iot/readings)"]

  subgraph Validation["OasisGuard Deterministic Validation Pipeline"]
    API --> Q1["Schema & Range Check (Finite, Nonnegative, UTC observed_at)"]
    Q1 --> Q2["EC25 Temperature Correction (USDA HB-60)"]
    Q2 --> Q3["Strict Kind Separation (ECw vs ECe vs bulk_sensor)"]
  end

  Q3 --> DB["PostgreSQL / Supabase (sensor_readings + calibration_log)"]
  DB --> ENGINE["Deterministic FAO-56 / FAO-29 + Monte Carlo + Measurement Intelligence"]
  ENGINE --> UI["Farmer Dashboard & Advanced Analytics (Advisory Only)"]
```

---

## 4. Proposed Extended Telemetry Payload & Database Schema (Not Yet Migrated)

### MQTT JSON Payload (`oasisguard/{farm_id}/sensors/{sensor_id}`)
```json
{
  "farm_id": "al-dhafra-block-01",
  "sensor_id": "esp32-node-01",
  "observed_at": "2026-12-15T06:00:00Z",
  "readings": [
    {"measurement_kind": "ecw", "value": 3.12, "unit": "dS/m", "temperature_c": 31.5},
    {"measurement_kind": "bulk_sensor", "value": 1.85, "unit": "dS/m", "depth_cm": 60, "moisture_pct": 24.1, "temperature_c": 28.4},
    {"measurement_kind": "flow_volume", "value": 7840.0, "unit": "L/day"}
  ],
  "device_health": {"battery_v": 3.31, "rssi_dbm": -78}
}
```

### Extended Future DDL (Builds on `FUTURE_READING_DDL`)
- Retain strict `CHECK (measurement_kind IN ('ece', 'ecw', 'bulk_sensor', 'soil_moisture', 'temperature', 'flow_volume'))`.
- Add nullable `temperature_c`, `temperature_corrected`, `depth_cm`, `moisture_pct`, `calibration_ref`, and `ingested_at` columns.
- **Never overwrite or mix** laboratory `ece` rows with `bulk_sensor` telemetry rows.

---

## 5. Safety, Security & Field-Validation Prerequisites

1. **Advisory-Only Boundary (No Autonomous Valve Control)**: Hardware integration is strictly **read-only telemetry**. Automated solenoid/valve actuation is out of scope until independent Al Dhafra agronomic field trials, redundant mechanical flow limiters, and local manual overrides are verified.
2. **Security**: Mutual TLS or per-device rotated tokens, topic ACLs scoped to `oasisguard/{farm_id}/#`, payload schema validation, and rate limiting.
3. **Site Calibration Protocol (Pending Field Validation)**:
   - Compare handheld / inline `ECw` against certified KCl standard solutions (`1.413` and `12.88 dS/m`).
   - Collect paired saturated-paste laboratory `ECe` soil samples across 3 depths to build any site-specific `bulk_sensor → ECe` calibration curve before ever enabling sensor-based soil-salinity alerts.
   - Audit emitter catch-can distribution uniformity against inline flow-meter readings to replace unverified `default_application_efficiency` (`80%`) with measured block efficiency.

---

## 6. Phase 9 Implementation Status & Phased Hardware Integration Roadmap

> **Honesty Boundary (Phase 9 — `dev/v0.8-phase-a`)**:  
> Phase 9 implements a **deterministic software simulation prototype** (the **Virtual Field Station** inside the existing Simulation page) to validate telemetry ingestion schemas, unit conversions, stale/fault rejection, bulk-EC isolation, and pipeline integration **before** procuring or deploying field hardware. It is **not** a physically constructed or field-validated device, no physical ESP32 node or MQTT broker is connected (`/api/v1/iot/contract` remains `connected: false`, `simulated_readings: false`), and **no pump or valve actuation** is implemented.

### Implemented in Phase 9 (Simulated Integration Prototype)
- **Deterministic Telemetry Simulator (`backend/app/domain/virtual_station.py`)**: Models ESP32-S3 telemetry cadence (`15 min` step), USDA HB-60 `EC25` temperature compensation, `µS/cm ↔ dS/m` and `L/min → m³/hr → L/day` conversions, and 4 deterministic scenarios (`normal`, `excess_irrigation`, `high_salinity`, `sensor_failure`) with strict per-session isolation.
- **Validation & Pipeline Bridge (`/api/v1/iot/virtual-station/{state,control,analyze}`)**: Rejects non-finite, out-of-range, stale (`> 3600 s`), or faulted readings before analysis; maps ONLY valid `irrigation_water_ec25_ds_m` (`kind="ecw"`) and `delivered_irrigation_volume_l` to the existing `run_analysis()` engine with `origin="simulated_telemetry"`; strictly quarantines `bulk_soil_ec` (`measurement_kind="bulk_sensor"`, `equivalent_to_lab_ece=false`).
- **End-to-End Provenance Labeling**: Explicitly marks **`SIMULATED TELEMETRY`** across the Simulation panel, top status strip, exported reports (HTML/MD/JSON), and bilingual Copilot responses (EN/AR).

### Future Physical Hardware Integration Roadmap (Post-Phase 9)

| Milestone | Scope | Exit Criteria | Status |
| :--- | :--- | :--- | :---: |
| **Phase 9 (Current)** | Virtual Field Station deterministic ESP32 simulator, validation gate, pipeline bridge, UI concept visual, and regression suite | `214/214` QA gate passing; strict bulk-EC & stale/fault isolation verified | **Completed (Simulated Prototype)** |
| **Phase 10 — Bench Prototype** | Assemble 1 physical ESP32-S3 bench unit with solar/LiFePO4 power, DS18B20 temperature probe, RS-485 water EC sensor, and Hall-effect flow sensor | 72-hour continuous MQTT-over-TLS soak test against certified KCl standards (`1.413` & `12.88 dS/m`) and bucket-calibrated flow volume (`±5%`) | Planned |
| **Phase 11 — Al Dhafra Shadow Pilot** | Deploy read-only telemetry node on 1 cooperating Al Dhafra date-palm block alongside existing manual irrigation | 90-day parallel logging; paired laboratory saturated-paste `ECe` calibration curves at 30/60/90 cm; documented specialist review | Planned |
| **Phase 12 — Multi-Block Advisory Rollout** | Expand read-only telemetry across multiple farm blocks with automated sensor-drift alerts and calibration expiry tracking | Validated calibration lifecycle, field-measured distribution uniformity, and zero unverified autonomous actuation | Future |
