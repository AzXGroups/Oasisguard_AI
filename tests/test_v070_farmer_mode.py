import os
from unittest.mock import MagicMock

import httpx
import requests

from app.config import get_settings
from app.copilot import run_copilot_chat
from app.schemas import AnalysisRequest
from app.services import run_analysis
from oasisguard.api_client import safe_api_get
from oasisguard.decision.report import build_report, render_farmer_summary_report
from oasisguard.ui_helpers import build_farmer_summary, navigate_workspace_page


def _sample_inputs(**overrides) -> dict:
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
    return base


def test_farmer_and_expert_share_identical_deterministic_analysis():
    inputs = _sample_inputs()
    analysis = run_analysis(AnalysisRequest(**inputs))
    profile = {"name": "Demo Block", "origin": "synthetic_demonstration"}

    f_en = build_farmer_summary(analysis, inputs, profile, lang="en")
    f_ar = build_farmer_summary(analysis, inputs, profile, lang="ar")

    # Shared numbers from deterministic backend
    assert f_en["daily_water_liters"] == analysis["crop"]["gross_volume_l_per_day"]
    assert f_ar["daily_water_liters"] == analysis["crop"]["gross_volume_l_per_day"]
    assert f_en["recommendation_status"] == analysis["v04_optimization"]["recommendation_status"]
    assert f_en["is_demo"] is True


def test_farmer_mode_respects_scientific_recommendation_guardrails():
    profile = {"name": "Demo Block", "origin": "synthetic_demonstration"}

    # 1. Normal conditions (feasible_requires_review): NEVER labeled recommended
    inp_norm = _sample_inputs()
    res_norm = run_analysis(AnalysisRequest(**inp_norm))
    sum_norm = build_farmer_summary(res_norm, inp_norm, profile, lang="en")
    assert sum_norm["recommendation_status"] == "feasible_requires_review"
    assert sum_norm["is_recommended"] is False
    assert sum_norm["guidance_tone"] == "warning"

    # 2. High salinity (none_feasible): strictly withheld
    inp_high = _sample_inputs(salinity={"kind": "ecw", "value_ds_m": 10.0, "origin": "synthetic_demonstration"})
    res_high = run_analysis(AnalysisRequest(**inp_high))
    sum_high = build_farmer_summary(res_high, inp_high, profile, lang="en")
    assert sum_high["recommendation_status"] == "none_feasible"
    assert sum_high["is_recommended"] is False
    assert sum_high["guidance_tone"] == "error"

    # 3. Under-irrigated baseline with safe frontier option (actionable): permitted
    inp_act = _sample_inputs(
        reported_irrigation_l_per_day=6000.0,
        salinity={"kind": "ecw", "value_ds_m": 1.2, "origin": "synthetic_demonstration"},
    )
    res_act = run_analysis(AnalysisRequest(**inp_act))
    sum_act = build_farmer_summary(res_act, inp_act, profile, lang="en")
    assert sum_act["recommendation_status"] == "actionable"
    assert sum_act["is_recommended"] is True
    assert sum_act["guidance_tone"] == "success"


def test_farmer_mode_missing_sensor_data_handled_safely():
    inp_missing = _sample_inputs(salinity=None)
    res_missing = run_analysis(AnalysisRequest(**inp_missing))
    sum_en = build_farmer_summary(res_missing, inp_missing, {"name": "Demo", "origin": "synthetic_demonstration"}, lang="en")
    sum_ar = build_farmer_summary(res_missing, inp_missing, {"name": "Demo", "origin": "synthetic_demonstration"}, lang="ar")
    assert sum_en["salinity_level"] == "insufficient_evidence"
    assert sum_en["is_recommended"] is False
    assert sum_ar["salinity_level"] == "insufficient_evidence"
    assert sum_ar["is_recommended"] is False


def test_farmer_mode_bilingual_summary_reports():
    inputs = _sample_inputs()
    res = run_analysis(AnalysisRequest(**inputs))
    profile = {"name": "Demo Block", "origin": "synthetic_demonstration"}
    bundle = build_report(profile, res, inputs, lang="ar")
    f_ar = build_farmer_summary(res, inputs, profile, lang="ar")

    html_ar = render_farmer_summary_report(bundle, f_ar, "html", lang="ar").decode("utf-8")
    md_en = render_farmer_summary_report(bundle, build_farmer_summary(res, inputs, profile, lang="en"), "md", lang="en").decode("utf-8")
    assert 'dir="rtl"' in html_ar
    assert bundle.input_hash in md_en
    assert "not verified field savings" in md_en.lower()


def test_copilot_farmer_audience_offline_and_mocked_live_gemini():
    inputs = _sample_inputs()
    res = run_analysis(AnalysisRequest(**inputs))

    # Offline fallback in Farmer Mode (EN & AR)
    orig_key = os.environ.pop("OASISGUARD_GEMINI_API_KEY", None)
    orig_g = os.environ.pop("GEMINI_API_KEY", None)
    get_settings.cache_clear()
    try:
        settings = get_settings()
        off_en = run_copilot_chat(
            question="Can I safely use less water?",
            lang="en",
            analysis_inputs=inputs,
            analysis_result=res,
            settings=settings,
            audience="farmer",
        )
        assert off_en["mode_used"] == "offline_deterministic_fallback"
        assert off_en["audience"] == "farmer"
        assert "withheld" in off_en["reply"].lower()

        off_ar = run_copilot_chat(
            question="هل يمكنني تقليل كمية المياه بأمان؟",
            lang="ar",
            analysis_inputs=inputs,
            analysis_result=res,
            settings=settings,
            audience="farmer",
        )
        assert off_ar["audience"] == "farmer"
        assert "حجب" in off_ar["reply"]

        # Mocked live Gemini with Farmer audience
        os.environ["OASISGUARD_GEMINI_API_KEY"] = "TEST-KEY-FARMER"
        get_settings.cache_clear()
        live_settings = get_settings()

        def ok_handler(request: httpx.Request) -> httpx.Response:
            body_txt = request.content.decode("utf-8")
            assert "FARMER MODE" in body_txt
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": "Your palms need about 6,353 litres/day (demo estimate). Specialist review is required before reducing water."
                                    }
                                ]
                            }
                        }
                    ]
                },
            )

        with httpx.Client(transport=httpx.MockTransport(ok_handler)) as client:
            live_out = run_copilot_chat(
                question="How much water do my palms need?",
                lang="en",
                analysis_inputs=inputs,
                analysis_result=res,
                settings=live_settings,
                audience="farmer",
                http_client=client,
            )
        assert live_out["mode_used"] == "llm"
        assert live_out["audience"] == "farmer"
    finally:
        if orig_key is not None:
            os.environ["OASISGUARD_GEMINI_API_KEY"] = orig_key
        else:
            os.environ.pop("OASISGUARD_GEMINI_API_KEY", None)
        if orig_g is not None:
            os.environ["GEMINI_API_KEY"] = orig_g
        get_settings.cache_clear()


def test_backend_connection_failure_degrades_gracefully():
    session = MagicMock()
    session.get.side_effect = requests.ConnectionError("Backend offline")
    data, err = safe_api_get(session, "http://127.0.0.1:8000/api/v1", "/health", timeout=1.0, max_retries=1, backoff_s=0.01)
    assert data is None
    assert err is not None and "Backend offline" in err


def test_ask_copilot_navigation_callback_updates_radio_state_and_preserves_context():
    valid = ["home", "my_farm", "water_soil", "assistant", "reports"]
    state = {"nav_farmer": "home", "active_preset_idx": 1, "lang_select": "العربية"}

    assert navigate_workspace_page(state, "nav_farmer", "assistant", valid) is True
    assert state["nav_farmer"] == "assistant"
    # Selected scenario and language remain preserved
    assert state["active_preset_idx"] == 1
    assert state["lang_select"] == "العربية"
    # Invalid page target is rejected without mutating state
    assert navigate_workspace_page(state, "nav_farmer", "nonexistent", valid) is False
    assert state["nav_farmer"] == "assistant"


def test_app_py_has_no_undefined_names_and_uses_active_page():
    """Regression test preventing NameError such as undefined farmer_page/page in app.py."""
    import ast
    import builtins
    from pathlib import Path

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    source = app_path.read_text(encoding="utf-8")
    tree = ast.parse(source)

    defined = set(dir(builtins))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defined.add(node.name)
            if hasattr(node, "args"):
                for a in node.args.args + node.args.posonlyargs + node.args.kwonlyargs:
                    defined.add(a.arg)
                if node.args.vararg:
                    defined.add(node.args.vararg.arg)
                if node.args.kwarg:
                    defined.add(node.args.kwarg.arg)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                defined.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            defined.add(node.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            defined.add(node.name)
        elif isinstance(node, ast.arg):
            defined.add(node.arg)

    undefined = sorted(
        {
            (node.lineno, node.id)
            for node in ast.walk(tree)
            if isinstance(node, ast.Name)
            and isinstance(node.ctx, ast.Load)
            and node.id not in defined
        }
    )
    assert undefined == [], f"Undefined variables in app.py: {undefined}"
    assert "active_page=active_page" in source
    assert "active_page=farmer_page" not in source
    assert "active_page=page," not in source
