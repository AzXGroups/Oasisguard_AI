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
