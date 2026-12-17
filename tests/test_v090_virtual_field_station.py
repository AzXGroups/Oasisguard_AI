"""Phase 9 regression tests: OasisGuard Virtual Field Station (ESP32 Hardware Simulation Prototype).

Covers:
1. Deterministic telemetry generation across all 4 scenarios
2. Unit conversions (uS/cm <-> dS/m, EC25 temperature compensation, L/min -> m3/hr & L/day)
3. Invalid measurement rejection (NaN, Inf, negative, out-of-range)
4. Stale telemetry rejection (> 3600s or negative age)
5. Sensor Failure scenario safe blocking
6. Bulk soil EC never treated as laboratory ECe
7. Session isolation across concurrent client sessions
8. Integration with existing FastAPI analysis pipeline (zero duplicate calculations)
9. SIMULATED TELEMETRY distinction across API, Reports (EN/AR/HTML/MD/JSON), and Copilot (EN/AR)
10. Honesty & guardrail preservation (iot/contract unchanged, no valve actuation)
"""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
for p in (str(REPO_ROOT / "src"), str(REPO_ROOT / "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.domain.virtual_station import (
    TelemetryValidationError,
    VirtualStationScenario,
    ds_m_to_us_cm,
    flow_l_min_to_daily_liters,
    flow_l_min_to_m3_hr,
    generate_telemetry_frame,
    temp_correct_ec25,
    us_cm_to_ds_m,
    validate_telemetry_frame,
)
from app.main import create_app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_file = tmp_path / "vfs_test.db"
    monkeypatch.setenv("OASISGUARD_DATABASE_PATH", str(db_file))
    monkeypatch.setenv("OASISGUARD_PUBLIC_DEMO_MODE", "false")
    monkeypatch.delenv("OASISGUARD_INTERNAL_API_TOKEN", raising=False)
    monkeypatch.delenv("OASISGUARD_SUPABASE_URL", raising=False)
    app = create_app()
    with TestClient(app) as tc:
        yield tc


def test_deterministic_telemetry_generation_all_scenarios():
    for scen in VirtualStationScenario:
        f1 = generate_telemetry_frame(scen, step=3, seed=42)
        f2 = generate_telemetry_frame(scen, step=3, seed=42)
        assert f1 == f2
        assert f1["provenance"]["origin"] == "simulated_telemetry"
        assert f1["provenance"]["label"] == "SIMULATED TELEMETRY"
        assert f1["provenance"]["is_simulated"] is True
        assert f1["provenance"]["physical_hardware_connected"] is False
        assert f1["provenance"]["actuation_enabled"] is False
        assert f1["bulk_soil_ec_measurement_kind"] == "bulk_sensor"
        assert f1["bulk_soil_ec_equivalent_to_lab_ece"] is False
        assert f1["bulk_soil_ec_calibration_required"] is True

    normal = generate_telemetry_frame(VirtualStationScenario.normal, step=2, seed=42)
    excess = generate_telemetry_frame(VirtualStationScenario.excess_irrigation, step=2, seed=42)
    saline = generate_telemetry_frame(VirtualStationScenario.high_salinity, step=2, seed=42)

    assert excess["delivered_irrigation_volume_l"] > normal["delivered_irrigation_volume_l"] * 1.5
    assert excess["soil_moisture_pct"] > normal["soil_moisture_pct"]
    assert saline["irrigation_water_ec25_ds_m"] > 6.5
    assert normal["irrigation_water_ec25_ds_m"] < 3.0


def test_unit_conversions_and_ec25_compensation():
    assert us_cm_to_ds_m(2500.0) == pytest.approx(2.5, rel=1e-4)
    assert ds_m_to_us_cm(2.5) == pytest.approx(2500.0, rel=1e-4)

    # USDA Handbook 60: EC25 = ECt / (1 + 0.02 * (T - 25))
    assert temp_correct_ec25(3.0, 25.0) == pytest.approx(3.0, rel=1e-4)
    assert temp_correct_ec25(3.3, 30.0) == pytest.approx(3.0, rel=1e-3)

    assert flow_l_min_to_m3_hr(25.0) == pytest.approx(1.5, rel=1e-4)
    assert flow_l_min_to_daily_liters(25.0, irrigation_hours_per_day=5.0) == pytest.approx(7500.0, rel=1e-4)

    with pytest.raises(TelemetryValidationError):
        us_cm_to_ds_m(-10.0)
    with pytest.raises(TelemetryValidationError):
        temp_correct_ec25(float("nan"), 25.0)
    with pytest.raises(TelemetryValidationError):
        temp_correct_ec25(2.5, 95.0)
    with pytest.raises(TelemetryValidationError):
        flow_l_min_to_m3_hr(-1.0)
    with pytest.raises(TelemetryValidationError):
        flow_l_min_to_daily_liters(10.0, irrigation_hours_per_day=30.0)


def test_invalid_measurements_and_stale_data_rejected():
    base = generate_telemetry_frame(VirtualStationScenario.normal, step=1, seed=42)
    assert validate_telemetry_frame(base)["valid_for_pipeline"] is True

    # Invalid NaN water EC
    bad_nan = dict(base, irrigation_water_ec25_ds_m=float("nan"))
    v_nan = validate_telemetry_frame(bad_nan)
    assert v_nan["valid_for_pipeline"] is False
    assert "irrigation_water_ec25_ds_m" in v_nan["rejected_fields"]

    # Out-of-range soil moisture
    bad_moist = dict(base, soil_moisture_pct=125.0)
    v_moist = validate_telemetry_frame(bad_moist)
    assert v_moist["valid_for_pipeline"] is False
    assert "soil_moisture_pct" in v_moist["rejected_fields"]

    # Negative flow
    bad_flow = dict(base, water_flow_l_min=-3.5)
    v_flow = validate_telemetry_frame(bad_flow)
    assert v_flow["valid_for_pipeline"] is False
    assert "water_flow_l_min" in v_flow["rejected_fields"]

    # Stale telemetry (> 3600s)
    stale = dict(base, age_seconds=4800)
    v_stale = validate_telemetry_frame(stale)
    assert v_stale["valid_for_pipeline"] is False
    assert v_stale["stale_data"] is True

    # Negative age (future timestamp)
    future = dict(base, age_seconds=-120)
    v_future = validate_telemetry_frame(future)
    assert v_future["valid_for_pipeline"] is False
    assert v_future["stale_data"] is True


def test_sensor_failure_scenario_safely_blocked_from_pipeline(client: TestClient):
    hdrs = {"X-OasisGuard-Station-Session": "sess_fault_check"}
    r = client.post(
        "/api/v1/iot/virtual-station/control",
        headers=hdrs,
        json={"action": "set_scenario", "scenario": "sensor_failure"},
    )
    assert r.status_code == 200
    assert r.json()["scenario"] == "sensor_failure"

    # Step 0 (stale) must be blocked
    a0 = client.post("/api/v1/iot/virtual-station/analyze", headers=hdrs, json={})
    assert a0.status_code == 200
    body0 = a0.json()
    assert body0["pipeline_status"] == "blocked_invalid_telemetry"
    assert body0["analysis"] is None
    assert body0["validation"]["stale_data"] is True

    # Step 1 (probe fault + out-of-range sentinels) must be blocked
    s1 = client.post("/api/v1/iot/virtual-station/control", headers=hdrs, json={"action": "step"})
    assert s1.status_code == 200
    assert s1.json()["latest"]["device_health"]["overall_health"] == "fault"

    a1 = client.post("/api/v1/iot/virtual-station/analyze", headers=hdrs, json={})
    assert a1.status_code == 200
    body1 = a1.json()
    assert body1["pipeline_status"] == "blocked_invalid_telemetry"
    assert body1["analysis"] is None
    assert body1["validation"]["sensor_fault_active"] is True


def test_session_isolation_between_concurrent_clients(client: TestClient):
    h_a = {"X-OasisGuard-Station-Session": "tester_session_alpha"}
    h_b = {"X-OasisGuard-Station-Session": "tester_session_beta"}

    # Session A switches to high_salinity and steps twice
    client.post(
        "/api/v1/iot/virtual-station/control",
        headers=h_a,
        json={"action": "set_scenario", "scenario": "high_salinity"},
    )
    client.post("/api/v1/iot/virtual-station/control", headers=h_a, json={"action": "start"})
    client.post("/api/v1/iot/virtual-station/control", headers=h_a, json={"action": "step"})
    client.post("/api/v1/iot/virtual-station/control", headers=h_a, json={"action": "step"})

    # Session B switches to excess_irrigation and remains paused at step 0
    client.post(
        "/api/v1/iot/virtual-station/control",
        headers=h_b,
        json={"action": "set_scenario", "scenario": "excess_irrigation"},
    )

    state_a = client.get("/api/v1/iot/virtual-station/state", headers=h_a).json()
    state_b = client.get("/api/v1/iot/virtual-station/state", headers=h_b).json()

    assert state_a["scenario"] == "high_salinity"
    assert state_a["step"] == 2
    assert state_a["running"] is True

    assert state_b["scenario"] == "excess_irrigation"
    assert state_b["step"] == 0
    assert state_b["running"] is False

    # Resetting A does not affect B
    reset_a = client.post("/api/v1/iot/virtual-station/control", headers=h_a, json={"action": "reset"}).json()
    assert reset_a["step"] == 0
    assert reset_a["running"] is False
    assert client.get("/api/v1/iot/virtual-station/state", headers=h_b).json()["scenario"] == "excess_irrigation"


def test_pipeline_integration_matches_existing_engine_and_blocks_bulk_ec_as_ece(client: TestClient):
    hdrs = {"X-OasisGuard-Station-Session": "sess_pipeline_parity"}
    client.post(
        "/api/v1/iot/virtual-station/control",
        headers=hdrs,
        json={"action": "set_scenario", "scenario": "high_salinity"},
    )
    res = client.post(
        "/api/v1/iot/virtual-station/analyze",
        headers=hdrs,
        json={
            "area_m2": 1000.0,
            "tree_count": 50,
            "et0_mm_per_day": 6.5,
            "kc": 0.9,
            "efficiency_percent": 85.0,
            "effective_rain_mm_per_day": 0.0,
            "irrigation_method": "drip",
            "ecw_alert_ds_m": 2.7,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["pipeline_status"] == "analyzed_simulated_telemetry"
    assert body["origin"] == "simulated_telemetry"
    assert body["label"] == "SIMULATED TELEMETRY"
    assert body["physical_hardware_connected"] is False
    assert body["actuation_enabled"] is False

    # Bulk soil EC MUST NEVER be used as lab ECe
    mapped = body["mapped_inputs"]
    assert mapped["salinity_kind"] == "ecw"
    assert mapped["bulk_soil_ec_used_as_lab_ece"] is False
    assert body["analysis"]["salinity"]["kind"] == "ecw"
    assert body["analysis"]["input_provenance"]["is_simulated_telemetry"] is True

    # Exact parity with calling /api/v1/analyze directly (no duplicate scientific calculations!)
    direct = client.post("/api/v1/analyze", json=body["analysis_request"])
    assert direct.status_code == 200
    direct_json = direct.json()
    assert body["analysis"]["crop"] == direct_json["crop"]
    assert body["analysis"]["salinity"]["value_ds_m"] == direct_json["salinity"]["value_ds_m"]
    assert (
        body["analysis"]["v04_optimization"]["recommendation_status"]
        == direct_json["v04_optimization"]["recommendation_status"]
    )
    # High salinity scenario must preserve specialist-review / no-actionable guardrail
    assert body["analysis"]["v04_optimization"]["actionable_recommendation"] is None

    # /api/v1/iot/contract must remain strictly honest and unchanged
    contract = client.get("/api/v1/iot/contract").json()
    assert contract["connected"] is False
    assert contract["readings_stored"] is False
    assert contract["simulated_readings"] is False


def test_simulated_telemetry_labeled_in_reports_and_copilot_en_ar(client: TestClient):
    hdrs = {"X-OasisGuard-Station-Session": "sess_report_copilot"}
    pipe = client.post("/api/v1/iot/virtual-station/analyze", headers=hdrs, json={}).json()
    analysis_req = pipe["analysis_request"]

    # Technical HTML & MD reports must clearly distinguish SIMULATED TELEMETRY
    for fmt in ("html", "md", "json"):
        rep = client.post(
            "/api/v1/reports/export",
            json={
                "analysis": analysis_req,
                "farm_profile": {"name": "Virtual Station Block", "origin": "simulated_telemetry"},
                "lang": "en",
                "fmt": fmt,
                "style": "expert",
            },
        )
        assert rep.status_code == 200
        assert "SIMULATED TELEMETRY" in rep.text

    # Farmer HTML report must also clearly distinguish SIMULATED TELEMETRY
    frep = client.post(
        "/api/v1/reports/export",
        json={
            "analysis": analysis_req,
            "farm_profile": {"name": "Virtual Station Block", "origin": "simulated_telemetry"},
            "lang": "ar",
            "fmt": "html",
            "style": "farmer",
        },
    )
    assert frep.status_code == 200
    assert "SIMULATED TELEMETRY" in frep.text

    # Copilot (EN & AR offline deterministic) must clearly distinguish SIMULATED TELEMETRY
    chat_en = client.post(
        "/api/v1/copilot/chat",
        json={
            "question": "What does the current irrigation and salinity status show?",
            "lang": "en",
            "audience": "farmer",
            "analysis": analysis_req,
            "farm_profile": {"name": "Virtual Station Block", "origin": "simulated_telemetry"},
            "dashboard_context": {"virtual_station_active": True},
            "offline_only": True,
        },
    )
    assert chat_en.status_code == 200
    assert "SIMULATED TELEMETRY" in chat_en.json()["reply"]

    chat_ar = client.post(
        "/api/v1/copilot/chat",
        json={
            "question": "ما حالة الري والملوحة الحالية؟",
            "lang": "ar",
            "audience": "farmer",
            "analysis": analysis_req,
            "farm_profile": {"name": "Virtual Station Block", "origin": "simulated_telemetry"},
            "dashboard_context": {"virtual_station_active": True},
            "offline_only": True,
        },
    )
    assert chat_ar.status_code == 200
    assert "بيانات استشعار محاكاة" in chat_ar.json()["reply"]
    assert "SIMULATED TELEMETRY" in chat_ar.json()["reply"]


def test_stale_telemetry_withholds_copilot_guidance_and_marks_exported_reports_en_ar(client: TestClient):
    hdrs = {"X-OasisGuard-Station-Session": "sess_stale_report_copilot"}
    pipe = client.post("/api/v1/iot/virtual-station/analyze", headers=hdrs, json={}).json()
    analysis_req = pipe["analysis_request"]

    # Copilot EN & AR must withhold current irrigation guidance when telemetry_stale=True
    stale_ctx = {
        "virtual_station_active": True,
        "telemetry_stale": True,
        "telemetry_stale_info": {"reason": "stale", "timestamp": pipe["telemetry"]["timestamp"]},
    }
    en_reply = client.post(
        "/api/v1/copilot/chat",
        json={
            "question": "Can I safely reduce irrigation to conserve water?",
            "lang": "en",
            "audience": "farmer",
            "analysis": analysis_req,
            "farm_profile": {"name": "Virtual Station Block", "origin": "simulated_telemetry"},
            "dashboard_context": stale_ctx,
            "offline_only": True,
        },
    )
    assert en_reply.status_code == 200
    en_text = en_reply.json()["reply"]
    assert "Last valid analysis — outdated telemetry" in en_text
    assert "withheld" in en_text.lower()

    ar_reply = client.post(
        "/api/v1/copilot/chat",
        json={
            "question": "هل يمكنني تقليل الري لتوفير المياه؟",
            "lang": "ar",
            "audience": "farmer",
            "analysis": analysis_req,
            "farm_profile": {"name": "Virtual Station Block", "origin": "simulated_telemetry"},
            "dashboard_context": stale_ctx,
            "offline_only": True,
        },
    )
    assert ar_reply.status_code == 200
    ar_text = ar_reply.json()["reply"]
    assert "آخر تحليل صالح — بيانات استشعار قديمة" in ar_text
    assert "حجب" in ar_text

    # Exported reports (HTML, MD, JSON, CSV, Farmer HTML/MD) must embed stale-data warnings
    for fmt, style in (("html", "expert"), ("md", "expert"), ("json", "expert"), ("csv", "expert"), ("html", "farmer"), ("md", "farmer")):
        rep = client.post(
            "/api/v1/reports/export",
            json={
                "analysis": analysis_req,
                "farm_profile": {"name": "Virtual Station Block", "origin": "simulated_telemetry"},
                "lang": "en",
                "fmt": fmt,
                "style": style,
                "telemetry_stale": True,
            },
        )
        assert rep.status_code == 200
        assert "Last valid analysis — outdated telemetry" in rep.text

