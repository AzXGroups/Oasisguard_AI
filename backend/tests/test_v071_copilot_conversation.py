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
from oasisguard.ui_helpers import (
    build_dashboard_context,
    compute_copilot_context_fingerprint,
    sync_copilot_context,
)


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

        # 2. Ordinary informational question -> answered directly WITHOUT appending unnecessary specialist warning
        def info_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "Your palms need about 6,353 litres/day based on demo inputs."}]}}]},
            )

        with httpx.Client(transport=httpx.MockTransport(info_handler)) as client:
            res_info = run_copilot_chat(
                question="How much water do my palms need?",
                lang="en",
                analysis_inputs=self.inputs,
                analysis_result=self.analysis,
                settings=live_settings,
                audience="farmer",
                http_client=client,
            )
        self.assertNotIn("review_caveat_appended", res_info["guardrail_flags"])
        self.assertNotIn("specialist", res_info["reply"].lower())

        # 3. Advisory/schedule-change question omitting review caveat -> guardrail STILL enforces withheld recommendation
        def agri_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "You could look at around 7,521 litres/day based on demo inputs."}]}}]},
            )

        with httpx.Client(transport=httpx.MockTransport(agri_handler)) as client:
            res_agri = run_copilot_chat(
                question="Hi, can I safely reduce irrigation water?",
                lang="en",
                analysis_inputs=self.inputs,
                analysis_result=self.analysis,
                settings=live_settings,
                audience="farmer",
                http_client=client,
            )
        self.assertIn("review_caveat_appended", res_agri["guardrail_flags"])
        self.assertIn("specialist", res_agri["reply"].lower())
        self.assertIn("withheld", res_agri["reply"].lower())
        self.assertNotIn("recommendation_status=", res_agri["reply"])
        self.assertNotIn("Guardrail Reminder", res_agri["reply"])
        self.assertNotIn("feasible_requires_review", res_agri["reply"])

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
        self.assertIn("Start with a clear direct answer", prompt_farmer)
        self.assertIn("NEVER describe synthetic demonstration inputs as actual measured field data", prompt_farmer)
        self.assertIn("EXPERT MODE", prompt_expert)
        self.assertIn("Start with a direct technical answer", prompt_expert)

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

    def test_workspace_adaptive_comparison_and_why_is_this_red_and_missing_data(self) -> None:
        # 1. High-salinity scenario (red indicator): "Why is this red?" in EN & AR
        high_sal = _sample_inputs()
        high_sal["salinity"] = {"kind": "ecw", "value_ds_m": 10.0, "origin": "synthetic_demonstration"}
        high_res = run_analysis(AnalysisRequest(**high_sal))
        dash_high = build_dashboard_context(
            workspace="Farm Dashboard",
            active_page="assistant",
            source_mode="synthetic",
            active_scenario="High salinity",
            salinity_level="high",
            salinity_label="High Risk",
            salinity_reading=high_res.get("salinity"),
        )
        red_en = run_copilot_chat(
            question="Why is this red?",
            lang="en",
            analysis_inputs=high_sal,
            analysis_result=high_res,
            settings=self.settings,
            farm_profile={"name": "High salinity", "origin": "synthetic_demonstration"},
            dashboard_context=dash_high,
            audience="farmer",
        )
        self.assertIn("red", red_en["reply"].lower())
        self.assertIn("withheld", red_en["reply"].lower())
        self.assertNotIn("feasible_requires_review", red_en["reply"])
        self.assertNotIn("ECe_ss", red_en["reply"])

        red_ar = run_copilot_chat(
            question="لماذا هذا أحمر؟",
            lang="ar",
            analysis_inputs=high_sal,
            analysis_result=high_res,
            settings=self.settings,
            farm_profile={"name": "ملوحة مرتفعة", "origin": "synthetic_demonstration"},
            dashboard_context=dash_high,
            audience="farmer",
        )
        self.assertIn("الأحمر", red_ar["reply"])
        self.assertIn("حجب", red_ar["reply"])

        # 2. Missing salinity data (gray indicator) -> specific next steps, NOT repetitive specialist referral
        missing_sal = _sample_inputs()
        missing_sal.pop("salinity")
        miss_res = run_analysis(AnalysisRequest(**missing_sal))
        miss_out = run_copilot_chat(
            question="Why is this warning shown?",
            lang="en",
            analysis_inputs=missing_sal,
            analysis_result=miss_res,
            settings=self.settings,
            farm_profile={"name": "No Sensor Farm", "origin": "measured"},
            audience="farmer",
        )
        self.assertIn("missing", miss_out["reply"].lower())
        self.assertIn("drainage", miss_out["reply"].lower())
        self.assertIn("soil salinity", miss_out["reply"].lower())
        self.assertNotIn("specialist", miss_out["reply"].lower())

        # Missing salinity advisory question also gives concrete data next steps and keeps recommendation withheld
        miss_adv = run_copilot_chat(
            question="Can I reduce irrigation water?",
            lang="en",
            analysis_inputs=missing_sal,
            analysis_result=miss_res,
            settings=self.settings,
            farm_profile={"name": "No Sensor Farm", "origin": "measured"},
            audience="farmer",
        )
        self.assertIn("withheld", miss_adv["reply"].lower())
        self.assertIn("drainage", miss_adv["reply"].lower())
        self.assertNotIn("specialist", miss_adv["reply"].lower())

        # 3. Identical question in Farm Dashboard vs Advanced Analytics produces distinct audience prompts & styles
        question = "How much water do my palms need and what do these results mean?"
        out_farmer = run_copilot_chat(
            question=question,
            lang="en",
            analysis_inputs=self.inputs,
            analysis_result=self.analysis,
            settings=self.settings,
            farm_profile={"name": "Normal conditions", "origin": "synthetic_demonstration"},
            audience="farmer",
        )
        out_expert = run_copilot_chat(
            question=question,
            lang="en",
            analysis_inputs=self.inputs,
            analysis_result=self.analysis,
            settings=self.settings,
            farm_profile={"name": "Normal conditions", "origin": "synthetic_demonstration"},
            audience="expert",
        )
        self.assertNotEqual(out_farmer["reply"], out_expert["reply"])
        self.assertNotIn("FAO-56", out_farmer["reply"])
        self.assertIn("FAO-56", out_expert["reply"])

        # 4. Guardrail caveats in BOTH modes use natural language without raw internal status/flag identifiers
        ctx = build_grounded_context(self.inputs, self.analysis)
        f_guarded, f_flags = apply_response_guardrails(
            "Your palms need about 6,353 litres/day.",
            ctx,
            lang="en",
            intent="agricultural",
            audience="farmer",
        )
        self.assertIn("review_caveat_appended", f_flags)
        self.assertNotIn("recommendation_status=", f_guarded)
        self.assertNotIn("feasible_requires_review", f_guarded)
        self.assertNotIn("Guardrail Reminder", f_guarded)
        self.assertIn("specialist", f_guarded.lower())

        e_guarded, e_flags = apply_response_guardrails(
            "Crop demand is 6,353 L/day.",
            ctx,
            lang="en",
            intent="agricultural",
            audience="expert",
        )
        self.assertIn("review_caveat_appended", e_flags)
        self.assertNotIn("recommendation_status=", e_guarded)
        self.assertNotIn("feasible_requires_review", e_guarded)
        self.assertNotIn("Guardrail Reminder", e_guarded)
        self.assertIn("agronomist", e_guarded.lower())

        # 5. Conditional alternative explanation includes modeled water-saving potential & why confirmation is needed
        self.assertIn("modeled", out_farmer["reply"].lower())
        self.assertIn("%", out_farmer["reply"])
        self.assertIn("confirm", out_farmer["reply"].lower())

    def test_stale_context_prevention_clears_history_on_scenario_farm_or_language_switch(self) -> None:
        state: dict = {}
        fp_normal_en = compute_copilot_context_fingerprint(
            workspace="Farm Dashboard",
            source_mode="synthetic",
            state_tag="preset_0",
            lang="en",
            analysis_payload=self.inputs,
            weather_provenance="synthetic_demonstration",
        )
        # Initial setup -> no reset
        self.assertFalse(sync_copilot_context(state, "msgs", "fp", fp_normal_en))
        state["msgs"].append({"role": "user", "content": "How much water for this farm?"})

        # Same context -> history preserved
        self.assertFalse(sync_copilot_context(state, "msgs", "fp", fp_normal_en))
        self.assertEqual(len(state["msgs"]), 1)

        # Scenario switch (Normal -> High salinity) -> stale history cleared
        high_inputs = dict(self.inputs)
        high_inputs["salinity"] = {"kind": "ecw", "value_ds_m": 10.0, "origin": "synthetic_demonstration"}
        fp_high_en = compute_copilot_context_fingerprint(
            workspace="Farm Dashboard",
            source_mode="synthetic",
            state_tag="preset_2",
            lang="en",
            analysis_payload=high_inputs,
            weather_provenance="synthetic_demonstration",
        )
        self.assertTrue(sync_copilot_context(state, "msgs", "fp", fp_high_en))
        self.assertEqual(state["msgs"], [])

        # Language switch (en -> ar) -> stale history cleared
        state["msgs"].append({"role": "user", "content": "Why is this red?"})
        fp_high_ar = compute_copilot_context_fingerprint(
            workspace="Farm Dashboard",
            source_mode="synthetic",
            state_tag="preset_2",
            lang="ar",
            analysis_payload=high_inputs,
            weather_provenance="synthetic_demonstration",
        )
        self.assertTrue(sync_copilot_context(state, "msgs", "fp", fp_high_ar))
        self.assertEqual(state["msgs"], [])


if __name__ == "__main__":
    unittest.main()
