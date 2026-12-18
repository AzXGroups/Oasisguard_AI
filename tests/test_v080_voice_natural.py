"""Regression tests for natural EN/AR voice expansion, pronunciation & guardrail preservation."""

from __future__ import annotations

from oasisguard.voice_accessibility import (
    build_spoken_farm_summary,
    expand_scientific_text_for_speech,
    render_voice_accessibility_html,
)


def test_expand_scientific_text_for_speech_en_and_ar():
    en_raw = "**OasisGuard** estimates **6,353 L/day** (`127 L/palm/day`) at ET₀ 6.0 mm/day, Kc 0.9, ECw 2.5 dS/m, LF 20%, modeled ECe_ss 3.27 dS/m (FAO-29 / FAO-56)."
    en_spoken = expand_scientific_text_for_speech(en_raw, lang="en")
    assert "**" not in en_spoken and "`" not in en_spoken
    assert "Oasis Guard" in en_spoken
    assert "6,353 litres per day" in en_spoken
    assert "127 litres per palm per day" in en_spoken
    assert "reference evapotranspiration" in en_spoken
    assert "crop coefficient" in en_spoken
    assert "irrigation water salinity" in en_spoken
    assert "deci-siemens per meter" in en_spoken
    assert "leaching fraction" in en_spoken
    assert "modeled soil salinity" in en_spoken
    assert "F A O 29" in en_spoken and "F A O 56" in en_spoken

    ar_raw = "**OasisGuard**: الاحتياج **6,353 L/day** مع ECw 2.5 dS/m و ECe 4.0 dS/m و ET₀ 6 mm/day و LF 15% وفق FAO-29."
    ar_spoken = expand_scientific_text_for_speech(ar_raw, lang="ar")
    assert "**" not in ar_spoken
    assert "أويسس جارد" in ar_spoken
    assert "لتر يومياً" in ar_spoken
    assert "ملوحة مياه الري" in ar_spoken
    assert "ملوحة التربة" in ar_spoken
    assert "ديسي سيمنز لكل متر" in ar_spoken
    assert "التبخر والنتح المرجعي" in ar_spoken
    assert "نسبة الغسيل" in ar_spoken
    assert "منظمة الأغذية والزراعة تسعة وعشرون" in ar_spoken


def test_spoken_farm_summary_never_omits_limitations_or_specialist_review():
    summary_en = {
        "farm_name": "Demo Farm",
        "daily_water_liters": 6352.94,
        "per_palm_liters": 127.06,
        "salinity_label": "Low modeled risk (ECe 3.27 dS/m)",
        "guidance_title": "Check water and soil readings (ECw / ECe) before changing irrigation",
    }
    en_script = build_spoken_farm_summary(
        summary_en,
        top_measurement={"title_en": "Drip uniformity", "title_ar": "تجانس التنقيط"},
        lang="en",
    )
    assert "6,353" in en_script and "127" in en_script
    assert "soil salinity" in en_script and "deci-siemens per meter" in en_script
    assert "specialist" in en_script.lower()
    assert "modeled advisory estimates" in en_script.lower()

    ar_script = build_spoken_farm_summary(
        {
            "farm_name": "مزرعة تجريبية",
            "daily_water_liters": 6352.94,
            "per_palm_liters": 127.06,
            "salinity_label": "مخاطر نموذجية منخفضة (ECe 3.27 dS/m)",
            "guidance_title": "تحقق من قراءات ECw و ECe قبل تعديل الري",
        },
        top_measurement={"title_en": "Drip uniformity", "title_ar": "تجانس شبكة التنقيط"},
        lang="ar",
    )
    assert "6,353" in ar_script and "127" in ar_script
    assert "ملوحة التربة" in ar_script and "ديسي سيمنز لكل متر" in ar_script
    assert "المختص" in ar_script and "تقديرات نموذجية إرشادية" in ar_script

    en_html = render_voice_accessibility_html(en_script, mode="read_aloud", lang="en")
    ar_html = render_voice_accessibility_html(ar_script, mode="read_aloud", lang="ar")
    assert "pickVoice" in en_html and "0.94" in en_html
    assert "pickVoice" in ar_html and "0.92" in ar_html and 'dir="rtl"' in ar_html
    assert "لن يُقرأ النص العربي بصوت إنجليزي" in ar_html


def test_in_preposition_not_expanded_while_math_context_preserved_en_and_ar():
    """Regression: ordinary English preposition 'In' must NEVER expand to
    'net irrigation requirement', while genuine FAO mathematical notation
    (In = ..., Ig = In / Ea, In (mm/day), (In), ETc - Pe = In) MUST expand in EN & AR.
    """
    # Ordinary English prose contexts
    en_prose = (
        "In Al Dhafra, agriculture faces water scarcity. "
        "In this synthetic excess-irrigation scenario, modeled irrigation changes. "
        "In 2025, annual volume was 4,380 m³. In summary, consult a specialist. "
        "In (1) summer and (2) winter, demand varies."
    )
    en_prose_spoken = expand_scientific_text_for_speech(en_prose, lang="en")
    assert "net irrigation requirement" not in en_prose_spoken
    assert en_prose_spoken.startswith("In Al Dhafra")
    assert "In this synthetic excess-irrigation scenario" in en_prose_spoken
    assert "In 2025" in en_prose_spoken
    assert "In summary" in en_prose_spoken

    # Genuine English mathematical contexts
    en_math_cases = [
        ("In = max(0, ETc − Pe)", "net irrigation requirement = max(0, crop water demand − Pe)"),
        ("Ig = In / Ea", "gross irrigation depth = net irrigation requirement / application efficiency"),
        ("Ig = In / (Ea × (1 − LR))", "gross irrigation depth = net irrigation requirement / (application efficiency × (1 − leaching requirement))"),
        ("In = 5.4 mm/day", "net irrigation requirement = 5.4 millimeters per day"),
        ("In: 5.4 mm/day", "net irrigation requirement: 5.4 millimeters per day"),
        ("In (mm/day) is 5.4", "net irrigation requirement (millimeters per day) is 5.4"),
        ("ETc − Pe = In", "crop water demand − Pe = net irrigation requirement"),
        ("Net irrigation depth (In) stays modeled.", "Net irrigation depth (net irrigation requirement) stays modeled."),
    ]
    for raw, expected_sub in en_math_cases:
        spoken = expand_scientific_text_for_speech(raw, lang="en")
        assert "net irrigation requirement" in spoken, f"Failed to expand math In in: {raw!r} -> {spoken!r}"
        assert expected_sub == spoken, f"Unexpected expansion for {raw!r}: {spoken!r}"

    # Arabic: embedded English phrase starting with "In " must NOT falsely expand
    ar_mixed_prose = "في عرض In Al Dhafra التجريبي لعام 2025، تبقى النتائج تقديرات نموذجية."
    ar_mixed_spoken = expand_scientific_text_for_speech(ar_mixed_prose, lang="ar")
    assert "صافي احتياج الري" not in ar_mixed_spoken
    assert "In Al Dhafra" in ar_mixed_spoken

    # Arabic: genuine mathematical notation MUST expand to صافي احتياج الري
    ar_math_cases = [
        "المعادلة: Ig = In / Ea حيث In = 5.4 mm/day",
        "صافي عمق الري (In) يساوي ETc − Pe = In",
        "In (مم/يوم) = 5.4",
        "In: 5.4 مم/يوم",
    ]
    for raw_ar in ar_math_cases:
        spoken_ar = expand_scientific_text_for_speech(raw_ar, lang="ar")
        assert "صافي احتياج الري" in spoken_ar, f"Failed to expand Arabic math In in: {raw_ar!r} -> {spoken_ar!r}"
        assert " In " not in f" {spoken_ar} ", f"Left unexpanded math In in: {raw_ar!r} -> {spoken_ar!r}"

