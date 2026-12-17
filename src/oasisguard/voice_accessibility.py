"""Optional browser-native voice accessibility helpers (Web Speech API, zero external dependencies)."""

from __future__ import annotations

import html
import json
import re
from typing import Literal


def expand_scientific_text_for_speech(text: str, lang: Literal["en", "ar"] = "en") -> str:
    """Clean Markdown and expand scientific abbreviations into natural spoken English or Arabic."""
    s = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    # Remove Markdown formatting symbols without breaking snake_case scientific tokens (ECe_ss, S2_target)
    s = re.sub(r"[`*#]+", "", s)
    s = re.sub(r"(?:^|\s)>\s*", " ", s)
    s = re.sub(r"(?m)^\s*[-•]\s+", "", s)
    s = re.sub(r"\n{2,}", ". ", s)
    s = re.sub(r"\n+", ". ", s)

    if lang == "ar":
        replacements = [
            (r"\bECe_ss\b", "ملوحة التربة النموذجية"),
            (r"\bECe\b", "ملوحة التربة"),
            (r"\bECw\b", "ملوحة مياه الري"),
            (r"\bET(?:₀|0\b)", "التبخر والنتح المرجعي"),
            (r"\bETc\b", "الاحتياج المائي للمحصول"),
            (r"\bdS/m\b", "ديسي سيمنز لكل متر"),
            (r"\bL/palm/day\b", "لتر لكل نخلة يومياً"),
            (r"\bL/palm\b", "لتر لكل نخلة"),
            (r"\bL/day\b|\bL/d\b|لتر/يوم", "لتر يومياً"),
            (r"\bmm/day\b|\bmm/d\b|مم/يوم", "مليمتر يومياً"),
            (r"m³/year|m³/yr|م³/سنة", "متر مكعب سنوياً"),
            (r"m³|م³", "متر مكعب"),
            (r"\bLF\b", "نسبة الغسيل"),
            (r"\bLR\b", "متطلب الغسيل"),
            (r"\bKc\b", "معامل المحصول"),
            (r"\bFAO-56\b", "منظمة الأغذية والزراعة ستة وخمسون"),
            (r"\bFAO-29\b", "منظمة الأغذية والزراعة تسعة وعشرون"),
            (r"\bOasisGuard\b", "أويسس جارد"),
        ]
    else:
        replacements = [
            (r"\bECe_ss\b", "modeled soil salinity"),
            (r"\bECe\b", "soil salinity"),
            (r"\bECw\b", "irrigation water salinity"),
            (r"\bET(?:₀|0\b)", "reference evapotranspiration"),
            (r"\bETc\b", "crop water demand"),
            (r"\bdS/m\b", "deci-siemens per meter"),
            (r"\bL/palm/day\b", "litres per palm per day"),
            (r"\bL/palm\b", "litres per palm"),
            (r"\bL/day\b|\bL/d\b", "litres per day"),
            (r"\bmm/day\b|\bmm/d\b", "millimeters per day"),
            (r"m³/year|m³/yr", "cubic meters per year"),
            (r"m³", "cubic meters"),
            (r"\bLF\b", "leaching fraction"),
            (r"\bLR\b", "leaching requirement"),
            (r"\bKc\b", "crop coefficient"),
            (r"\bFAO-56\b", "F A O 56"),
            (r"\bFAO-29\b", "F A O 29"),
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
    s = re.sub(r"التربة\s+ملوحة\s+التربة", "ملوحة التربة", s)
    s = re.sub(r"\s*[·|]\s*", ", ", s)
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"\.{2,}", ".", s)
    s = re.sub(r"\s+([.,،؛:])", r"\1", s)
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
      if (prefix === "ar" && /^ar-(ae|sa|qa|kw|bh|om)/.test(l)) s += 25;
      if (/(natural|neural|online|enhanced|premium|fatima|hamdan|zariyah|hamed|majed|maged|laila|tarik|aria|jenny|guy|sonia|samantha|ava|daniel|google)/.test(n)) s += 50;
      if (/(espeak|festival|compact)/.test(n)) s -= 40;
      if (v.localService) s += 5;
      return s;
    }};
    matches.sort((a, b) => score(b) - score(a));
    return matches[0];
  }}
  if (window.speechSynthesis.getVoices) window.speechSynthesis.getVoices();
  playBtn.addEventListener("click", () => {{
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(TEXT);
    const chosen = pickVoice(LANG);
    if (chosen) {{
      u.voice = chosen;
      u.lang = chosen.lang || LANG;
    }} else {{
      u.lang = LANG;
    }}
    u.rate = RATE;
    u.pitch = 1.0;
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
