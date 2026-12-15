"""Optional browser-native voice accessibility helpers (Web Speech API, zero external dependencies)."""

from __future__ import annotations

import html
import json
from typing import Literal


def build_spoken_farm_summary(
    farmer_summary: dict,
    top_measurement: dict | None = None,
    lang: Literal["en", "ar"] = "en",
) -> str:
    """Build a concise, natural plain-language script for device SpeechSynthesis read-aloud."""
    farm = farmer_summary.get("farm_name", "OasisGuard Farm")
    water = f"{float(farmer_summary.get('daily_water_liters') or 0):,.0f}"
    per_palm = f"{float(farmer_summary.get('per_palm_liters') or 0):,.0f}"
    salt = farmer_summary.get("salinity_label", "")
    guide = farmer_summary.get("guidance_title", "")

    if lang == "ar":
        parts = [
            f"ملخص مزرعة {farm}.",
            f"الاحتياج اليومي المقدر للمياه هو {water} لتر، بمعدل {per_palm} لتر لكل نخلة.",
            f"حالة الملوحة: {salt}.",
            f"الإرشاد الحالي: {guide}.",
        ]
        if top_measurement and top_measurement.get("title_ar"):
            parts.append(f"أهم فحص مقترح تالياً: {top_measurement['title_ar']}.")
        parts.append("هذه تقديرات إرشادية وليست قياسات ميدانية حقيقية.")
        return " ".join(parts)

    parts_en = [
        f"Summary for {farm}.",
        f"Estimated daily crop water need is {water} litres, about {per_palm} litres per date palm.",
        f"Salt status is {salt}.",
        f"Today's guidance: {guide}.",
    ]
    if top_measurement and top_measurement.get("title_en"):
        parts_en.append(f"Most helpful next check: {top_measurement['title_en']}.")
    parts_en.append("These are advisory screening estimates, not field sensor measurements.")
    return " ".join(parts_en)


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
  playBtn.addEventListener("click", () => {{
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(TEXT);
    u.lang = LANG;
    u.rate = 0.96;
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
