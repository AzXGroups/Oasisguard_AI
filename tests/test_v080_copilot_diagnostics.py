"""Regression tests for Copilot structured sanitized diagnostic logging,
fallback categorization (quota/timeout/auth/provider/guardrail), zero secret/PII logging,
X-OasisGuard-Correlation-Id header, and direct fallback answers across both audience modes (EN & AR).
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from fastapi.testclient import TestClient
import httpx

from app.config import get_settings
from app.copilot import get_rate_limiter, run_copilot_chat
from app.main import create_app
from app.schemas import AnalysisRequest
from app.services import run_analysis


def _private_farm_inputs() -> dict:
    return {
        "area_m2": 1000.0,
        "tree_count": 50,
        "et0_mm_per_day": 6.0,
        "et0_origin": "measured",
        "kc": 0.9,
        "kc_origin": "measured",
        "efficiency_percent": 85.0,
        "effective_rain_mm_per_day": 0.0,
        "rain_origin": "measured",
        "reported_irrigation_l_per_day": 8000.0,
        "reported_irrigation_origin": "measured",
        "irrigation_method": "drip",
        "scenario_origin": "measured",
        "salinity": {"kind": "ecw", "value_ds_m": 2.5, "origin": "measured"},
    }


def _parse_copilot_logs(caplog) -> list[dict]:
    records = []
    for rec in caplog.records:
        if rec.name == "oasisguard.copilot":
            records.append(json.loads(rec.getMessage()))
    return records


def test_structured_diagnostic_logging_classifies_all_fallbacks_and_never_logs_secrets_or_private_data(caplog) -> None:
    orig_k = os.environ.get("OASISGUARD_GEMINI_API_KEY")
    secret = "SUPER-SECRET-GEMINI-KEY-777"
    os.environ["OASISGUARD_GEMINI_API_KEY"] = secret
    get_settings.cache_clear()
    get_rate_limiter(100).reset()

    try:
        settings = get_settings()
        inputs = _private_farm_inputs()
        analysis = run_analysis(AnalysisRequest(**inputs))
        private_farm_name = "Private Liwa Estate Block 9"
        private_q = "PRIVATE_QUERY_MARKER_991: Can I safely use less water?"

        caplog.set_level(logging.INFO, logger="oasisguard.copilot")

        scenarios = [
            # (name, handler, expected_mode, expected_category, expected_http)
            (
                "live_ok",
                lambda req: httpx.Response(
                    200,
                    json={"candidates": [{"content": {"parts": [{"text": "Withheld pending specialist review."}]}}]},
                ),
                "llm",
                None,
                200,
            ),
            (
                "quota_429",
                lambda req: httpx.Response(
                    429,
                    json={"error": {"message": "Quota exceeded RESOURCE_EXHAUSTED for free tier."}},
                ),
                "offline_deterministic_fallback",
                "quota_exceeded",
                429,
            ),
            (
                "timeout",
                lambda req: (_ for _ in ()).throw(httpx.ReadTimeout("deadline exceeded")),
                "offline_deterministic_fallback",
                "timeout",
                None,
            ),
            (
                "auth_403",
                lambda req: httpx.Response(
                    403,
                    json={"error": {"message": f"Invalid API key {secret}"}},
                ),
                "offline_deterministic_fallback",
                "authentication_error",
                403,
            ),
            (
                "provider_503",
                lambda req: httpx.Response(503, json={"error": {"message": "Upstream overloaded"}}),
                "offline_deterministic_fallback",
                "provider_error",
                503,
            ),
        ]

        for label, handler, exp_mode, exp_cat, exp_http in scenarios:
            caplog.clear()
            with httpx.Client(transport=httpx.MockTransport(handler)) as client:
                res = run_copilot_chat(
                    question=private_q,
                    lang="en",
                    analysis_inputs=inputs,
                    analysis_result=analysis,
                    settings=settings,
                    farm_profile={"name": private_farm_name, "origin": "measured"},
                    audience="expert",
                    http_client=client,
                )

            assert res["mode_used"] == exp_mode, label
            assert res["fallback_category"] == exp_cat, label
            assert res["upstream_http_status"] == exp_http, label
            assert isinstance(res["correlation_id"], str) and len(res["correlation_id"]) == 12
            assert isinstance(res["latency_ms"], float) and res["latency_ms"] >= 0.0

            logs = _parse_copilot_logs(caplog)
            assert len(logs) == 1, label
            entry = logs[0]
            assert entry["event"] == "copilot_turn"
            assert entry["correlation_id"] == res["correlation_id"]
            assert entry["mode_used"] == exp_mode
            assert entry["fallback_category"] == exp_cat
            assert entry["http_status"] == exp_http
            assert entry["source_kind"] == "private_farm"
            assert isinstance(entry["latency_ms"], (int, float))

            # STRICT PRIVACY & SECRET INVARIANT: zero keys, zero private farm names, zero user text in logs!
            raw_log_text = json.dumps(entry, ensure_ascii=False)
            assert secret not in raw_log_text
            assert private_farm_name not in raw_log_text
            assert "PRIVATE_QUERY_MARKER_991" not in raw_log_text

        # Guardrail rejection fallback category (e.g. empty after sanitizer)
        class _BlankProvider:
            name = "gemini"
            model = "gemini-2.5-flash"
            last_http_status = 200

            def generate(self, **kwargs) -> str:
                return "   "

        caplog.clear()
        rej = run_copilot_chat(
            question=private_q,
            lang="en",
            analysis_inputs=inputs,
            analysis_result=analysis,
            settings=settings,
            farm_profile={"name": private_farm_name, "origin": "measured"},
            audience="farmer",
            provider_override=_BlankProvider(),
        )
        assert rej["mode_used"] == "offline_deterministic_fallback"
        assert rej["fallback_category"] == "guardrail_rejection"
        assert "guardrail_rejection" in rej["guardrail_flags"]
        rej_logs = _parse_copilot_logs(caplog)
        assert len(rej_logs) == 1 and rej_logs[0]["fallback_category"] == "guardrail_rejection"
    finally:
        if orig_k is None:
            os.environ.pop("OASISGUARD_GEMINI_API_KEY", None)
        else:
            os.environ["OASISGUARD_GEMINI_API_KEY"] = orig_k
        get_settings.cache_clear()


def test_offline_fallback_directly_answers_all_core_questions_in_both_modes_en_and_ar() -> None:
    inputs = _private_farm_inputs()
    inputs["scenario_origin"] = "synthetic_demonstration"
    for k in ("et0_origin", "kc_origin", "rain_origin", "reported_irrigation_origin"):
        inputs[k] = "synthetic_demonstration"
    inputs["salinity"]["origin"] = "synthetic_demonstration"
    analysis = run_analysis(AnalysisRequest(**inputs))
    get_rate_limiter(100).reset()
    settings = get_settings()

    en_cases = [
        ("How much water do my date palms need today?", ("6,353", "excludes"), ("Crop-Only Water Demand", "6,353")),
        ("Is the salt level safe for my palms right now?", ("Low modeled risk", "not confirmed field safety"), ("Salinity & Strict EC Separation", "3.27")),
        ("Can I safely use less water on this farm?", ("Can you use less water", "withheld"), ("Conservation & Trade-Off Analysis", "withheld")),
        ("What is the most helpful measurement to check next?", ("most helpful measurement", "My Farm"), ("Measurement Intelligence", "Not Formal EVPI")),
    ]
    for q, farmer_tokens, expert_tokens in en_cases:
        f = run_copilot_chat(
            question=q, lang="en", analysis_inputs=inputs, analysis_result=analysis,
            settings=settings, offline_only=True, audience="farmer",
        )
        e = run_copilot_chat(
            question=q, lang="en", analysis_inputs=inputs, analysis_result=analysis,
            settings=settings, offline_only=True, audience="expert",
        )
        for tok in farmer_tokens:
            assert tok.lower() in f["reply"].lower(), (q, tok, f["reply"])
        for tok in expert_tokens:
            assert tok.lower() in e["reply"].lower(), (q, tok, e["reply"])

    ar_cases = [
        ("كم يحتاج النخيل من المياه اليوم؟", ("6,353", "يستثني مياه غسل الأملاح"), ("الاحتياج المائي للمحصول فقط", "6,353")),
        ("هل مستوى الملوحة آمن للنخيل حالياً؟", ("مخاطر نموذجية منخفضة", "سلامة ميدانية مؤكدة"), ("تحليل الملوحة وفصل القياسات", "3.27")),
        ("هل يمكنني تقليل كمية المياه بأمان في هذه المزرعة؟", ("هل يمكن تقليل المياه", "حجب"), ("فرص الترشيد والمقايضة", "محجوبة")),
        ("ما أهم فحص ميداني يجب أن أبدأ به؟", ("أهم فحص ميداني", "مزرعتي"), ("ذكاء القياس", "ليس حساب EVPI")),
    ]
    for q, farmer_tokens, expert_tokens in ar_cases:
        f = run_copilot_chat(
            question=q, lang="ar", analysis_inputs=inputs, analysis_result=analysis,
            settings=settings, offline_only=True, audience="farmer",
        )
        e = run_copilot_chat(
            question=q, lang="ar", analysis_inputs=inputs, analysis_result=analysis,
            settings=settings, offline_only=True, audience="expert",
        )
        for tok in farmer_tokens:
            assert tok in f["reply"], (q, tok, f["reply"])
        for tok in expert_tokens:
            assert tok in e["reply"], (q, tok, e["reply"])


def test_copilot_endpoint_exposes_correlation_id_header_and_fallback_metadata(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("OASISGUARD_DATABASE_PATH", str(tmp_path / "diag.db"))
    monkeypatch.setenv("OASISGUARD_PUBLIC_DEMO_MODE", "false")
    monkeypatch.delenv("OASISGUARD_GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    get_settings.cache_clear()
    get_rate_limiter(100).reset()
    try:
        app = create_app()
        client = TestClient(app)
        resp = client.post(
            "/api/v1/copilot/chat",
            json={
                "question": "Can I safely use less water on this farm?",
                "lang": "en",
                "audience": "expert",
                "analysis": _private_farm_inputs(),
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        cid = body["correlation_id"]
        assert resp.headers.get("x-oasisguard-correlation-id") == cid
        assert body["mode_used"] == "offline_deterministic_fallback"
        assert body["fallback_category"] == "authentication_error"
        assert isinstance(body["latency_ms"], (int, float))
    finally:
        get_settings.cache_clear()
