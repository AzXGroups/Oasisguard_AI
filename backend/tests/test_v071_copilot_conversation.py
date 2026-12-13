"""Regression tests for OasisGuard Copilot natural conversational handling and guardrails."""

from __future__ import annotations

import os
import unittest

import httpx

from app.config import get_settings
from app.copilot import (
    apply_response_guardrails,
    build_grounded_context,
    build_system_prompt,
    classify_conversational_intent,
    get_rate_limiter,
    run_copilot_chat,
)
from app.schemas import AnalysisRequest
from app.services import run_analysis


def _sample_inputs() -> dict:
    return {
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


class CopilotConversationalTests(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_key = os.environ.pop("OASISGUARD_GEMINI_API_KEY", None)
        self._orig_g = os.environ.pop("GEMINI_API_KEY", None)
        get_settings.cache_clear()
        get_rate_limiter(50).reset()
        self.inputs = _sample_inputs()
        self.analysis = run_analysis(AnalysisRequest(**self.inputs))
        self.settings = get_settings()

    def tearDown(self) -> None:
        if self._orig_key is not None:
            os.environ["OASISGUARD_GEMINI_API_KEY"] = self._orig_key
        else:
            os.environ.pop("OASISGUARD_GEMINI_API_KEY", None)
        if self._orig_g is not None:
            os.environ["GEMINI_API_KEY"] = self._orig_g
        get_settings.cache_clear()
        get_rate_limiter(20).reset()

    def test_intent_classification_distinguishes_casual_from_agricultural(self) -> None:
        for msg in ("hello", "Hi!", "hey there", "مرحباً", "السلام عليكم"):
            self.assertEqual(classify_conversational_intent(msg), "greeting", msg)

        self.assertEqual(classify_conversational_intent("Who are you?"), "identity")
        self.assertEqual(classify_conversational_intent("من أنت؟"), "identity")
        self.assertEqual(classify_conversational_intent("Thank you!"), "thanks")
        self.assertEqual(classify_conversational_intent("شكراً لك"), "thanks")
        self.assertEqual(classify_conversational_intent("Goodbye"), "farewell")
        self.assertEqual(classify_conversational_intent("مع السلامة"), "farewell")
        self.assertEqual(classify_conversational_intent("Tell me a joke"), "off_topic")
        self.assertEqual(classify_conversational_intent("اكتب لي نكتة"), "off_topic")

        # Mixed greeting + agricultural query MUST stay agricultural
        self.assertEqual(
            classify_conversational_intent("Hi, how much water do my palms need today?"),
            "agricultural",
        )
        # Short follow-up with history
        hist = [{"role": "user", "content": "Why is salinity risk important?"}]
        self.assertEqual(classify_conversational_intent("Why?", history=hist), "follow_up")
        self.assertEqual(classify_conversational_intent("اشرح أكثر", history=hist), "follow_up")

    def test_offline_fallback_handles_greetings_intro_thanks_farewells_and_offtopic_naturally(self) -> None:
        # English & Arabic greetings in Farm Dashboard: friendly, no FAO-56 / guardrail dump
        for msg, lang in (("hello", "en"), ("hey", "en"), ("مرحباً", "ar"), ("السلام عليكم", "ar")):
            out = run_copilot_chat(
                question=msg,
                lang=lang,
                analysis_inputs=self.inputs,
                analysis_result=self.analysis,
                settings=self.settings,
                audience="farmer",
            )
            self.assertEqual(out["mode_used"], "offline_deterministic_fallback")
            self.assertIn("OasisGuard", out["reply"])
            self.assertNotIn("FAO-56", out["reply"])
            self.assertNotIn("ECe_ss", out["reply"])
            self.assertEqual(out["guardrail_flags"], [])

        # Introduction
        intro_en = run_copilot_chat(
            question="Who are you?",
            lang="en",
            analysis_inputs=self.inputs,
            analysis_result=self.analysis,
            settings=self.settings,
            audience="farmer",
        )
        self.assertIn("OasisGuard Copilot", intro_en["reply"])
        self.assertNotIn("FAO-29", intro_en["reply"])

        # Thanks & farewell
        thx_ar = run_copilot_chat(
            question="شكراً جزيلاً",
            lang="ar",
            analysis_inputs=self.inputs,
            analysis_result=self.analysis,
            settings=self.settings,
            audience="farmer",
        )
        self.assertIn("الرحب", thx_ar["reply"])
        self.assertNotIn("FAO-56", thx_ar["reply"])

        bye_en = run_copilot_chat(
            question="Goodbye!",
            lang="en",
            analysis_inputs=self.inputs,
            analysis_result=self.analysis,
            settings=self.settings,
            audience="expert",
        )
        self.assertIn("Goodbye", bye_en["reply"])
        self.assertNotIn("FAO-56", bye_en["reply"])

        # Off-topic polite redirect
        off_en = run_copilot_chat(
            question="Tell me a joke about football",
            lang="en",
            analysis_inputs=self.inputs,
            analysis_result=self.analysis,
            settings=self.settings,
            audience="farmer",
        )
        self.assertIn("OasisGuard", off_en["reply"])
        self.assertIn("date palm", off_en["reply"].lower())

    def test_live_llm_greeting_skips_unnecessary_disclaimer_but_agricultural_keeps_guardrails(self) -> None:
        os.environ["OASISGUARD_GEMINI_API_KEY"] = "FAKE-CONV-KEY-123"
        get_settings.cache_clear()
        live_settings = get_settings()

        # 1. Live greeting -> no review_caveat_appended
        def greet_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "Hello! How can I help with your date palm farm today?"}]}}]},
            )

        with httpx.Client(transport=httpx.MockTransport(greet_handler)) as client:
            res_greet = run_copilot_chat(
                question="Hi!",
                lang="en",
                analysis_inputs=self.inputs,
                analysis_result=self.analysis,
                settings=live_settings,
                audience="farmer",
                http_client=client,
            )
        self.assertEqual(res_greet["mode_used"], "llm")
        self.assertNotIn("review_caveat_appended", res_greet["guardrail_flags"])
        self.assertNotIn("Guardrail Reminder", res_greet["reply"])

        # 2. Live agricultural answer omitting review caveat -> guardrail STILL enforces caveat
        def agri_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "Your palms need about 6,353 litres/day based on demo inputs."}]}}]},
            )

        with httpx.Client(transport=httpx.MockTransport(agri_handler)) as client:
            res_agri = run_copilot_chat(
                question="Hi, how much water do my palms need?",
                lang="en",
                analysis_inputs=self.inputs,
                analysis_result=self.analysis,
                settings=live_settings,
                audience="farmer",
                http_client=client,
            )
        self.assertIn("review_caveat_appended", res_agri["guardrail_flags"])
        self.assertIn("Guardrail Reminder", res_agri["reply"])

        # 3. Casual follow-up preserves conversation history in offline fallback
        hist = [
            {"role": "user", "content": "Explain salinity risk for my farm"},
            {"role": "assistant", "content": "Salinity risk is currently screened from ECw."},
        ]
        follow = run_copilot_chat(
            question="Explain more",
            lang="en",
            analysis_inputs=self.inputs,
            analysis_result=self.analysis,
            settings=self.settings,
            history=hist,
            offline_only=True,
            audience="expert",
        )
        self.assertIn("Salinity", follow["reply"])

    def test_system_prompt_enforces_direct_answers_and_synthetic_data_honesty(self) -> None:
        ctx = build_grounded_context(self.inputs, self.analysis)
        prompt_farmer = build_system_prompt("en", ctx, audience="farmer")
        prompt_expert = build_system_prompt("en", ctx, audience="expert")

        self.assertIn("FARMER MODE", prompt_farmer)
        self.assertIn("Lead with a direct", prompt_farmer)
        self.assertIn("NEVER describe synthetic demonstration inputs as actual measured field data", prompt_farmer)
        self.assertIn("EXPERT MODE", prompt_expert)
        self.assertIn("Lead with a direct answer", prompt_expert)

        # Even on casual intent, secret scrubbing & banned overclaim checks still run
        guarded, flags = apply_response_guardrails(
            "Hello! You have verified water savings with key MYSECRET",
            ctx,
            lang="en",
            secret_to_scrub="MYSECRET",
            intent="greeting",
        )
        self.assertIn("secret_scrubbed", flags)
        self.assertIn("banned_overclaim_detected", flags)
        self.assertNotIn("MYSECRET", guarded)


if __name__ == "__main__":
    unittest.main()
