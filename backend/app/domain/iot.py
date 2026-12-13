"""Future ESP32 / MQTT boundary. Nothing here connects to a broker or invents readings."""

# Documented for a later migration. Not executed.
FUTURE_READING_DDL = """
CREATE TABLE sensor_readings (
    id TEXT PRIMARY KEY,
    farm_id TEXT NOT NULL,
    sensor_id TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    measurement_kind TEXT NOT NULL CHECK (measurement_kind IN ('ece', 'ecw', 'bulk_sensor')),
    value_ds_m REAL NOT NULL,
    unit TEXT NOT NULL,
    origin TEXT NOT NULL
);
"""


def sensor_contract() -> dict[str, object]:
    return {
        "connected": False,
        "readings_stored": False,
        "simulated_readings": False,
        "transport": "mqtt",
        "hardware": "esp32",
        "topic_pattern": "oasisguard/{farm_id}/sensors/{sensor_id}",
        "payload_fields": {
            "measurement_kind": "ece | ecw | bulk_sensor",
            "value": "number, dS/m",
            "unit": "dS/m",
            "observed_at": "ISO-8601 timestamp",
            "sensor_id": "string",
            "farm_id": "string",
        },
        "note": (
            "No MQTT broker is configured. Bulk readings must keep measurement_kind "
            "'bulk_sensor' so they are not stored or interpreted as saturated-paste ECe. "
            "This response contains no sensor values."
        ),
    }
