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
