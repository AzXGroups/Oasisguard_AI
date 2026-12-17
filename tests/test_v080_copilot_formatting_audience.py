"""Regression tests for Gemini assistant formatting, audience adaptation,
modeled-safety honesty, and separate concise spoken summary generation (EN & AR).
"""

from __future__ import annotations

import os
import re

import httpx

from app.config import get_settings
from app.copilot import (
    apply_response_guardrails,
    build_grounded_context,
    build_system_prompt,
    get_rate_limiter,
    run_copilot_chat,
)
from app.schemas import AnalysisRequest
from app.services import run_analysis
from oasisguard.voice_accessibility import (
    expand_scientific_text_for_speech,
    normalize_latex_and_markdown_text,
)


def _demo_inputs() -> dict:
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


def _has_raw_latex(text: str) -> bool:
    return bool(
        re.search(
            r"\$\$|\\\[|\\\]|\\\(|\\\)|\\frac|\\times|\\cdot|\\text\{|\\mathrm\{|\\leq|\\geq|\\approx",
            text,
        )
    )


def test_latex_and_markdown_sanitizer_eliminates_raw_latex() -> None:
    raw = (
        "$$ET_c = K_c \\times ET_0 = 0.9 \\times 6.0 = 5.4\\ \\text{mm/day}$$\n"
        "Using \\(I_g = \\frac{I_n}{E_a \\times (1 - LR)}\\) gives \\(\\text{EC}_e \\le 4.0\\ \\text{dS/m}\\) "
        "and volume $2,920\\ m^3$/year."
    )
    cleaned = normalize_latex_and_markdown_text(raw)
    assert not _has_raw_latex(cleaned), cleaned
    assert "ETc = Kc × ET₀" in cleaned
    assert "≤ 4.0 dS/m" in cleaned
    assert "(In) / (Ea × (1 - LR))" in cleaned
    assert "m³" in cleaned


def test_bilingual_audience_adaptation_farmer_vs_expert_en_and_ar() -> None:
    inputs = _demo_inputs()
    analysis = run_analysis(AnalysisRequest(**inputs))
    ctx = build_grounded_context(inputs, analysis)

    # Verify system prompt rules for both audiences and languages
    for lang in ("en", "ar"):
        p_farmer = build_system_prompt(lang, ctx, audience="farmer")
        p_expert = build_system_prompt(lang, ctx, audience="expert")
        assert "NEVER use raw LaTeX" in p_farmer
        assert "NEVER describe modeled low salinity risk as confirmed field safety" in p_farmer
        assert "FORMAT EQUATIONS IN CLEAN READABLE UNICODE ONLY" in p_expert
        assert "NEVER use raw LaTeX" in p_expert
        assert "NEVER describe modeled low salinity risk as confirmed field safety" in p_expert

    get_rate_limiter(100).reset()
    settings = get_settings()

    # Offline deterministic parity across all 4 (lang x audience) modes
    for lang in ("en", "ar"):
        q = (
            "هل مستوى الملوحة آمن للنخيل اليوم وما الاحتياج المائي؟"
            if lang == "ar"
            else "Is the salt level safe for my palms today and how much water do they need?"
        )
        farmer = run_copilot_chat(
            question=q,
            lang=lang,
            analysis_inputs=inputs,
            analysis_result=analysis,
            settings=settings,
            offline_only=True,
            audience="farmer",
        )
        expert = run_copilot_chat(
            question=q,
            lang=lang,
            analysis_inputs=inputs,
            analysis_result=analysis,
            settings=settings,
            offline_only=True,
            audience="expert",
        )

        # Zero raw LaTeX in any mode
        assert not _has_raw_latex(farmer["reply"])
        assert not _has_raw_latex(expert["reply"])

        # Farmer mode: concise, plain language, no technical abbreviations, honest about modeled low risk
        assert "ECe_ss" not in farmer["reply"]
        assert "FAO-56" not in farmer["reply"]
        assert "6,353" in farmer["reply"]
        if lang == "en":
            assert "not confirmed field safety" in farmer["reply"].lower()
            assert "modeled" in farmer["reply"].lower()
        else:
            assert "ليست سلامة ميدانية مؤكدة" in farmer["reply"] or "وليس سلامة ميدانية مؤكدة" in farmer["reply"]

        # Expert mode: preserves clean Unicode equations, units, and references
        assert "ETc = Kc × ET₀" in expert["reply"]
        assert "FAO-56" in expert["reply"]
        assert "FAO-29" in expert["reply"]
        assert "dS/m" in expert["reply"]
        if lang == "en":
            assert "not confirmed field safety" in expert["reply"].lower()
        else:
            assert "ليس سلامة ميدانية مؤكدة" in expert["reply"]

        # Separate spoken summary present, concise, accurate, abbreviations expanded, warnings preserved
        for out in (farmer, expert):
            spoken = out["spoken_summary"]
            assert isinstance(spoken, str) and len(spoken) > 40
            assert "6,353" in spoken and "127" in spoken
            assert "ECe" not in spoken and "ECw" not in spoken and "dS/m" not in spoken and "FAO-56" not in spoken
            if lang == "en":
                assert "not confirmed field safety" in spoken.lower()
                assert "specialist" in spoken.lower()
            else:
                assert "ليس سلامة ميدانية مؤكدة" in spoken
                assert "مهندس زراعي" in spoken


def test_live_llm_latex_stripping_field_safety_guardrail_and_separate_spoken_summary() -> None:
    orig_k = os.environ.get("OASISGUARD_GEMINI_API_KEY")
    os.environ["OASISGUARD_GEMINI_API_KEY"] = "FAKE-FORMAT-TEST-KEY"
    get_settings.cache_clear()
    get_rate_limiter(100).reset()

    try:
        settings = get_settings()
        inputs = _demo_inputs()
        analysis = run_analysis(AnalysisRequest(**inputs))

        # 1. English Expert reply returning raw LaTeX + forbidden "confirmed field safety" overclaim
        def en_handler(request: httpx.Request) -> httpx.Response:
            text = (
                "### Technical Water & Salinity Summary\n"
                "Using $$ET_c = K_c \\times ET_0 = 5.40\\ \\text{mm/day}$$ and \\(I_g = \\frac{I_n}{E_a}\\), "
                "crop demand is 6,353 L/day (127 L/palm/day). Modeled \\(\\text{EC}_e = 3.27\\ \\text{dS/m}\\) "
                "shows confirmed field safety for your palms at 8,000 L/day, with FAO-29 Table 3 screening."
            )
            return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})

        with httpx.Client(transport=httpx.MockTransport(en_handler)) as client:
            res_en = run_copilot_chat(
                question="Can I safely reduce irrigation based on my technical equations?",
                lang="en",
                analysis_inputs=inputs,
                analysis_result=analysis,
                settings=settings,
                audience="expert",
                http_client=client,
            )

        assert res_en["mode_used"] == "llm"
        assert "formatting_normalized" in res_en["guardrail_flags"]
        assert "banned_overclaim_detected" in res_en["guardrail_flags"]
        assert not _has_raw_latex(res_en["reply"]), res_en["reply"]
        assert "ETc = Kc × ET₀" in res_en["reply"]
        assert "Scientific Guardrail Notice" in res_en["reply"]
        assert "not confirmed field safety" in res_en["reply"].lower()
        # Separate spoken summary is concise, abbreviation-free, numerically exact, and preserves warnings
        spoken_en = res_en["spoken_summary"]
        assert "6,353" in spoken_en and "3.27" in spoken_en
        assert "deci-siemens per meter" in spoken_en
        assert "ECe" not in spoken_en and "dS/m" not in spoken_en and "\\times" not in spoken_en
        assert "not confirmed field safety" in spoken_en.lower()
        assert "specialist" in spoken_en.lower()

        # 2. Arabic Farmer reply returning forbidden "سلامة ميدانية مؤكدة" + LaTeX
        def ar_handler(request: httpx.Request) -> httpx.Response:
            text = (
                "احتياج النخيل اليومي المقدر هو 6,353 لتر/يوم عند \\(ET_0 = 6.0\\). "
                "النتائج تعطي سلامة ميدانية مؤكدة للمزرعة."
            )
            return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})

        with httpx.Client(transport=httpx.MockTransport(ar_handler)) as client:
            res_ar = run_copilot_chat(
                question="هل الملوحة آمنة وهل يمكن خفض الري؟",
                lang="ar",
                analysis_inputs=inputs,
                analysis_result=analysis,
                settings=settings,
                audience="farmer",
                http_client=client,
            )

        assert res_ar["mode_used"] == "llm"
        assert "formatting_normalized" in res_ar["guardrail_flags"]
        assert "banned_overclaim_detected" in res_ar["guardrail_flags"]
        assert not _has_raw_latex(res_ar["reply"])
        assert "تنبيه الضوابط العلمية" in res_ar["reply"]
        assert "ليست سلامة ميدانية مؤكدة" in res_ar["reply"]
        spoken_ar = res_ar["spoken_summary"]
        assert "6,353" in spoken_ar
        assert "ET0" not in spoken_ar and "dS/m" not in spoken_ar
        assert "ليس سلامة ميدانية مؤكدة" in spoken_ar
        assert "مهندس زراعي" in spoken_ar
    finally:
        if orig_k is None:
            os.environ.pop("OASISGUARD_GEMINI_API_KEY", None)
        else:
            os.environ["OASISGUARD_GEMINI_API_KEY"] = orig_k
        get_settings.cache_clear()


def test_speech_expansion_handles_latex_equations_and_extra_units() -> None:
    spoken_en = expand_scientific_text_for_speech(
        "Equation: $$ET_c = K_c \\times ET_0$$ with $I_g = \\frac{I_n}{E_a}$ and $EC_{bulk}$ on 1,000 m^2.",
        lang="en",
    )
    assert "crop water demand" in spoken_en
    assert "crop coefficient" in spoken_en
    assert "reference evapotranspiration" in spoken_en
    assert "gross irrigation depth" in spoken_en
    assert "application efficiency" in spoken_en
    assert "square meters" in spoken_en
    assert "\\" not in spoken_en and "$" not in spoken_en

    spoken_ar = expand_scientific_text_for_speech(
        "المعادلة $$ET_c = K_c \\times ET_0$$ مع ECw = 2.5 dS/m على 1000 m².",
        lang="ar",
    )
    assert "الاحتياج المائي للمحصول" in spoken_ar
    assert "معامل المحصول" in spoken_ar
    assert "التبخر والنتح المرجعي" in spoken_ar
    assert "ديسي سيمنز لكل متر" in spoken_ar
    assert "متر مربع" in spoken_ar
    assert "\\" not in spoken_ar and "$" not in spoken_ar


def test_practical_guidance_and_scientific_analysis_modes_and_uncertainty() -> None:
    inputs = _demo_inputs()
    analysis = run_analysis(AnalysisRequest(**inputs))
    ctx = build_grounded_context(inputs, analysis)
    get_rate_limiter(100).reset()
    settings = get_settings()

    # Prompt adaptation uses renamed Practical Guidance & Scientific Analysis labels while preserving internal IDs
    p_prac = build_system_prompt("en", ctx, audience="farmer")
    p_sci = build_system_prompt("en", ctx, audience="expert")
    assert "Practical Guidance" in p_prac and "never patronizing" in p_prac.lower()
    assert "Scientific Analysis" in p_sci and "Monte Carlo uncertainty analysis" in p_sci

    # Practical Guidance: pure daily water-need question is direct, concise, and avoids repetitive warnings
    water_en = run_copilot_chat(
        question="How much water do my date palms need today?",
        lang="en",
        analysis_inputs=inputs,
        analysis_result=analysis,
        settings=settings,
        offline_only=True,
        audience="farmer",
    )
    assert "6,353" in water_en["reply"] and "127" in water_en["reply"]
    assert "specialist" not in water_en["reply"].lower()
    assert "ECe_ss" not in water_en["reply"]

    water_ar = run_copilot_chat(
        question="كم يحتاج النخيل من المياه اليوم؟",
        lang="ar",
        analysis_inputs=inputs,
        analysis_result=analysis,
        settings=settings,
        offline_only=True,
        audience="farmer",
    )
    assert "6,353" in water_ar["reply"] and "127" in water_ar["reply"]
    assert "مهندس زراعي" not in water_ar["reply"]

    # Scientific Analysis: includes equations, units, references, AND Monte Carlo uncertainty analysis in EN & AR
    sci_en = run_copilot_chat(
        question="Explain the assumptions, equations, and Monte Carlo uncertainty analysis.",
        lang="en",
        analysis_inputs=inputs,
        analysis_result=analysis,
        settings=settings,
        offline_only=True,
        audience="expert",
    )
    assert "Scientific Analysis" in sci_en["reply"]
    assert "Uncertainty Analysis (Monte Carlo)" in sci_en["reply"]
    assert "not field-calibrated probabilities" in sci_en["reply"]
    assert "FAO-56" in sci_en["reply"] and "FAO-29" in sci_en["reply"]

    sci_ar = run_copilot_chat(
        question="اشرح الافتراضات والمراجع وتحليل عدم اليقين بمونت كارلو.",
        lang="ar",
        analysis_inputs=inputs,
        analysis_result=analysis,
        settings=settings,
        offline_only=True,
        audience="expert",
    )
    assert "تحليل علمي" in sci_ar["reply"]
    assert "تحليل عدم اليقين (مونت كارلو)" in sci_ar["reply"]
    assert "غير معايرة ميدانياً" in sci_ar["reply"]

    # Extended LaTeX cleanup: sqrt, Greek symbols, line breaks
    ext_clean = normalize_latex_and_markdown_text(r"$$\Delta EC_e = \sqrt{4.0} \\ \alpha \le 0.5$$")
    assert "Δ" in ext_clean and "√(4.0)" in ext_clean and "α ≤ 0.5" in ext_clean
    assert "\\" not in ext_clean and "$$" not in ext_clean


def test_routine_water_demand_blocks_crop_only_schedule_prescription_en_and_ar() -> None:
    """Reproduces staging 15f250d release blocker: Gemini recommending irrigation scheduler match 6,352.9 L/day (S1 crop-only)."""
    orig_k = os.environ.get("OASISGUARD_GEMINI_API_KEY")
    os.environ["OASISGUARD_GEMINI_API_KEY"] = "FAKE-GROUNDING-TEST-KEY"
    get_settings.cache_clear()
    get_rate_limiter(100).reset()

    try:
        settings = get_settings()
        inputs = _demo_inputs()
        analysis = run_analysis(AnalysisRequest(**inputs))
        ctx = build_grounded_context(inputs, analysis)

        assert ctx["crop_water_demand"]["is_crop_only_excluding_leaching"] is True
        assert ctx["crop_water_demand"]["is_authorized_irrigation_schedule"] is False
        assert ctx["recommendation_gating"]["schedule_change_authorized"] is False
        assert ctx["recommendation_gating"]["authorized_actionable_daily_liters"] is None

        # 1. English routine water-demand question where Gemini prescribes matching scheduler to 6,352.9 L/day
        def bad_en_handler(request: httpx.Request) -> httpx.Response:
            body_txt = request.content.decode("utf-8")
            assert "is_crop_only_excluding_leaching" in body_txt
            assert "NEVER convert crop-only demand" in body_txt
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": (
                                            "Your palms need 6,352.9 L/day today. "
                                            "We recommend that the irrigation scheduler match 6,352.9 L/day to avoid excess watering."
                                        )
                                    }
                                ]
                            }
                        }
                    ]
                },
            )

        with httpx.Client(transport=httpx.MockTransport(bad_en_handler)) as client:
            res_en = run_copilot_chat(
                question="How much water do my date palms need today?",
                lang="en",
                analysis_inputs=inputs,
                analysis_result=analysis,
                settings=settings,
                audience="farmer",
                http_client=client,
            )

        assert res_en["mode_used"] == "llm"
        assert "unauthorized_schedule_prescription_detected" in res_en["guardrail_flags"]
        assert "Schedule Guardrail Correction" in res_en["reply"]
        assert "excludes required salt-leaching water" in res_en["reply"]
        assert "not an authorized irrigation schedule" in res_en["reply"]
        assert "withheld" in res_en["reply"].lower()

        # 2. Arabic routine water-demand question where Gemini prescribes setting schedule to 6,353 L/day
        def bad_ar_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": (
                                            "يحتاج النخيل إلى 6,353 لتر يومياً. "
                                            "نوصي بضبط جدول الري إلى 6,353 لتر/يوم لمطابقة احتياج المحصول."
                                        )
                                    }
                                ]
                            }
                        }
                    ]
                },
            )

        with httpx.Client(transport=httpx.MockTransport(bad_ar_handler)) as client:
            res_ar = run_copilot_chat(
                question="كم يحتاج النخيل من المياه اليوم؟",
                lang="ar",
                analysis_inputs=inputs,
                analysis_result=analysis,
                settings=settings,
                audience="farmer",
                http_client=client,
            )

        assert "unauthorized_schedule_prescription_detected" in res_ar["guardrail_flags"]
        assert "تصحيح ضوابط الجدولة" in res_ar["reply"]
        assert "يستثني مياه غسل الأملاح" in res_ar["reply"]
        assert "محجوبة" in res_ar["reply"]

        # 3. Benign descriptive answer (no schedule prescription) does NOT trigger false positive
        def ok_en_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": "Estimated crop-only water demand is 6,353 litres/day based on demo inputs, excluding salt-flushing water."
                                    }
                                ]
                            }
                        }
                    ]
                },
            )

        with httpx.Client(transport=httpx.MockTransport(ok_en_handler)) as client:
            res_ok = run_copilot_chat(
                question="How much water do my date palms need today?",
                lang="en",
                analysis_inputs=inputs,
                analysis_result=analysis,
                settings=settings,
                audience="farmer",
                http_client=client,
            )

        assert "unauthorized_schedule_prescription_detected" not in res_ok["guardrail_flags"]
    finally:
        if orig_k is None:
            os.environ.pop("OASISGUARD_GEMINI_API_KEY", None)
        else:
            os.environ["OASISGUARD_GEMINI_API_KEY"] = orig_k
        get_settings.cache_clear()


def test_scientific_analysis_offline_conservation_question_answers_directly_en_and_ar() -> None:
    """Reproduces staging 15f250d defect: Scientific Analysis fallback to 'use less water' returning only crop demand."""
    inputs = _demo_inputs()
    analysis = run_analysis(AnalysisRequest(**inputs))
    get_rate_limiter(100).reset()
    settings = get_settings()

    # English Scientific Analysis water-conservation question ("Can I safely use less water on this farm?")
    out_en = run_copilot_chat(
        question="Can I safely use less water on this farm?",
        lang="en",
        analysis_inputs=inputs,
        analysis_result=analysis,
        settings=settings,
        offline_only=True,
        audience="expert",
    )
    reply_en = out_en["reply"]
    assert "Conservation & Trade-Off Analysis" in reply_en
    assert "withheld pending agronomic review" in reply_en
    assert "Salinity & Strict EC Separation" in reply_en
    assert "Uncertainty Analysis (Monte Carlo)" in reply_en
    assert "not an authorized irrigation schedule" in reply_en
    # Conservation answer leads BEFORE crop-only demand!
    assert reply_en.index("Conservation & Trade-Off Analysis") < reply_en.index("Crop-Only Water Demand")

    # Arabic Scientific Analysis water-conservation question ("هل يمكنني تقليل كمية المياه بأمان في هذه المزرعة؟")
    out_ar = run_copilot_chat(
        question="هل يمكنني تقليل كمية المياه بأمان في هذه المزرعة؟",
        lang="ar",
        analysis_inputs=inputs,
        analysis_result=analysis,
        settings=settings,
        offline_only=True,
        audience="expert",
    )
    reply_ar = out_ar["reply"]
    assert "فرص الترشيد والمقايضة" in reply_ar
    assert "محجوبة" in reply_ar
    assert "تحليل الملوحة وفصل القياسات" in reply_ar
    assert "تحليل عدم اليقين (مونت كارلو)" in reply_ar
    assert "لا يُعد جدول ري معتمداً" in reply_ar
    assert reply_ar.index("فرص الترشيد والمقايضة") < reply_ar.index("الاحتياج المائي للمحصول فقط")


def test_crop_only_safe_schedule_assertion_blocked_and_dynamic_spoken_summary_preserves_guardrails() -> None:
    """Verify P0 #5/#6/#7: crop-only (S1) is never accepted as a safe irrigation schedule (written or spoken),
    and distinct dynamic questions produce distinct, answer-grounded spoken summaries."""
    inputs = _demo_inputs()
    analysis = run_analysis(AnalysisRequest(**inputs))
    ctx = build_grounded_context(inputs, analysis)

    # 1. Written guardrail catches un-negated "crop-only is a safe irrigation schedule" claims in EN & AR
    bad_en = "Crop-only demand of 6,353 L/day is a safe irrigation schedule for your 50 date palms."
    guarded_en, flags_en = apply_response_guardrails(bad_en, ctx, lang="en", audience="farmer")
    assert "unauthorized_schedule_prescription_detected" in flags_en
    assert "Schedule Guardrail Correction" in guarded_en
    assert "excludes required salt-leaching water" in guarded_en

    bad_ar = "احتياج المحصول فقط 6,353 لتر/يوم جدول ري آمن للنخيل."
    guarded_ar, flags_ar = apply_response_guardrails(bad_ar, ctx, lang="ar", audience="farmer")
    assert "unauthorized_schedule_prescription_detected" in flags_ar
    assert "تصحيح ضوابط الجدولة" in guarded_ar

    # 2. Distinct dynamic questions yield distinct spoken summaries (never identical static demo text)
    #    AND explicitly clarify crop-only != safe standalone schedule in EN & AR.
    get_rate_limiter(100).reset()
    settings = get_settings()
    q_water = run_copilot_chat(
        question="How much water do my palms need today?",
        lang="en",
        analysis_inputs=inputs,
        analysis_result=analysis,
        settings=settings,
        offline_only=True,
        audience="farmer",
    )
    q_reduce = run_copilot_chat(
        question="Can I safely reduce irrigation to 6,353 L/day?",
        lang="en",
        analysis_inputs=inputs,
        analysis_result=analysis,
        settings=settings,
        offline_only=True,
        audience="farmer",
    )
    assert q_water["spoken_summary"] != q_reduce["spoken_summary"]
    assert "not a safe standalone irrigation schedule" in q_water["spoken_summary"].lower()
    assert "not a safe standalone irrigation schedule" in q_reduce["spoken_summary"].lower()
    assert "specialist" in q_reduce["spoken_summary"].lower()

    q_ar_water = run_copilot_chat(
        question="كم احتياج النخيل اليومي من المياه؟",
        lang="ar",
        analysis_inputs=inputs,
        analysis_result=analysis,
        settings=settings,
        offline_only=True,
        audience="farmer",
    )
    q_ar_reduce = run_copilot_chat(
        question="هل يمكنني خفض الري إلى 6,353 لتر يومياً؟",
        lang="ar",
        analysis_inputs=inputs,
        analysis_result=analysis,
        settings=settings,
        offline_only=True,
        audience="farmer",
    )
    assert q_ar_water["spoken_summary"] != q_ar_reduce["spoken_summary"]
    assert "لا يُعد جدول ري آمناً وحده" in q_ar_reduce["spoken_summary"]
    assert "مهندس زراعي" in q_ar_reduce["spoken_summary"]
