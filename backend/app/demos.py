"""Labeled synthetic scenarios. These are inputs for the calculator, not field datasets."""

from app.schemas import Origin

PROVENANCE = Origin.synthetic_demonstration.value

_COMMON_NOTE = "Synthetic demonstration inputs. Not measurements from an Al Dhafra farm."


def _base(**overrides: object) -> dict:
    request = {
        "area_m2": 1000,
        "et0_mm_per_day": 5,
        "et0_origin": PROVENANCE,
        "kc": 0.8,
        "kc_origin": PROVENANCE,
        "efficiency_percent": 80,
        "effective_rain_mm_per_day": 0,
        "rain_origin": PROVENANCE,
        "reported_irrigation_l_per_day": 6000,
        "reported_irrigation_origin": PROVENANCE,
        "leaching": None,
        "salinity": {
            "kind": "ece",
            "value_ds_m": 4,
            "origin": PROVENANCE,
            "ece_alert_ds_m": 5,
            "ecw_alert_ds_m": None,
            "previous_ece_ds_m": 3.8,
            "caution_on_ece_increase": True,
        },
        "scenario_origin": PROVENANCE,
    }
    request.update(overrides)
    return request


SCENARIOS: list[dict] = [
    {
        "id": "demo-monitoring",
        "title": "Monitoring case: ECe under the example alert, higher than the previous reading",
        "summary": _COMMON_NOTE
        + " The 5 dS/m alert is an example configuration. Crop ET uses the supplied Kc of 0.8, which is not a recommended date-palm coefficient.",
        "provenance": PROVENANCE,
        "request": _base(scenario_id="demo-monitoring"),
    },
    {
        "id": "demo-rain",
        "title": "Rainfall case: supplied effective rainfall meets crop ET",
        "summary": _COMMON_NOTE
        + " Effective rainfall is an input of 3 mm. It is not weather-model precipitation.",
        "provenance": PROVENANCE,
        "request": _base(
            scenario_id="demo-rain",
            area_m2=100,
            et0_mm_per_day=2,
            kc=1,
            efficiency_percent=100,
            effective_rain_mm_per_day=3,
            reported_irrigation_l_per_day=0,
            salinity={
                "kind": "ece",
                "value_ds_m": 1,
                "origin": PROVENANCE,
                "ece_alert_ds_m": 5,
                "previous_ece_ds_m": 1,
                "caution_on_ece_increase": True,
            },
        ),
    },
    {
        "id": "demo-threshold",
        "title": "Alert case: saturated-paste ECe is at or above the configured threshold",
        "summary": _COMMON_NOTE + " The threshold is the example value 5 dS/m, not a crop standard.",
        "provenance": PROVENANCE,
        "request": _base(
            scenario_id="demo-threshold",
            area_m2=100,
            et0_mm_per_day=2,
            kc=1,
            efficiency_percent=100,
            reported_irrigation_l_per_day=200,
            salinity={
                "kind": "ece",
                "value_ds_m": 6,
                "origin": PROVENANCE,
                "ece_alert_ds_m": 5,
                "previous_ece_ds_m": 6,
                "caution_on_ece_increase": True,
            },
        ),
    },
    {
        "id": "demo-leaching",
        "title": "Soil-health case: crop-only demand matches reported irrigation; the leaching allowance does not",
        "summary": _COMMON_NOTE
        + " Leaching uses the conventional Ayers & Westcot equation with ECw 1.5 dS/m and a target ECe of 4 dS/m. That target is part of the demonstration, not a date-palm standard.",
        "provenance": PROVENANCE,
        "request": _base(
            scenario_id="demo-leaching",
            reported_irrigation_l_per_day=5000,
            leaching={
                "method": "conventional_40_30_20_10",
                "ecw_ds_m": 1.5,
                "target_ece_ds_m": 4,
                "ecw_origin": PROVENANCE,
            },
            salinity={
                "kind": "ece",
                "value_ds_m": 4,
                "origin": PROVENANCE,
                "ece_alert_ds_m": 5,
                "previous_ece_ds_m": 4,
                "caution_on_ece_increase": True,
            },
        ),
    },
    {
        "id": "demo-bulk-sensor",
        "title": "Sensor case: a raw bulk EC reading is not treated as ECe",
        "summary": _COMMON_NOTE
        + " The value 6 dS/m is a bulk sensor reading. An ECe alert of 5 dS/m is configured and must not be applied to it.",
        "provenance": PROVENANCE,
        "request": _base(
            scenario_id="demo-bulk-sensor",
            salinity={
                "kind": "bulk_sensor",
                "value_ds_m": 6,
                "origin": PROVENANCE,
                "ece_alert_ds_m": 5,
                "caution_on_ece_increase": True,
            },
        ),
    },
]


def list_scenarios() -> list[dict]:
    return SCENARIOS


def find_scenario(scenario_id: str) -> dict | None:
    for scenario in SCENARIOS:
        if scenario["id"] == scenario_id:
            return scenario
    return None
