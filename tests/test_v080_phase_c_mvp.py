"""Phase C Measurement Intelligence, Voice Accessibility, PWA Manifest, and IoT Boundary tests."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile

from fastapi.testclient import TestClient

from app.config import get_settings
from app.copilot import apply_response_guardrails, build_grounded_context
from app.schemas import AnalysisRequest
from app.services import run_analysis
from oasisguard.decision.report import build_report, render_report
from oasisguard.ui_helpers import build_farmer_summary
from oasisguard.voice_accessibility import build_spoken_farm_summary, render_voice_accessibility_html


def _req(**overrides) -> AnalysisRequest:
    base = {
        "area_m2": 1000.0,
        "tree_count": 50,
        "et0_mm_per_day": 6.0,
        "et0_origin": "synthetic_demonstration",
        "kc": 0.9,
        "kc_origin": "synthetic_demonstration",
        "efficiency_percent": 85.0,
        "effective_rain_mm_per_day": 0.0,
        "rain_origin": "synthetic_demonstration",
        "reported_irrigation_l_per_day": 8000.0,
        "reported_irrigation_origin": "synthetic_demonstration",
        "irrigation_method": "drip",
        "scenario_origin": "synthetic_demonstration",
        "salinity": {"kind": "ecw", "value_ds_m": 2.5, "origin": "synthetic_demonstration"},
    }
    base.update(overrides)
    return AnalysisRequest(**base)


def test_measurement_intelligence_ranking_is_calculated_not_hardcoded():
    # Case A: ONLY ECw has screening uncertainty -> ecw_ds_m MUST rank #1 dynamically
    res_ecw_only = run_analysis(
        _req(
            uncertainty={
                "enabled": True,
                "n_samples": 800,
                "seed": 42,
                "ecw_rel_std": 0.25,
                "et0_rel_std": 0.0,
                "kc_half_width": 0.0,
                "eff_minus": 0.0,
                "eff_plus": 0.0,
            }
        )
    )
    mi_a = res_ecw_only["v04_optimization"]["measurement_intelligence"]
    assert mi_a["available"] is True
    assert mi_a["formal_evpi_claimed"] is False
    assert "not a formal expected value of perfect information" in mi_a["methodology_disclaimer"].lower()
    rank_a = mi_a["parameter_sensitivity_ranking"]
    assert rank_a[0]["parameter"] == "ecw_ds_m"
    assert rank_a[0]["decision_sensitivity_score"] > 0.0
    assert all(r["decision_sensitivity_score"] == 0.0 for r in rank_a[1:])

    # Case B: ONLY ET0 has screening uncertainty -> et0_mm_per_day MUST rank #1 dynamically
    res_et0_only = run_analysis(
        _req(
            uncertainty={
                "enabled": True,
                "n_samples": 800,
                "seed": 42,
                "ecw_rel_std": 0.0,
                "et0_rel_std": 0.25,
                "kc_half_width": 0.0,
                "eff_minus": 0.0,
                "eff_plus": 0.0,
            }
        )
    )
    mi_b = res_et0_only["v04_optimization"]["measurement_intelligence"]
    rank_b = mi_b["parameter_sensitivity_ranking"]
    assert rank_b[0]["parameter"] == "et0_mm_per_day"
    assert rank_b[0]["decision_sensitivity_score"] > 0.0
    assert all(r["decision_sensitivity_score"] == 0.0 for r in rank_b[1:])


def test_measurement_intelligence_blocking_gaps_farmer_plain_language_and_copilot_non_evpi():
    # Real farm missing recent lab soil ECe and drainage evidence -> blocking gap takes priority
    req = _req(
        scenario_origin="measured",
        reported_irrigation_origin="measured",
        salinity={"kind": "ecw", "value_ds_m": 2.5, "origin": "measured"},
        drainage_evidence_confirmed=False,
    )
    res = run_analysis(req)
    mi = res["v04_optimization"]["measurement_intelligence"]
    gap_ids = [g["gap_id"] for g in mi["blocking_evidence_gaps"]]
    assert "missing_recent_soil_ece" in gap_ids
    assert "missing_drainage_evidence" in gap_ids
    top = mi["top_priority_measurement"]
    assert top["source"] == "blocking_evidence_gap"
    assert top["id"] == "missing_recent_soil_ece"
    assert "soil" in top["plain_en"].lower()
    assert "التربة" in top["plain_ar"]

    # Copilot grounded context + non-EVPI overclaim check + Report integration
    req_dict = req.model_dump(mode="json")
    ctx = build_grounded_context(req_dict, res)
    assert ctx["measurement_intelligence"]["formal_evpi_claimed"] is False
    guarded, flags = apply_response_guardrails(
        "Our formal EVPI proves checking ECw saves $500.",
        ctx,
        lang="en",
    )
    assert "banned_overclaim_detected" in flags
    assert "Scientific Guardrail Notice" in guarded

    bundle = build_report({"name": "Real Block", "origin": "measured"}, res, req_dict, lang="en")
    md_text = render_report(bundle, "md", lang="en").decode("utf-8")
    assert "Measurement Intelligence" in md_text
    assert "Not Formal EVPI" in md_text


def test_voice_accessibility_widget_en_ar_and_graceful_fallback():
    req = _req()
    res = run_analysis(req)
    req_dict = req.model_dump(mode="json")
    profile = {"name": "Al Dhafra Demo", "origin": "synthetic_demonstration"}
    top_m = res["v04_optimization"]["measurement_intelligence"]["top_priority_measurement"]

    for lang in ("en", "ar"):
        f_sum = build_farmer_summary(res, req_dict, profile, lang=lang)
        script = build_spoken_farm_summary(f_sum, top_measurement=top_m, lang=lang)
        assert "6,353" in script
        read_html = render_voice_accessibility_html(script, mode="read_aloud", lang=lang)
        assert "speechSynthesis" in read_html
        assert "min-height:48px" in read_html
        dict_html = render_voice_accessibility_html("", mode="dictate", lang=lang)
        assert "SpeechRecognition" in dict_html
        if lang == "ar":
            assert 'dir="rtl"' in read_html and 'dir="rtl"' in dict_html


def test_pwa_manifest_icon_and_iot_architecture_honesty():
    with tempfile.TemporaryDirectory() as tmp:
        orig_db = os.environ.get("OASISGUARD_DATABASE_PATH")
        os.environ["OASISGUARD_DATABASE_PATH"] = f"{tmp}/pwa_test.db"
        get_settings.cache_clear()
        from app.main import create_app

        app = create_app()
        client = TestClient(app)
        try:
            mf = client.get("/manifest.json")
            assert mf.status_code == 200
            data = mf.json()
            assert data["short_name"] == "OasisGuard AI"
            assert data["display"] == "standalone"

            icon = client.get("/icon.svg")
            assert icon.status_code == 200
            assert "<svg" in icon.text

            # IoT boundary remains strictly un-connected and non-fabricated
            iot = client.get("/api/v1/iot/contract").json()
            assert iot["connected"] is False
            assert iot["readings_stored"] is False
            assert iot["simulated_readings"] is False
        finally:
            app.state.repository.close()
            if orig_db is None:
                os.environ.pop("OASISGUARD_DATABASE_PATH", None)
            else:
                os.environ["OASISGUARD_DATABASE_PATH"] = orig_db
            get_settings.cache_clear()

    # Future ESP32 hardware architecture doc exists and preserves advisory-only boundary
    arch_doc = Path(__file__).resolve().parent.parent / "docs" / "iot_hardware_architecture.md"
    assert arch_doc.exists()
    content = arch_doc.read_text(encoding="utf-8")
    for term in ("ESP32", "ECw", "bulk_sensor", "DS18B20", "Flow Meter", "No physical hardware is connected"):
        assert term in content
