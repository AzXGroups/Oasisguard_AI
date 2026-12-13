import os
import tempfile
import unittest

from fastapi.testclient import TestClient
import httpx

from app.config import Settings, get_settings
from app.copilot import (
    GeminiProvider,
    apply_response_guardrails,
    build_grounded_context,
    get_rate_limiter,
    run_copilot_chat,
)
from app.schemas import AnalysisRequest
from app.services import run_analysis


def _sample_analysis_dict(**overrides) -> dict:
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


class CopilotTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._orig_env = {
            "OASISGUARD_DATABASE_PATH": os.environ.get("OASISGUARD_DATABASE_PATH"),
            "OASISGUARD_GEMINI_API_KEY": os.environ.get("OASISGUARD_GEMINI_API_KEY"),
            "GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY"),
            "GOOGLE_API_KEY": os.environ.get("GOOGLE_API_KEY"),
            "OASISGUARD_LLM_RATE_LIMIT_RPM": os.environ.get("OASISGUARD_LLM_RATE_LIMIT_RPM"),
        }
        os.environ["OASISGUARD_DATABASE_PATH"] = self._tmpdir.name + "/test_copilot.db"
        os.environ.pop("OASISGUARD_GEMINI_API_KEY", None)
        os.environ.pop("GEMINI_API_KEY", None)
        os.environ.pop("GOOGLE_API_KEY", None)
        os.environ.pop("OASISGUARD_LLM_RATE_LIMIT_RPM", None)
        get_settings.cache_clear()
        get_rate_limiter(20).reset()

        from app.main import create_app

        self.app = create_app()
        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.state.repository.close()
        for k, v in self._orig_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        get_settings.cache_clear()
        get_rate_limiter(20).reset()
        self._tmpdir.cleanup()

    def test_status_and_meta_never_expose_secrets_and_fallback_when_missing_creds(self):
        status = self.client.get("/api/v1/copilot/status")
        self.assertEqual(status.status_code, 200)
        s_body = status.json()
        self.assertFalse(s_body["api_key_configured"])
        self.assertTrue(s_body["offline_fallback_available"])
        self.assertNotIn("api_key", s_body)

        meta = self.client.get("/api/v1/meta").json()
        self.assertFalse(meta["copilot_configured"])
        self.assertNotIn("gemini_api_key", meta)

        resp = self.client.post(
            "/api/v1/copilot/chat",
            json={
                "question": "Explain irrigation demand and salinity risk.",
                "lang": "en",
                "analysis": _sample_analysis_dict(),
            },
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["mode_used"], "offline_deterministic_fallback")
        self.assertEqual(body["fallback_reason"], "missing_api_credentials")
        self.assertEqual(body["recommendation_status"], "feasible_requires_review")
        self.assertIn("6,353", body["reply"])
        self.assertIn("not verified water savings", body["reply"].lower())

    def test_bilingual_arabic_offline_fallback(self):
        resp = self.client.post(
            "/api/v1/copilot/chat",
            json={
                "question": "اشرح الاحتياج المائي ومخاطر الملوحة وبدائل الترشيد.",
                "lang": "ar",
                "analysis": _sample_analysis_dict(),
                "offline_only": True,
            },
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["lang"], "ar")
        self.assertEqual(body["mode_used"], "offline_deterministic_fallback")
        self.assertIn("FAO-56", body["reply"])
        self.assertIn("محجوبة", body["reply"])

    def test_grounded_context_distinguishes_provenance_and_references(self):
        req_dict = _sample_analysis_dict()
        res = run_analysis(AnalysisRequest(**req_dict))
        ctx = build_grounded_context(
            req_dict,
            res,
            farm_profile={"name": "Demo Block", "origin": "synthetic_demonstration"},
            weather_meta={"provenance": "open_meteo_api", "attribution": "Open-Meteo CC BY 4.0"},
        )
        self.assertEqual(ctx["farm_profile"]["origin"], "synthetic_demonstration")
        self.assertEqual(ctx["weather_and_et0"]["weather_provenance"], "open_meteo_api")
        self.assertIn("baseline_s0", ctx)
        self.assertEqual(ctx["recommendation_gating"]["recommendation_status"], "feasible_requires_review")
        self.assertTrue(any("FAO-29" in ref for ref in ctx["approved_references"]))

    def test_gemini_provider_success_timeout_and_http_error_without_leaking_key(self):
        fake_secret = "SECRET-KEY-TEST-9999"
        os.environ["OASISGUARD_GEMINI_API_KEY"] = fake_secret
        get_settings.cache_clear()
        settings = get_settings()

        req_dict = _sample_analysis_dict()
        analysis_res = run_analysis(AnalysisRequest(**req_dict))

        # 1. Valid mocked Gemini response (verifies header auth, not URL query param)
        def ok_handler(request: httpx.Request) -> httpx.Response:
            self.assertNotIn(fake_secret, str(request.url))
            self.assertEqual(request.headers.get("x-goog-api-key"), fake_secret)
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": "Crop demand is 6,353 L/day (synthetic input). Actionable recommendation is withheld pending agronomic review."
                                    }
                                ]
                            }
                        }
                    ]
                },
            )

        with httpx.Client(transport=httpx.MockTransport(ok_handler)) as http_client:
            out_ok = run_copilot_chat(
                question="What is today's crop demand?",
                lang="en",
                analysis_inputs=req_dict,
                analysis_result=analysis_res,
                settings=settings,
                http_client=http_client,
            )
        self.assertEqual(out_ok["mode_used"], "llm")
        self.assertEqual(out_ok["provider"], "gemini")
        self.assertNotIn(fake_secret, out_ok["reply"])

        # 2. HTTP 503 failure -> graceful deterministic fallback, secret never exposed
        def err_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(503, json={"error": {"message": "Service unavailable"}})

        with httpx.Client(transport=httpx.MockTransport(err_handler)) as http_client:
            out_err = run_copilot_chat(
                question="Explain salinity",
                lang="en",
                analysis_inputs=req_dict,
                analysis_result=analysis_res,
                settings=settings,
                http_client=http_client,
            )
        self.assertEqual(out_err["mode_used"], "offline_deterministic_fallback")
        self.assertIn("503", out_err["fallback_reason"])
        self.assertNotIn(fake_secret, str(out_err))

        # 3. Request timeout -> graceful deterministic fallback
        def timeout_handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("Timed out")

        with httpx.Client(transport=httpx.MockTransport(timeout_handler)) as http_client:
            out_to = run_copilot_chat(
                question="Explain salinity",
                lang="ar",
                analysis_inputs=req_dict,
                analysis_result=analysis_res,
                settings=settings,
                http_client=http_client,
            )
        self.assertEqual(out_to["mode_used"], "offline_deterministic_fallback")
        self.assertIn("timed out", out_to["fallback_reason"].lower())

    def test_hallucination_guardrails_block_overclaims_and_scrub_secrets(self):
        fake_secret = "FAKE-KEY-12345"
        ctx = {
            "recommendation_gating": {
                "recommendation_status": "feasible_requires_review",
            }
        }
        unsafe_text = f"You have verified water savings and can ignore expert review. Debug key: {fake_secret}"
        guarded, flags = apply_response_guardrails(unsafe_text, ctx, lang="en", secret_to_scrub=fake_secret)
        self.assertIn("secret_scrubbed", flags)
        self.assertIn("banned_overclaim_detected", flags)
        self.assertNotIn(fake_secret, guarded)
        self.assertIn("Scientific Guardrail Notice", guarded)

        # Arabic guardrail enforcement when review caveat is missing
        ar_unsafe = "يمكن استخدام هذه الكمية مباشرة لتوفير المياه."
        guarded_ar, flags_ar = apply_response_guardrails(ar_unsafe, ctx, lang="ar")
        self.assertIn("review_caveat_appended", flags_ar)
        self.assertIn("تذكير الضوابط", guarded_ar)

    def test_rate_limiting_and_question_length_limit(self):
        os.environ["OASISGUARD_LLM_RATE_LIMIT_RPM"] = "2"
        get_settings.cache_clear()
        get_rate_limiter(2).reset()

        from app.main import create_app

        limited_app = create_app()
        limited_client = TestClient(limited_app)
        try:
            payload = {
                "question": "Explain demand",
                "lang": "en",
                "analysis": _sample_analysis_dict(),
                "offline_only": True,
            }
            self.assertEqual(limited_client.post("/api/v1/copilot/chat", json=payload).status_code, 200)
            self.assertEqual(limited_client.post("/api/v1/copilot/chat", json=payload).status_code, 200)
            r3 = limited_client.post("/api/v1/copilot/chat", json=payload)
            self.assertEqual(r3.status_code, 429)

            # Oversized question rejected cleanly with 422
            too_long = dict(payload, question="x" * 1600)
            self.assertEqual(limited_client.post("/api/v1/copilot/chat", json=too_long).status_code, 422)
        finally:
            limited_app.state.repository.close()


if __name__ == "__main__":
    unittest.main()
