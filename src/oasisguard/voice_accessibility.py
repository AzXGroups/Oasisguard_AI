"""Optional browser-native voice accessibility helpers (Web Speech API, zero external dependencies)."""

from __future__ import annotations

import html
import json
import re
from typing import Literal


def normalize_latex_and_markdown_text(text: str) -> str:
    """Convert LaTeX math expressions to clean readable Unicode text without raw LaTeX commands."""
    s = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    # Strip fenced code blocks around math/plain text while keeping inner lines
    s = re.sub(r"```[a-zA-Z0-9_-]*\n([\s\S]*?)```", lambda m: m.group(1).strip(), s)
    # Remove display/inline LaTeX delimiters: $$...$$, \[...\], \(...\)
    s = re.sub(r"\$\$([\s\S]*?)\$\$", lambda m: m.group(1).strip(), s)
    s = re.sub(r"\\\[([\s\S]*?)\\\]", lambda m: m.group(1).strip(), s)
    s = re.sub(r"\\\(([\s\S]*?)\\\)", lambda m: m.group(1).strip(), s)
    # Strip inline $...$ math delimiters when not a plain price like $100
    s = re.sub(r"\$(?!\s*\d+(?:[.,]\d+)?\s*(?:$|[\s.,;:!?)]))(?!\s)([^$\n]+?)(?<!\s)\$", r"\1", s)
    # Convert \frac{a}{b} (handles up to 2 nested levels cleanly)
    for _ in range(3):
        updated = re.sub(
            r"\\(?:d?frac)\{([^{}]+)\}\{([^{}]+)\}",
            lambda m: f"({m.group(1).strip()}) / ({m.group(2).strip()})",
            s,
        )
        if updated == s:
            break
        s = updated
    # Unwrap \text{...}, \mathrm{...}, \mathbf{...}, \textit{...}, \operatorname{...}
    for _ in range(3):
        updated = re.sub(
            r"\\(?:text|mathrm|mathbf|mathit|textit|textbf|operatorname|mathsf)\{([^{}]*)\}",
            r"\1",
            s,
        )
        if updated == s:
            break
        s = updated
    # Replace common LaTeX operators, Greek symbols, roots, and spacing commands
    for _ in range(2):
        updated = re.sub(r"\\sqrt\{([^{}]+)\}", r"√(\1)", s)
        if updated == s:
            break
        s = updated
    latex_ops = (
        (r"\\left|\\right|\\big|\\Big|\\bigg|\\Bigg", ""),
        (r"\\times", "×"),
        (r"\\cdot", "·"),
        (r"\\div", "÷"),
        (r"\\pm", "±"),
        (r"\\approx", "≈"),
        (r"\\leq|\\le\b", "≤"),
        (r"\\geq|\\ge\b", "≥"),
        (r"\\neq|\\ne\b", "≠"),
        (r"\\rightarrow|\\to\b", "→"),
        (r"\\infty", "∞"),
        (r"\\Delta\b", "Δ"),
        (r"\\alpha\b", "α"),
        (r"\\beta\b", "β"),
        (r"\\theta\b", "θ"),
        (r"\\%", "%"),
        (r"\\\\", "; "),
        (r"\\quad|\\qquad|\\,|\\;|\\:|\\!", " "),
        (r"\\ ", " "),
    )
    for pat, rep in latex_ops:
        s = re.sub(pat, rep, s)
    # Normalize common scientific subscripts & superscripts written in LaTeX style
    sci_sub = (
        (r"\bET_\{?0\}?\b", "ET₀"),
        (r"\bET_\{?c\}?\b", "ETc"),
        (r"\bK_\{?c\}?\b", "Kc"),
        (r"\bEC_\{?e,ss\}?\b|\bEC_\{?e_ss\}?\b", "ECe_ss"),
        (r"\bEC_\{?e\}?\b", "ECe"),
        (r"\bEC_\{?w\}?\b", "ECw"),
        (r"\bEC_\{?bulk\}?\b", "EC_bulk"),
        (r"\bE_\{?a\}?\b", "Ea"),
        (r"\bI_\{?g\}?\b", "Ig"),
        (r"\bI_\{?n\}?\b", "In"),
        (r"\bP_\{?e\}?\b", "Pe"),
        (r"\bm\^\{?3\}?\b", "m³"),
        (r"\bm\^\{?2\}?\b", "m²"),
    )
    for pat, rep in sci_sub:
        s = re.sub(pat, rep, s)
    # Clean any remaining generic braced subscripts/superscripts like X_{max} -> X_max, 10^{3} -> 10^3
    s = re.sub(r"_\{([^{}]+)\}", r"_\1", s)
    s = re.sub(r"\^\{2\}", "²", s)
    s = re.sub(r"\^\{3\}", "³", s)
    s = re.sub(r"\^\{([^{}]+)\}", r"^\1", s)
    # Collapse triple asterisks ***text*** -> **text** and tidy spaces around math
    s = re.sub(r"\*{3}([^*\n]+?)\*{3}", r"**\1**", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()


def expand_scientific_text_for_speech(text: str, lang: Literal["en", "ar"] = "en") -> str:
    """Clean Markdown/LaTeX and expand scientific abbreviations into natural spoken English or Arabic."""
    s = normalize_latex_and_markdown_text(text)
    # Remove Markdown formatting symbols without breaking snake_case scientific tokens (ECe_ss, S2_target)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"[`*#]+", "", s)
    s = re.sub(r"(?:^|\s)>\s*", " ", s)
    s = re.sub(r"(?m)^\s*[-•]\s+", "", s)
    s = re.sub(r"(?m)^\s*\d+\.\s+", "", s)
    s = re.sub(r"\n{2,}", ". ", s)
    s = re.sub(r"\n+", ". ", s)

    # Context-aware expansion of mathematical symbol "In" (net irrigation requirement) BEFORE unit expansion
    # so "In (mm/day)" matches while ordinary English prose ("In Al Dhafra", "In 2025", "In this scenario")
    # is NEVER falsely expanded into "net irrigation requirement" / "صافي احتياج الري".
    in_label = "صافي احتياج الري" if lang == "ar" else "net irrigation requirement"
    s = re.sub(
        r"\bIn\b(?=\s*(?:[=≈≤≥<>/×*+−-]|:\s*\d|\((?:mm|L|m³|مم|لتر)))",
        in_label,
        s,
    )
    s = re.sub(r"([=≈≤≥<>/×*+−-]\s*)\bIn\b", rf"\1{in_label}", s)
    s = re.sub(r"\(\s*In\s*\)", f"({in_label})", s)

    if lang == "ar":
        replacements = [
            (r"\bECe_ss\b", "ملوحة التربة النموذجية"),
            (r"\bECe\b", "ملوحة التربة"),
            (r"\bECw\b", "ملوحة مياه الري"),
            (r"\bEC_bulk\b", "القراءة الخام لمستشعر ملوحة التربة"),
            (r"\bET(?:₀|0\b)", "التبخر والنتح المرجعي"),
            (r"\bETc\b", "الاحتياج المائي للمحصول"),
            (r"\bdS/m\b", "ديسي سيمنز لكل متر"),
            (r"\bL/palm/day\b", "لتر لكل نخلة يومياً"),
            (r"\bL/palm\b", "لتر لكل نخلة"),
            (r"\bL/day\b|\bL/d\b|لتر/يوم", "لتر يومياً"),
            (r"\bmm/day\b|\bmm/d\b|مم/يوم", "مليمتر يومياً"),
            (r"m³/year|m³/yr|م³/سنة", "متر مكعب سنوياً"),
            (r"m³|م³", "متر مكعب"),
            (r"m²|م²", "متر مربع"),
            (r"\bLF\b", "نسبة الغسيل"),
            (r"\bLR\b", "متطلب الغسيل"),
            (r"\bKc\b", "معامل المحصول"),
            (r"\bEa\b", "كفاءة تطبيق الري"),
            (r"\bIg\b", "إجمالي عمق الري"),
            (r"\bFAO-56\b", "منظمة الأغذية والزراعة ستة وخمسون"),
            (r"\bFAO-29\b", "منظمة الأغذية والزراعة تسعة وعشرون"),
            (r"\bS2_target\b", "بديل الغسيل المستهدف"),
            (r"\bS0\b", "الجدول المرجعي الحالي"),
            (r"\bS1\b", "بديل احتياج المحصول فقط"),
            (r"\bS2\b", "بديل الغسيل المرجعي"),
            (r"\bOasisGuard\b", "أويسس جارد"),
        ]
    else:
        replacements = [
            (r"\bECe_ss\b", "modeled soil salinity"),
            (r"\bECe\b", "soil salinity"),
            (r"\bECw\b", "irrigation water salinity"),
            (r"\bEC_bulk\b", "raw bulk soil sensor conductivity"),
            (r"\bET(?:₀|0\b)", "reference evapotranspiration"),
            (r"\bETc\b", "crop water demand"),
            (r"\bdS/m\b", "deci-siemens per meter"),
            (r"\bL/palm/day\b", "litres per palm per day"),
            (r"\bL/palm\b", "litres per palm"),
            (r"\bL/day\b|\bL/d\b", "litres per day"),
            (r"\bmm/day\b|\bmm/d\b", "millimeters per day"),
            (r"m³/year|m³/yr", "cubic meters per year"),
            (r"m³", "cubic meters"),
            (r"m²", "square meters"),
            (r"\bLF\b", "leaching fraction"),
            (r"\bLR\b", "leaching requirement"),
            (r"\bKc\b", "crop coefficient"),
            (r"\bEa\b", "application efficiency"),
            (r"\bIg\b", "gross irrigation depth"),
            (r"\bFAO-56\b", "F A O 56"),
            (r"\bFAO-29\b", "F A O 29"),
            (r"\bp05[–-]p95\b", "5th to 95th percentile range"),
            (r"\bp50\b", "median"),
            (r"\bp95\b", "95th percentile"),
            (r"\bS2_target\b", "target leaching schedule"),
            (r"\bS0\b", "current baseline schedule"),
            (r"\bS1\b", "crop-only schedule"),
            (r"\bS2\b", "reference leaching schedule"),
            (r"\bOasisGuard\b", "Oasis Guard"),
        ]

    for pat, rep in replacements:
        s = re.sub(pat, rep, s)

    # Smooth punctuation, dedup adjacent repeated words & spacing for natural pauses
    s = re.sub(r"\b(modeled|soil)\s+\1\b", r"\1", s, flags=re.IGNORECASE)
    s = re.sub(r"\bsoil\s+modeled\s+soil\b", "modeled soil", s, flags=re.IGNORECASE)
    s = re.sub(r"التربة\s+ملوحة\s+التربة", "ملوحة التربة", s)
    s = re.sub(r"\s*[·|]\s*", "، " if lang == "ar" else ", ", s)
    s = re.sub(r"\s*—\s*", "، " if lang == "ar" else ", ", s)
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"\.{2,}", ".", s)
    s = re.sub(r"\s+([.,،؛:!?])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def build_spoken_farm_summary(
    farmer_summary: dict,
    top_measurement: dict | None = None,
    lang: Literal["en", "ar"] = "en",
) -> str:
    """Build a concise, natural conversational script for device SpeechSynthesis read-aloud."""
    farm = farmer_summary.get("farm_name", "OasisGuard Farm")
    water = f"{float(farmer_summary.get('daily_water_liters') or 0):,.0f}"
    per_palm = f"{float(farmer_summary.get('per_palm_liters') or 0):,.0f}"
    salt = farmer_summary.get("salinity_label", "")
    guide = farmer_summary.get("guidance_title", "")

    if lang == "ar":
        parts = [
            f"ملخص اليوم لمزرعة {farm}.",
            f"الاحتياج اليومي المقدر للمياه هو {water} لتر، أي نحو {per_palm} لتر لكل نخلة.",
            f"حالة الملوحة النموذجية: {salt}.",
            f"التوجيه الحالي: {guide}.",
        ]
        if top_measurement and top_measurement.get("title_ar"):
            parts.append(f"أهم فحص ميداني مقترح تالياً: {top_measurement['title_ar']}.")
        parts.append("يرجى الانتباه إلى أن هذه تقديرات نموذجية إرشادية وليست قياسات ميدانية حقيقية، ويلزم تأكيد المختص قبل خفض الري.")
        return expand_scientific_text_for_speech(" ".join(parts), lang="ar")

    parts_en = [
        f"Here is today's summary for {farm}.",
        f"Estimated crop water need is {water} litres in total, about {per_palm} litres per date palm.",
        f"Modeled salt status is {salt}.",
        f"Today's guidance: {guide}.",
    ]
    if top_measurement and top_measurement.get("title_en"):
        parts_en.append(f"Most helpful next field check: {top_measurement['title_en']}.")
    parts_en.append("Please remember these are modeled advisory estimates, not field sensor readings, and specialist confirmation is required before reducing irrigation.")
    return expand_scientific_text_for_speech(" ".join(parts_en), lang="en")


def render_voice_accessibility_html(
    spoken_text: str,
    *,
    mode: Literal["read_aloud", "dictate"] = "read_aloud",
    lang: Literal["en", "ar"] = "en",
) -> str:
    """
    Render a lightweight, mobile-friendly (48px touch target) optional voice accessibility widget
    using native device Web Speech APIs with graceful fallback when unsupported.
    """
    is_ar = lang == "ar"
    dir_attr = "rtl" if is_ar else "ltr"
    bcp47 = "ar-AE" if is_ar else "en-US"
    safe_text_json = json.dumps(spoken_text, ensure_ascii=False).replace("</", "<\\/")

    if mode == "read_aloud":
        lbl_play = "🔊 استمع لملخص المزرعة اليومي" if is_ar else "🔊 Listen to Today's Summary"
        lbl_stop = "⏹ إيقاف الصوت" if is_ar else "⏹ Stop Audio"
        lbl_unavail = (
            "القراءة الصوتية غير مدعومة في هذا المتصفح."
            if is_ar
            else "Voice read-aloud is not supported on this browser."
        )
        lbl_ready = (
            "ميزة صوتية اختيارية تعمل محلياً على جهازك دون إرسال تسجيلات."
            if is_ar
            else "Optional device voice read-aloud — runs locally on your browser."
        )
        return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{dir_attr}">
<head><meta charset="utf-8" /><meta name="viewport" content="width=device-width,initial-scale=1" />
<style>
  body {{ margin:0; padding:2px; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Tahoma,sans-serif; background:transparent; }}
  .v-wrap {{ display:flex; flex-wrap:wrap; align-items:center; gap:8px; background:#F1F7F3; border:1px solid #B7DEC5; border-radius:12px; padding:8px 10px; }}
  .v-btn {{ min-height:48px; padding:10px 16px; border-radius:10px; border:1px solid #1B4332; background:#1B4332; color:#FFFFFF; font-size:0.92rem; font-weight:700; cursor:pointer; flex:1 1 200px; }}
  .v-btn.sec {{ background:#FFFFFF; color:#1B4332; flex:0 1 130px; }}
  .v-btn:disabled {{ opacity:0.5; cursor:not-allowed; }}
  .v-note {{ width:100%; font-size:0.76rem; color:#335244; }}
</style></head>
<body>
<div class="v-wrap">
  <button id="v-play" class="v-btn" type="button">{html.escape(lbl_play)}</button>
  <button id="v-stop" class="v-btn sec" type="button">{html.escape(lbl_stop)}</button>
  <div id="v-status" class="v-note">{html.escape(lbl_ready)}</div>
</div>
<script>
(function() {{
  const TEXT = {safe_text_json};
  const LANG = "{bcp47}";
  const playBtn = document.getElementById("v-play");
  const stopBtn = document.getElementById("v-stop");
  const statusEl = document.getElementById("v-status");
  if (!("speechSynthesis" in window)) {{
    playBtn.disabled = true;
    stopBtn.disabled = true;
    statusEl.textContent = {json.dumps(lbl_unavail, ensure_ascii=False)};
    return;
  }}
  const RATE = LANG.startsWith("ar") ? 0.92 : 0.94;
  function pickVoice(targetLang) {{
    const voices = (window.speechSynthesis.getVoices && window.speechSynthesis.getVoices()) || [];
    const prefix = targetLang.slice(0, 2).toLowerCase();
    const matches = voices.filter((v) => (v.lang || "").toLowerCase().startsWith(prefix));
    if (!matches.length) return null;
    const score = (v) => {{
      const n = (v.name || "").toLowerCase();
      const l = (v.lang || "").toLowerCase();
      let s = 0;
      if (l === targetLang.toLowerCase()) s += 40;
      if (prefix === "ar") {{
        if (/^ar-(ae|sa|qa|kw|bh|om)/.test(l)) s += 25;
        if (/(fatima|zariyah|salma|amal|noura|laila|layla|mariam|hoda|amina|rana|lana|samira|female)/.test(n)) s += 75;
        else if (/(hamdan|hamed|majed|maged|tarik|shakir)/.test(n)) s += 20;
      }} else {{
        if (/(aria|jenny|sonia|samantha|ava|emma|libby|allison|michelle|clara|natasha|serena|karen|moira|tessa|victoria|zira|susan|hazel|google uk english female|google us english|female)/.test(n)) s += 70;
        else if (/(guy|daniel|ryan|brian|andrew)/.test(n)) s += 20;
      }}
      if (/(natural|neural|online|enhanced|premium|wavenet|studio)/.test(n)) s += 55;
      if (/(espeak|festival|compact)/.test(n)) s -= 60;
      if (v.localService) s += 4;
      return s;
    }};
    matches.sort((a, b) => score(b) - score(a));
    return matches[0];
  }}
  if (window.speechSynthesis.getVoices) window.speechSynthesis.getVoices();
  playBtn.addEventListener("click", () => {{
    window.speechSynthesis.cancel();
    const chosen = pickVoice(LANG);
    if (LANG.startsWith("ar") && !chosen) {{
      statusEl.textContent = "لا يتوفر صوت عربي مثبت على هذا الجهاز؛ لن يُقرأ النص العربي بصوت إنجليزي.";
      return;
    }}
    const u = new SpeechSynthesisUtterance(TEXT);
    if (chosen) {{
      u.voice = chosen;
      u.lang = chosen.lang || LANG;
    }} else {{
      u.lang = LANG;
    }}
    u.rate = RATE;
    u.pitch = 1.03;
    window.speechSynthesis.speak(u);
  }});
  stopBtn.addEventListener("click", () => {{
    window.speechSynthesis.cancel();
  }});
}})();
</script>
</body></html>"""

    # Optional Voice Dictation helper for AI Assistant (copies recognized speech for pasting into chat input)
    lbl_mic = "🎙️ تحدّث بسؤالك (إملاء صوتي اختياري)" if is_ar else "🎙️ Speak Your Question (Optional Voice Input)"
    lbl_copy = "📋 نسخ النص" if is_ar else "📋 Copy Text"
    lbl_no_mic = (
        "الإملاء الصوتي غير مدعوم في هذا المتصفح؛ يمكنك الكتابة مباشرة في الأسفل."
        if is_ar
        else "Voice input is not supported in this browser; please type your question below."
    )
    lbl_hint = (
        "اضغط الميكروفون ثم انسخ سؤالك والصقه في صندوق المحادثة أدناه."
        if is_ar
        else "Tap the microphone, speak your question, then copy & paste it into the chat box below."
    )
    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{dir_attr}">
<head><meta charset="utf-8" /><meta name="viewport" content="width=device-width,initial-scale=1" />
<style>
  body {{ margin:0; padding:2px; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Tahoma,sans-serif; background:transparent; }}
  .v-wrap {{ display:flex; flex-wrap:wrap; align-items:center; gap:8px; background:#F1F7F3; border:1px solid #B7DEC5; border-radius:12px; padding:8px 10px; }}
  .v-btn {{ min-height:48px; padding:10px 14px; border-radius:10px; border:1px solid #1B4332; background:#1B4332; color:#FFFFFF; font-size:0.9rem; font-weight:700; cursor:pointer; flex:1 1 210px; }}
  .v-btn.sec {{ background:#FFFFFF; color:#1B4332; flex:0 1 130px; }}
  .v-out {{ width:100%; min-height:34px; padding:6px 8px; border-radius:8px; border:1px solid #CBD5E1; background:#FFFFFF; font-size:0.86rem; color:#0F172A; }}
  .v-note {{ width:100%; font-size:0.75rem; color:#335244; }}
</style></head>
<body>
<div class="v-wrap">
  <button id="m-btn" class="v-btn" type="button">{html.escape(lbl_mic)}</button>
  <button id="m-copy" class="v-btn sec" type="button">{html.escape(lbl_copy)}</button>
  <input id="m-out" class="v-out" type="text" readonly placeholder="..." />
  <div id="m-status" class="v-note">{html.escape(lbl_hint)}</div>
</div>
<script>
(function() {{
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const btn = document.getElementById("m-btn");
  const copyBtn = document.getElementById("m-copy");
  const out = document.getElementById("m-out");
  const statusEl = document.getElementById("m-status");
  if (!SR) {{
    btn.disabled = true;
    statusEl.textContent = {json.dumps(lbl_no_mic, ensure_ascii=False)};
    return;
  }}
  btn.addEventListener("click", () => {{
    const rec = new SR();
    rec.lang = "{bcp47}";
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.onresult = (ev) => {{
      if (ev.results && ev.results[0] && ev.results[0][0]) {{
        out.value = ev.results[0][0].transcript;
      }}
    }};
    rec.start();
  }});
  copyBtn.addEventListener("click", () => {{
    if (out.value && navigator.clipboard) {{
      navigator.clipboard.writeText(out.value);
    }}
  }});
}})();
</script>
</body></html>"""
