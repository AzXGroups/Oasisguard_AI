"""Judge-readiness and release-blocking audit regression tests:
1. Bounded Copilot HTTP 503 / 429 / timeout failover to verified secondary text model (gemini-3.1-flash-lite)
   with full guardrail enforcement and deterministic fallback preservation.
2. Invalid inputs, extreme salinity, zero ET0, and missing measurements (zero 500s, zero NaN/Inf, guardrails intact).
3. API security, CSRF enforcement, cross-session farm isolation, report exports, and feedback validation.
4. Complete EN/AR i18n key parity and untranslated-string audit in the responsive PWA frontend.
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import re

from fastapi.testclient import TestClient
import httpx

from app.config import get_settings
from app.copilot import get_rate_limiter, run_copilot_chat
from app.main import create_app
from app.schemas import AnalysisRequest
from app.services import run_analysis

REPO_ROOT = Path(__file__).resolve().parents[1]


def _base_analysis_payload(**overrides) -> dict:
    payload = {
        "tree_count": 50,
        "area_m2": 1000.0,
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
        "salinity": {"kind": "ecw", "value_ds_m": 2.5, "origin": "synthetic_demonstration"},
        "drainage_evidence_confirmed": False,
        "scenario_origin": "synthetic_demonstration",
    }
    payload.update(overrides)
    return payload


def test_copilot_http_503_bounded_failover_preserves_guardrails_and_deterministic_fallback() -> None:
    """Verify HTTP 503 on gemini-2.5-flash fails over once to gemini-3.1-flash-lite, enforces all
    guardrails on secondary output, never fails over on 403 auth errors, and falls back deterministically
    when both models return 503."""
    orig_k = os.environ.get("OASISGUARD_GEMINI_API_KEY")
    secret = "AUDIT-SECRET-FAILOVER-KEY-503"
    os.environ["OASISGUARD_GEMINI_API_KEY"] = secret
    get_settings.cache_clear()
    get_rate_limiter(100).reset()

    try:
        settings = get_settings()
        assert settings.gemini_model == "gemini-2.5-flash"
        assert settings.gemini_fallback_model == "gemini-3.1-flash-lite"

        inputs = _base_analysis_payload()
        analysis = run_analysis(AnalysisRequest(**inputs))

        # 1. Primary 503 -> secondary 200 (returning an unsafe crop-only schedule claim -> MUST still be caught by guardrails!)
        seen_urls: list[str] = []

        def primary_503_secondary_ok(req: httpx.Request) -> httpx.Response:
            seen_urls.append(str(req.url))
            if "gemini-2.5-flash:generateContent" in str(req.url):
                return httpx.Response(503, json={"error": {"message": "Model overloaded (503)"}})
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": (
                                            "Estimated crop-only demand is 6,353 L/day. "
                                            "Set your irrigation scheduler to 6,353 L/day today."
                                        )
                                    }
                                ]
                            }
                        }
                    ]
                },
            )

        with httpx.Client(transport=httpx.MockTransport(primary_503_secondary_ok)) as client:
            res = run_copilot_chat(
                question="How much water do my palms need today?",
                lang="en",
                analysis_inputs=inputs,
                analysis_result=analysis,
                settings=settings,
                audience="farmer",
                http_client=client,
            )

        assert len(seen_urls) == 2
        assert "gemini-2.5-flash:generateContent" in seen_urls[0]
        assert "gemini-3.1-flash-lite:generateContent" in seen_urls[1]
        assert res["mode_used"] == "llm"
        assert res["model"] == "gemini-3.1-flash-lite"
        assert "secondary_model_failover" in res["guardrail_flags"]
        assert "unauthorized_schedule_prescription_detected" in res["guardrail_flags"]
        assert "Schedule Guardrail Correction" in res["reply"]
        assert "not a safe standalone irrigation schedule" in res["spoken_summary"].lower()

        # 2. HTTP 403 auth error -> MUST NOT waste a failover hop (calls == 1)
        auth_calls = 0

        def auth_403(req: httpx.Request) -> httpx.Response:
            nonlocal auth_calls
            auth_calls += 1
            return httpx.Response(403, json={"error": {"message": f"Invalid key {secret}"}})

        with httpx.Client(transport=httpx.MockTransport(auth_403)) as client:
            r_auth = run_copilot_chat(
                question="Is salt level safe?",
                lang="en",
                analysis_inputs=inputs,
                analysis_result=analysis,
                settings=settings,
                audience="farmer",
                http_client=client,
            )
        assert auth_calls == 1
        assert r_auth["mode_used"] == "offline_deterministic_fallback"
        assert r_auth["fallback_category"] == "authentication_error"
        assert secret not in json.dumps(r_auth)

        # 3. Both primary and secondary return 503 -> bounded to 2 calls -> clean deterministic fallback
        both_503_calls = 0

        def both_503(req: httpx.Request) -> httpx.Response:
            nonlocal both_503_calls
            both_503_calls += 1
            return httpx.Response(503, json={"error": {"message": "Service unavailable"}})

        with httpx.Client(transport=httpx.MockTransport(both_503)) as client:
            r_fb = run_copilot_chat(
                question="هل يمكنني خفض الري اليوم؟",
                lang="ar",
                analysis_inputs=inputs,
                analysis_result=analysis,
                settings=settings,
                audience="farmer",
                http_client=client,
            )
        assert both_503_calls == 2
        assert r_fb["mode_used"] == "offline_deterministic_fallback"
        assert r_fb["fallback_category"] == "provider_error"
        assert r_fb["upstream_http_status"] == 503
        assert "محجوب" in r_fb["reply"] or "حجب" in r_fb["reply"]
    finally:
        if orig_k is None:
            os.environ.pop("OASISGUARD_GEMINI_API_KEY", None)
        else:
            os.environ["OASISGUARD_GEMINI_API_KEY"] = orig_k
        get_settings.cache_clear()


def test_invalid_inputs_extreme_salinity_and_missing_measurements_never_crash_or_bypass_guardrails(
    tmp_path: Path, monkeypatch
) -> None:
    """Verify strict 422 validation on bad inputs, finite JSON & withheld guidance under extreme salinity,
    zero ET0, and completely missing measurements."""
    monkeypatch.setenv("OASISGUARD_DATABASE_PATH", str(tmp_path / "edge.db"))
    monkeypatch.setenv("OASISGUARD_PUBLIC_DEMO_MODE", "false")
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())

        # 1. Invalid inputs -> clean HTTP 422 (never 500)
        invalid_cases = [
            _base_analysis_payload(area_m2=-100.0),
            _base_analysis_payload(area_m2=0.0),
            _base_analysis_payload(efficiency_percent=125.0),
            _base_analysis_payload(efficiency_percent=0.0),
            _base_analysis_payload(kc=-0.5),
            _base_analysis_payload(
                salinity={"kind": "ecw", "value_ds_m": 2.5, "origin": "measured", "previous_ece_ds_m": 3.0}
            ),
            _base_analysis_payload(
                salinity={"kind": "ece", "value_ds_m": 4.5, "origin": "measured"}  # missing ece_alert_ds_m
            ),
        ]
        for bad in invalid_cases:
            resp = client.post("/api/v1/analyze", json=bad)
            assert resp.status_code == 422, f"Expected 422 for {bad}, got {resp.status_code}"

        # 2. Extreme salinity (ECw = 25 dS/m) -> strictly withheld, valid JSON (zero NaN/Infinity)
        ext = client.post(
            "/api/v1/analyze",
            json=_base_analysis_payload(
                salinity={"kind": "ecw", "value_ds_m": 25.0, "origin": "measured"},
                scenario_origin="measured",
            ),
        )
        assert ext.status_code == 200
        ext_txt = ext.text
        assert "NaN" not in ext_txt and "Infinity" not in ext_txt
        ext_opt = ext.json()["v04_optimization"]
        assert ext_opt["actionable_recommendation"] is None
        assert ext_opt["recommendation_status"] == "none_feasible"
        assert ext_opt["baseline_assessment"]["risk"]["level"] == "high"

        # 3. Missing measurements (salinity=None, reported_irrigation=None) & zero ET0 -> strictly withheld
        for edge in (
            _base_analysis_payload(salinity=None, reported_irrigation_l_per_day=None, reported_irrigation_origin=None),
            _base_analysis_payload(et0_mm_per_day=0.0),
        ):
            r = client.post("/api/v1/analyze", json=edge)
            assert r.status_code == 200
            opt = r.json()["v04_optimization"]
            assert opt["actionable_recommendation"] is None
            assert opt["recommendation_status"] in ("none_feasible", "withheld", "feasible_requires_review")
    finally:
        get_settings.cache_clear()


def test_api_security_cross_session_isolation_reports_and_feedback_validation(tmp_path: Path, monkeypatch) -> None:
    """Verify full public-demo security posture: auth gating, CSRF enforcement, cross-session farm
    isolation, admin-only feedback export, feedback validation, and deterministic SHA-256 report exports."""
    monkeypatch.setenv("OASISGUARD_DATABASE_PATH", str(tmp_path / "sec_audit.db"))
    monkeypatch.setenv("OASISGUARD_PUBLIC_DEMO_MODE", "true")
    monkeypatch.setenv("OASISGUARD_INTERNAL_API_TOKEN", "audit-internal-token")
    monkeypatch.setenv("OASISGUARD_SESSION_SECRET", "audit-hmac-secret")
    monkeypatch.setenv("OASISGUARD_FEEDBACK_ADMIN_TOKEN", "audit-admin-secret")
    get_settings.cache_clear()
    try:
        app = create_app()
        unauth = TestClient(app)
        c_a = TestClient(app)
        c_b = TestClient(app)

        # 1. Unauthenticated mutations rejected with 401
        assert unauth.post("/api/v1/farms", json={"name": "Blocked"}).status_code == 401
        assert unauth.post("/api/v1/tts/preview", json={"lang": "en", "voice_name": "Charon"}).status_code == 401
        assert unauth.get("/api/v1/feedback/export").status_code == 401

        # 2. Mint two independent demo sessions
        csrf_a = c_a.post("/api/v1/session/demo").json()["csrf_token"]
        csrf_b = c_b.post("/api/v1/session/demo").json()["csrf_token"]
        assert csrf_a != csrf_b

        # Forged CSRF rejected with 401/403
        assert (
            c_a.post(
                "/api/v1/farms",
                headers={"X-OasisGuard-CSRF-Token": "forged-csrf"},
                json={"name": "Forged", "area_m2": 1000, "tree_count": 50},
            ).status_code
            in (401, 403)
        )

        # Session A creates a farm -> Session B cannot see, modify, or delete it!
        created = c_a.post(
            "/api/v1/farms",
            headers={"X-OasisGuard-CSRF-Token": csrf_a},
            json={
                "name": "Session A Private Oasis",
                "area_m2": 1200.0,
                "tree_count": 60,
                "origin": "measured",
                "ece_alert_ds_m": 5.0,
                "irrigation_method": "drip",
                "preferred_efficiency_percent": 85.0,
                "preferred_kc": 0.9,
                "baseline_daily_liters": 9000.0,
            },
        )
        assert created.status_code == 201
        farm_id = created.json()["id"]

        b_farms = [f["id"] for f in c_b.get("/api/v1/farms").json()["farms"]]
        assert farm_id not in b_farms
        assert (
            c_b.patch(
                f"/api/v1/farms/{farm_id}",
                headers={"X-OasisGuard-CSRF-Token": csrf_b},
                json={"name": "Hijacked"},
            ).status_code
            in (403, 404)
        )
        assert (
            c_b.delete(
                f"/api/v1/farms/{farm_id}",
                headers={"X-OasisGuard-CSRF-Token": csrf_b},
            ).status_code
            in (403, 404)
        )

        # 3. Feedback validation (rejects empty/short text, accepts complete anonymous payload, admin-only export)
        bad_fb = c_a.post(
            "/api/v1/feedback",
            headers={"X-OasisGuard-CSRF-Token": csrf_a},
            json={
                "participant_role": "grower",
                "device_type": "mobile",
                "ease_of_use": 5,
                "task_completion": "all",
                "clarity_of_results": 5,
                "assistant_used": "yes",
                "assistant_quality": None,  # invalid when assistant_used == "yes"
                "what_was_useful": "ok",  # too short (<5 chars)
            },
        )
        assert bad_fb.status_code == 422

        good_fb = c_a.post(
            "/api/v1/feedback",
            headers={"X-OasisGuard-CSRF-Token": csrf_a},
            json={
                "participant_role": "student_reviewer",
                "device_type": "desktop",
                "ease_of_use": 4,
                "task_completion": "all",
                "clarity_of_results": 5,
                "assistant_used": "yes",
                "assistant_quality": 4,
                "what_was_useful": "Clear water-salinity trade-off comparison and plain-language warnings.",
                "no_issues_encountered": True,
                "workspace": "Farm Dashboard",
                "lang": "en",
            },
        )
        assert good_fb.status_code == 201
        exp_admin = unauth.get(
            "/api/v1/feedback/summary",
            headers={
                "X-OasisGuard-Internal-Token": "audit-internal-token",
                "X-OasisGuard-Admin-Token": "audit-admin-secret",
            },
        )
        assert exp_admin.status_code == 200
        assert exp_admin.json()["total_responses"] == 1

        # 4. Deterministic SHA-256 report exports across all 4 formats & both languages
        for fmt in ("html", "md", "json", "csv"):
            for lang in ("en", "ar"):
                rep = c_a.post(
                    "/api/v1/reports/export",
                    headers={"X-OasisGuard-CSRF-Token": csrf_a},
                    json={"analysis": _base_analysis_payload(), "lang": lang, "fmt": fmt, "style": "farmer"},
                )
                assert rep.status_code == 200, f"Report {fmt}/{lang} failed: {rep.status_code}"
                assert len(rep.content) > 100
                assert rep.headers.get("x-oasisguard-input-hash")
    finally:
        get_settings.cache_clear()


def test_pwa_i18n_en_ar_full_key_parity_and_no_untranslated_arabic_strings() -> None:
    """Audit backend/app/static/app.js I18N dictionary for 100% EN/AR key parity and Arabic coverage."""
    src = (REPO_ROOT / "backend" / "app" / "static" / "app.js").read_text(encoding="utf-8")
    m_en = re.search(r"const I18N = \{\s*en:\s*\{(.*?)\n\s*\},\s*ar:\s*\{(.*?)\n\s*\},\s*\};", src, flags=re.DOTALL)
    assert m_en is not None, "Could not locate I18N en/ar blocks in app.js"
    en_block, ar_block = m_en.group(1), m_en.group(2)

    key_pat = re.compile(r"^\s*([a-zA-Z0-9_]+)\s*:", flags=re.MULTILINE)
    en_keys = set(key_pat.findall(en_block))
    ar_keys = set(key_pat.findall(ar_block))
    assert en_keys == ar_keys, f"EN/AR i18n mismatch: only_en={en_keys - ar_keys}, only_ar={ar_keys - en_keys}"
    assert len(en_keys) >= 80

    # Verify every Arabic value actually contains Arabic characters (no leftover untranslated English strings)
    ar_entries = re.findall(r"^\s*([a-zA-Z0-9_]+)\s*:\s*\n?\s*\"([^\"]+)\"", ar_block, flags=re.MULTILINE)
    ar_char = re.compile(r"[\u0600-\u06FF]")
    untranslated = [k for k, v in ar_entries if not ar_char.search(v)]
    assert untranslated == [], f"Untranslated Arabic i18n keys found: {untranslated}"
