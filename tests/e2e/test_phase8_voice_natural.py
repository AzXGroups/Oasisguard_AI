"""Playwright Desktop & Mobile EN/AR Natural Voice Experience Regression Tests.

Verifies:
- Automatic prioritization of natural/neural EN & AR device voices (e.g., Aria en-US, Fatima ar-AE) over robotic voices
- Optimized speaking rate (0.94 EN, 0.92 AR), punctuation, and scientific abbreviation expansion
- Concise conversational summaries for Home and verbose technical Assistant replies without omitting specialist-review/limitations
- Play, Stop (`cancel()`), language-switch auto-cancel, and graceful fallback when SpeechSynthesis is unavailable
- Desktop (1280x860) and Mobile touch emulation (390x844, is_mobile=True, has_touch=True)
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest
import requests
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
API_PORT = 8028
BASE_URL = f"http://127.0.0.1:{API_PORT}"

MOCK_VOICES_SCRIPT = """(() => {
  window.__spoken = [];
  window.__cancelCount = 0;
  const mockVoices = [
    { name: 'eSpeak English', lang: 'en-US', localService: true, default: true },
    { name: 'Microsoft Guy Online (Natural) - English (United States)', lang: 'en-US', localService: false, default: false },
    { name: 'Microsoft Aria Online (Natural) - English (United States)', lang: 'en-US', localService: false, default: false },
    { name: 'eSpeak Arabic', lang: 'ar', localService: true, default: false },
    { name: 'Majed', lang: 'ar-SA', localService: true, default: false },
    { name: 'Microsoft Hamdan Online (Natural) - Arabic (United Arab Emirates)', lang: 'ar-AE', localService: false, default: false },
    { name: 'Microsoft Fatima Online (Natural) - Arabic (United Arab Emirates)', lang: 'ar-AE', localService: false, default: false },
  ];
  const synthMock = {
    getVoices: () => mockVoices,
    addEventListener: () => {},
    cancel: () => { window.__cancelCount += 1; },
    speak: (u) => {
      window.__spoken.push({
        text: u.text,
        lang: u.lang,
        rate: u.rate,
        voiceName: u.voice ? u.voice.name : null,
      });
    },
  };
  class MockUtterance {
    constructor(text) {
      this.text = text;
      this.lang = '';
      this.rate = 1;
      this.pitch = 1;
      this.volume = 1;
      this.voice = null;
    }
  }
  Object.defineProperty(window, 'SpeechSynthesisUtterance', { value: MockUtterance, configurable: true, writable: true });
  Object.defineProperty(window, 'speechSynthesis', { value: synthMock, configurable: true, writable: true });
})();"""


@pytest.fixture(scope="module")
def voice_server(tmp_path_factory):
    log_path = tmp_path_factory.mktemp("voice_api") / "uvicorn.log"
    log_fp = open(log_path, "w", encoding="utf-8")

    saved_proxies = {}
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        if k in os.environ:
            saved_proxies[k] = os.environ.pop(k)
    os.environ["NO_PROXY"] = "127.0.0.1,localhost,::1"

    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join([str(REPO_ROOT / "src"), str(REPO_ROOT / "backend")])
    env["NO_PROXY"] = "127.0.0.1,localhost,::1"
    env["OASISGUARD_PUBLIC_DEMO_MODE"] = "true"
    env["OASISGUARD_INTERNAL_API_TOKEN"] = "voice-s2s-secret"
    env["OASISGUARD_SESSION_SECRET"] = "voice-hmac-secret"
    env["OASISGUARD_GEMINI_API_KEY"] = ""
    env["GEMINI_API_KEY"] = ""
    env["OASISGUARD_DATABASE_PATH"] = str(tmp_path_factory.mktemp("voice_db") / "voice.db")

    proc = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn", "app.main:create_app", "--factory",
            "--app-dir", str(REPO_ROOT / "backend"),
            "--host", "127.0.0.1", "--port", str(API_PORT),
        ],
        cwd=str(REPO_ROOT), env=env, stdout=log_fp, stderr=subprocess.STDOUT,
    )

    sess = requests.Session()
    sess.trust_env = False
    ready = False
    for _ in range(40):
        try:
            if sess.get(f"{BASE_URL}/api/v1/health", timeout=2).status_code == 200:
                ready = True
                break
        except Exception:
            pass
        time.sleep(0.25)

    if not ready:
        proc.terminate()
        log_fp.close()
        pytest.fail("Voice E2E server failed to start.")

    yield BASE_URL

    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        proc.kill()
    log_fp.close()
    os.environ.update(saved_proxies)


@pytest.mark.e2e
def test_natural_voice_desktop_en_and_mobile_ar_with_guardrails(voice_server: str):
    errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # --- 1. DESKTOP ENGLISH ---
        d_ctx = browser.new_context(viewport={"width": 1280, "height": 860})
        page = d_ctx.new_page()
        page.on("pageerror", lambda err: errors.append(f"desktop pageerror: {err}"))
        page.add_init_script(MOCK_VOICES_SCRIPT)
        page.goto(f"{voice_server}/app", wait_until="networkidle")
        page.wait_for_selector("#btn-home-speak", timeout=12000)

        page.click("#btn-home-speak")
        spoken = page.evaluate("() => window.__spoken")
        assert len(spoken) == 1
        home_en = spoken[0]
        assert "Aria" in (home_en["voiceName"] or ""), f"Expected natural EN voice, got {home_en['voiceName']}"
        assert abs(home_en["rate"] - 0.94) < 0.01
        assert "6,353" in home_en["text"] and "127" in home_en["text"]
        assert "specialist" in home_en["text"].lower()
        assert "modeled advisory estimates" in home_en["text"].lower()
        assert "ECe" not in home_en["text"] and "dS/m" not in home_en["text"]

        prev_cancels = page.evaluate("() => window.__cancelCount")
        assert page.get_attribute("#btn-home-speak", "data-tts-state") == "playing"
        assert "Stop audio" in page.inner_text("#btn-home-speak")
        page.click("#btn-home-speak")
        assert page.evaluate("() => window.__cancelCount") > prev_cancels
        assert page.get_attribute("#btn-home-speak", "data-tts-state") == "idle"

        # Verbose technical Assistant reply -> condensed conversational spoken summary preserving guardrails
        page.click("#desktop-nav button[data-page='assistant']")
        page.wait_for_selector("#chat-input", timeout=8000)

        verbose_reply = (
            "Your date palms need **6,353 L/day** (`127 L/palm/day`) under ET₀ 6.0 mm/day and Kc 0.9. "
            "Current ECw is 2.5 dS/m yielding modeled ECe_ss of 3.27 dS/m at LF 20.6% under FAO-29. "
            "Additional intermediate sensitivity details cover parameter bands p05-p95 across 1000 Monte Carlo draws for S0, S1, and S2_target. "
            "Extended reference methodology compares conventional leaching LR against high-frequency drip approximations over the 40-30-20-10 uptake profile. "
            "Further seasonal weather sensitivity notes illustrate winter versus summer evaporative demand shifts across Al Dhafra groves. "
            "> **Important note**: These are modeled advisory estimates, not verified field measurements, and automatic reduction is withheld until an agricultural specialist confirms soil ECe and drainage."
        )
        page.route(
            "**/api/v1/copilot/chat",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"reply": verbose_reply, "mode": "offline_deterministic_fallback"}),
            ),
        )
        page.fill("#chat-input", "Explain my technical water and salt analysis")
        page.click("#chat-form button[type='submit']")
        page.wait_for_selector("[data-speak-msg='1']", timeout=10000)
        page.click("[data-speak-msg='1']")

        ai_en = page.evaluate("() => window.__spoken[window.__spoken.length - 1]")
        assert "Aria" in (ai_en["voiceName"] or "")
        assert "**" not in ai_en["text"] and "`" not in ai_en["text"]
        assert "6,353 litres per day" in ai_en["text"]
        assert "reference evapotranspiration" in ai_en["text"]
        assert "irrigation water salinity" in ai_en["text"]
        assert "deci-siemens per meter" in ai_en["text"]
        assert "modeled soil salinity" in ai_en["text"]
        assert "F A O 29" in ai_en["text"]
        # Condensed vs verbose full essay while NEVER omitting specialist-review / advisory warning!
        assert len(ai_en["text"]) < len(verbose_reply)
        assert "specialist" in ai_en["text"].lower() and "modeled advisory estimates" in ai_en["text"].lower()

        c_before = page.evaluate("() => window.__cancelCount")
        page.click("[data-speak-msg='1']")
        assert page.evaluate("() => window.__cancelCount") > c_before

        # --- 1B. SCIENTIFIC ANALYSIS MODE: renamed mode labels, LaTeX/Markdown elimination, RTL-safe math & separate spoken_summary ---
        page.unroute("**/api/v1/copilot/chat")
        en_opts = page.locator("#ai-audience-sel option").all_inner_texts()
        assert en_opts == ["Practical Guidance", "Scientific Analysis"], f"Unexpected EN mode labels: {en_opts}"
        page.select_option("#ai-audience-sel", "expert")
        latex_reply = (
            "### Technical Summary\n"
            "Using $$ET_c = K_c \\times ET_0 = 5.40\\ \\text{mm/day}$$ and \\(I_g = \\frac{I_n}{E_a}\\), "
            "crop demand is **6,353 L/day** (`127 L/palm/day`). Modeled \\(\\text{EC}_e \\le 4.0\\ \\text{dS/m}\\) "
            "(3.27 dS/m) indicates low modeled risk, not confirmed field safety.\n---\n"
            "Reference: [FAO-56](https://www.fao.org)."
        )
        separate_spoken = (
            "Estimated daily palm water need is 6,353 litres per day, about 127 litres per palm. "
            "Modeled soil salinity is 3.27 deci-siemens per meter, which is low modeled risk and not confirmed field safety. "
            "Specialist review is required before reducing irrigation."
        )
        page.route(
            "**/api/v1/copilot/chat",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "reply": latex_reply,
                    "spoken_summary": separate_spoken,
                    "mode_used": "llm",
                    "model": "gemini-2.5-flash",
                    "correlation_id": "abc123def456",
                    "latency_ms": 1420.5,
                }),
            ),
        )
        page.fill("#chat-input", "Show me the equations and references")
        page.click("#chat-form button[type='submit']")
        page.wait_for_selector("[data-speak-msg='3']", timeout=10000)

        # Verify simplified green "AI Online" indicator (no raw Gemini model name visible by default);
        # provider, model, latency & correlation ID live inside expandable Technical details!
        live_bar = page.locator(".chat-bubble.assistant .chat-provider-bar").last
        live_badge_txt = live_bar.inner_text()
        assert "AI Online" in live_badge_txt
        assert "gemini-2.5-flash" not in live_badge_txt
        assert "#abc123def456" not in live_badge_txt
        tech_details = page.locator(".chat-bubble.assistant .chat-tech-details").last
        assert tech_details.get_attribute("open") is None
        tech_details.locator("summary").click()
        tech_txt = tech_details.inner_text()
        assert "gemini-2.5-flash" in tech_txt and "1421 ms" in tech_txt and "#abc123def456" in tech_txt

        rendered_text = page.locator(".chat-bubble.assistant .chat-md").last.inner_text()
        rendered_html = page.locator(".chat-bubble.assistant .chat-md").last.inner_html()
        assert "$$" not in rendered_text and "\\times" not in rendered_text and "\\frac" not in rendered_text
        assert "###" not in rendered_text and "**" not in rendered_text
        assert "ETc = Kc × ET₀" in rendered_text
        assert "≤ 4.0 dS/m" in rendered_text
        assert "<strong>6,353 L/day</strong>" in rendered_html
        assert 'class="math-inline" dir="ltr"' in rendered_html
        assert "<hr" in rendered_html

        page.click("[data-speak-msg='3']")
        ai_spoken_sep = page.evaluate("() => window.__spoken[window.__spoken.length - 1]")
        assert "Aria" in (ai_spoken_sep["voiceName"] or ""), f"Expected female voice Aria over Guy, got {ai_spoken_sep['voiceName']}"
        assert "6,353 litres per day" in ai_spoken_sep["text"]
        assert "not confirmed field safety" in ai_spoken_sep["text"].lower()
        assert "specialist" in ai_spoken_sep["text"].lower()
        assert "ECe" not in ai_spoken_sep["text"] and "dS/m" not in ai_spoken_sep["text"]

        # Live real-backend Arabic Practical Guidance & Scientific Analysis round-trip (language switch clears history -> idx 1 & 3)
        page.unroute("**/api/v1/copilot/chat")
        page.locator(".topbar-controls button[data-lang-btn='ar']").click()
        page.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)
        ar_opts = page.locator("#ai-audience-sel option").all_inner_texts()
        assert ar_opts == ["إرشادات عملية", "تحليل علمي"], f"Unexpected AR mode labels: {ar_opts}"
        page.select_option("#ai-audience-sel", "farmer")
        page.fill("#chat-input", "هل مستوى الملوحة آمن للنخيل اليوم؟")
        page.click("#chat-form button[type='submit']")
        page.wait_for_selector("[data-speak-msg='1']", timeout=12000)
        # Verify simplified amber "الإرشاد غير المتصل" (Offline Guidance) indicator in Arabic RTL
        # while distinguishing AI service unavailability from internet disconnection, with details inside expandable section
        ar_fb_badge = page.locator(".chat-bubble.assistant .chat-provider-bar").last.inner_text()
        assert "الإرشاد غير المتصل" in ar_fb_badge
        assert "خدمة الذكاء الاصطناعي غير متاحة" in ar_fb_badge
        assert "gemini" not in ar_fb_badge.lower()
        ar_tech = page.locator(".chat-bubble.assistant .chat-tech-details").last
        ar_tech.locator("summary").click()
        ar_tech_txt = ar_tech.inner_text()
        assert "تفاصيل فنية" in ar_tech_txt and "#" in ar_tech_txt and "متصل بالإنترنت" in ar_tech_txt
        ar_farmer_text = page.locator(".chat-bubble.assistant .chat-md").last.inner_text()
        assert "ECe_ss" not in ar_farmer_text and "FAO-56" not in ar_farmer_text
        assert "سلامة ميدانية مؤكدة" in ar_farmer_text
        page.click("[data-speak-msg='1']")
        ar_spoken = page.evaluate("() => window.__spoken[window.__spoken.length - 1]")
        assert "Fatima" in (ar_spoken["voiceName"] or ""), f"Expected female voice Fatima over Hamdan, got {ar_spoken['voiceName']}"
        assert "6,353" in ar_spoken["text"]
        assert "ليس سلامة ميدانية مؤكدة" in ar_spoken["text"]
        assert "ECe" not in ar_spoken["text"] and "dS/m" not in ar_spoken["text"]

        # Switch to Scientific Analysis in Arabic -> verify RTL-safe math isolation, equations, uncertainty, refs, zero LaTeX
        page.select_option("#ai-audience-sel", "expert")
        page.fill("#chat-input", "اشرح معادلات احتياج المياه والملوحة وتحليل عدم اليقين والمراجع العلمية")
        page.click("#chat-form button[type='submit']")
        page.wait_for_selector("[data-speak-msg='3']", timeout=12000)
        ar_expert_text = page.locator(".chat-bubble.assistant .chat-md").last.inner_text()
        ar_expert_html = page.locator(".chat-bubble.assistant .chat-md").last.inner_html()
        assert "ETc = Kc × ET₀" in ar_expert_text
        assert "Ig = In / (Ea × (1 − LR))" in ar_expert_text
        assert "تحليل عدم اليقين (مونت كارلو)" in ar_expert_text
        assert 'class="math-inline" dir="ltr"' in ar_expert_html
        assert "FAO-56" in ar_expert_text and "FAO-29" in ar_expert_text
        assert "$$" not in ar_expert_text and "\\times" not in ar_expert_text and "\\frac" not in ar_expert_text
        d_ctx.close()

        # --- 2. MOBILE ARABIC RTL (390x844 touch emulation) ---
        m_ctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=2,
        )
        mpage = m_ctx.new_page()
        mpage.on("pageerror", lambda err: errors.append(f"mobile pageerror: {err}"))
        mpage.add_init_script(MOCK_VOICES_SCRIPT)
        mpage.goto(f"{voice_server}/app", wait_until="networkidle")
        mpage.wait_for_selector(".kpi-value-pill", timeout=12000)

        mpage.locator(".mobile-bar button[data-lang-btn='ar']").tap()
        mpage.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)
        mpage.locator("#btn-home-speak").tap()

        home_ar = mpage.evaluate("() => window.__spoken[window.__spoken.length - 1]")
        assert "Fatima" in (home_ar["voiceName"] or ""), f"Expected natural UAE Arabic voice Fatima, got {home_ar['voiceName']}"
        assert home_ar["lang"] == "ar-AE"
        assert abs(home_ar["rate"] - 0.92) < 0.01
        assert "6,353" in home_ar["text"] and "لتر يومياً" in home_ar["text"]
        assert "مختص" in home_ar["text"] and "تقديرات نموذجية إرشادية" in home_ar["text"]
        assert "ECe" not in home_ar["text"] and "dS/m" not in home_ar["text"]

        # Verify mobile Arabic RTL Scientific Analysis has 0px horizontal overflow with isolated LTR equations
        mpage.locator(".bottom-nav button[data-page='assistant']").tap()
        mpage.wait_for_selector("#ai-audience-sel", timeout=8000)
        mpage.select_option("#ai-audience-sel", "expert")
        mpage.fill("#chat-input", "اشرح معادلات احتياج المياه والملوحة وتحليل عدم اليقين")
        mpage.locator("#chat-form button[type='submit']").tap()
        mpage.wait_for_selector("[data-speak-msg='1']", timeout=12000)
        overflow_px = mpage.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
        assert overflow_px <= 1, f"Mobile AR RTL Scientific Analysis overflow: {overflow_px}px"
        m_ctx.close()

        # --- 3. GRACEFUL FALLBACK WHEN speechSynthesis IS UNSUPPORTED ---
        fb_ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        fb_page = fb_ctx.new_page()
        fb_page.on("pageerror", lambda err: errors.append(f"fallback pageerror: {err}"))
        fb_page.add_init_script("(() => { delete window.speechSynthesis; })();")
        fb_page.goto(f"{voice_server}/app", wait_until="networkidle")
        fb_page.wait_for_selector("#btn-home-speak", timeout=12000)
        assert fb_page.is_disabled("#btn-home-speak")
        assert fb_page.is_disabled("#btn-home-speak")
        fb_ctx.close()

        browser.close()

    assert errors == [], f"Voice natural E2E errors: {errors}"


@pytest.mark.e2e
def test_optional_gemini_tts_on_demand_caching_controls_and_automatic_fallback(voice_server: str):
    """Verify Gemini TTS is strictly on-demand, caches synthetic demo clips, supports Pause/Resume/Stop,
    and automatically falls back to natural female browser SpeechSynthesis on HTTP 429 or API errors."""
    import base64
    import struct
    from app.tts import pcm_to_wav_bytes

    tiny_wav_b64 = base64.b64encode(pcm_to_wav_bytes(struct.pack("<240h", *([0] * 240)))).decode("ascii")
    errors: list[str] = []
    tts_requests: list[dict] = []

    audio_mock_script = MOCK_VOICES_SCRIPT + """
(() => {
  window.__audioEvents = [];
  class MockAudio {
    constructor(src) {
      this.src = src;
      this.paused = true;
      this.currentTime = 0;
      this.onended = null;
      this.onerror = null;
      window.__audioEvents.push({ type: 'created', src });
    }
    play() {
      this.paused = false;
      window.__audioEvents.push({ type: 'play' });
      return Promise.resolve();
    }
    pause() {
      this.paused = true;
      window.__audioEvents.push({ type: 'pause' });
    }
  }
  Object.defineProperty(window, 'Audio', { value: MockAudio, configurable: true, writable: true });
})();"""

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1280, "height": 860})
        page = ctx.new_page()
        page.on("pageerror", lambda err: errors.append(f"tts pageerror: {err}"))
        page.add_init_script(audio_mock_script)

        # Advertise Gemini TTS ready via status mock
        page.route(
            "**/api/v1/tts/status",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "enabled": True,
                    "provider": "gemini",
                    "model": "gemini-3.8-flash-lite-tts",
                    "voice_en": "Sulafat",
                    "voice_ar": "Sulafat",
                    "api_key_configured": True,
                    "ready": True,
                    "browser_fallback_available": True,
                    "private_farm_requires_consent": True,
                }),
            ),
        )

        # First call succeeds with Gemini WAV; subsequent call (different text on Assistant) returns HTTP 429 rate-limit
        def tts_route(route):
            payload = json.loads(route.request.post_data or "{}")
            tts_requests.append(payload)
            if len(tts_requests) == 1:
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({
                        "mode_used": "gemini_tts",
                        "fallback_reason": None,
                        "provider": "gemini",
                        "model": "gemini-3.8-flash-lite-tts",
                        "voice_name": "Sulafat",
                        "lang": payload.get("lang", "en"),
                        "cached": False,
                        "mime_type": "audio/wav",
                        "audio_base64": tiny_wav_b64,
                        "spoken_text": payload.get("text", ""),
                    }),
                )
            else:
                route.fulfill(
                    status=429,
                    content_type="application/json",
                    body=json.dumps({"detail": "TTS rate limit exceeded"}),
                )

        page.route("**/api/v1/tts/synthesize", tts_route)

        page.goto(f"{voice_server}/app", wait_until="networkidle")
        page.wait_for_selector("#btn-home-speak", timeout=12000)

        # 1. STRICT ON-DEMAND CHECK: zero TTS requests before user presses Listen!
        assert len(tts_requests) == 0

        # 2. Press Listen on Home -> calls Gemini TTS once, plays audio, switches single button to "Stop audio"
        page.click("#btn-home-speak")
        page.wait_for_function("() => window.__audioEvents.some(e => e.type === 'play')", timeout=8000)
        assert len(tts_requests) == 1
        assert tts_requests[0]["source_kind"] == "synthetic_demo"
        assert "6,353" in tts_requests[0]["text"]
        assert "specialist" in tts_requests[0]["text"].lower()
        assert page.get_attribute("#btn-home-speak", "data-tts-state") == "playing"
        assert "Stop audio" in page.inner_text("#btn-home-speak")

        # Click same button to stop playback -> returns to idle
        page.click("#btn-home-speak")
        assert page.get_attribute("#btn-home-speak", "data-tts-state") == "idle"
        assert "Listen to today's summary" in page.inner_text("#btn-home-speak")

        # 3. Press Listen a SECOND time for same synthetic demo -> served from client cache (NO extra API call!)
        page.click("#btn-home-speak")
        page.wait_for_function(
            "() => window.__audioEvents.filter(e => e.type === 'created').length >= 2",
            timeout=8000,
        )
        assert len(tts_requests) == 1, f"Expected synthetic demo audio cache hit, got {len(tts_requests)} calls"
        assert "cached" in page.locator("#home-voice-status").inner_text().lower()
        page.click("#btn-home-speak")

        # 4. On AI Assistant, HTTP 429 rate-limit automatically falls back to natural female browser voice (Aria)
        page.click("#desktop-nav button[data-page='assistant']")
        page.wait_for_selector("#chat-input", timeout=8000)
        page.fill("#chat-input", "Is the salt level safe for my palms?")
        page.click("#chat-form button[type='submit']")
        page.wait_for_selector("[data-speak-msg='1']", timeout=12000)
        # Still only 1 TTS call before user presses Listen on the assistant message!
        assert len(tts_requests) == 1

        page.click("[data-speak-msg='1']")
        page.wait_for_function("() => window.__spoken.length >= 1", timeout=8000)
        assert len(tts_requests) == 2
        fb_spoken = page.evaluate("() => window.__spoken[window.__spoken.length - 1]")
        assert "Aria" in (fb_spoken["voiceName"] or ""), f"Expected female fallback voice Aria, got {fb_spoken['voiceName']}"
        assert "6,353" in fb_spoken["text"]
        assert "rate limit" in page.locator("#chat-voice-status").inner_text().lower()

        ctx.close()

        # --- 5. REGRESSION: Real Chromium stop ('interrupted') NEVER shows 'Voice playback unavailable',
        # AND mobile Safari NotAllowedError shows 'Tap to play' instead of failing! ---
        inter_ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ipage = inter_ctx.new_page()
        ipage.on("pageerror", lambda err: errors.append(f"interrupted pageerror: {err}"))
        ipage.add_init_script("""(() => {
          let lastUtter = null;
          window.__playCalls = 0;
          const synthMock = {
            getVoices: () => [{ name: 'Microsoft Aria Online (Natural) - English (United States)', lang: 'en-US', localService: false, default: true }],
            addEventListener: () => {},
            speak: (u) => { lastUtter = u; if (u.onstart) u.onstart(); },
            cancel: () => { if (lastUtter && lastUtter.onerror) { lastUtter.onerror({ error: 'interrupted' }); lastUtter = null; } },
          };
          class MockUtterance { constructor(t) { this.text = t; this.lang = ''; this.rate = 1; this.pitch = 1; this.volume = 1; this.voice = null; } }
          class BlockedOnceAudio {
            constructor(src) { this.src = src; this.paused = true; this.currentTime = 0; }
            play() {
              window.__playCalls += 1;
              if (window.__playCalls === 1) {
                const e = new Error('Autoplay gesture expired');
                e.name = 'NotAllowedError';
                return Promise.reject(e);
              }
              this.paused = false;
              return Promise.resolve();
            }
            pause() { this.paused = true; }
          }
          Object.defineProperty(window, 'SpeechSynthesisUtterance', { value: MockUtterance, configurable: true, writable: true });
          Object.defineProperty(window, 'speechSynthesis', { value: synthMock, configurable: true, writable: true });
          Object.defineProperty(window, 'Audio', { value: BlockedOnceAudio, configurable: true, writable: true });
        })();""")
        ipage.goto(f"{voice_server}/app", wait_until="networkidle")
        ipage.wait_for_selector("#btn-home-speak", timeout=12000)

        # Listen -> Stop fires 'interrupted' -> status MUST stay hidden (never 'Voice playback unavailable')!
        ipage.locator("#btn-home-speak").tap()
        ipage.locator("#btn-home-speak").tap()
        assert ipage.locator("#home-voice-status").is_hidden(), (
            f"Stop/interrupted should never show error: {ipage.locator('#home-voice-status').inner_text()!r}"
        )

        # Now enable Gemini TTS and verify NotAllowedError shows 'Tap to play' instead of failing, and tapping plays!
        ipage.route(
            "**/api/v1/tts/synthesize",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "mode_used": "gemini_tts",
                    "mime_type": "audio/wav",
                    "audio_base64": tiny_wav_b64,
                    "cached": False,
                }),
            ),
        )
        ipage.evaluate("() => { /* simulate server-enabled Gemini TTS */ }")
        # Reload with tts/status ready=true to verify mobile NotAllowedError recovery
        ipage.route(
            "**/api/v1/tts/status",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"enabled": True, "ready": True, "api_key_configured": True, "browser_fallback_available": True}),
            ),
        )
        ipage.goto(f"{voice_server}/app", wait_until="networkidle")
        ipage.wait_for_selector("#btn-home-speak", timeout=12000)
        ipage.locator("#btn-home-speak").tap()
        ipage.wait_for_function(
            "() => document.getElementById('btn-home-speak')?.getAttribute('data-tts-state') === 'autoplay_blocked'",
            timeout=8000,
        )
        assert "Tap to play" in ipage.locator("#btn-home-speak").inner_text()
        assert "tap Play" in ipage.locator("#home-voice-status").inner_text()
        ipage.locator("#btn-home-speak").tap()
        assert ipage.evaluate("() => window.__playCalls") >= 2
        assert "Stop audio" in ipage.locator("#btn-home-speak").inner_text()
        inter_ctx.close()

        # --- 6. VOICE SELECTION (Charon / Aoede / Sulafat), VOICE PREVIEW & STRICT ARABIC NON-ENGLISH GUARD ---
        vp_ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        vpage = vp_ctx.new_page()
        vpage.on("pageerror", lambda err: errors.append(f"voice-preview pageerror: {err}"))
        # Browser with ONLY English voices (zero Arabic voices) to verify strict Arabic non-English guard!
        vpage.add_init_script("""(() => {
          window.__spokenEnOnly = [];
          window.__audioPlayedInline = [];
          const synthMock = {
            getVoices: () => [
              { name: 'Microsoft Zira - English (United States)', lang: 'en-US', localService: true, default: true },
              { name: 'Microsoft Aria Online (Natural) - English (United States)', lang: 'en-US', localService: false, default: false },
            ],
            addEventListener: () => {},
            cancel: () => {},
            speak: (u) => { window.__spokenEnOnly.push({ text: u.text, lang: u.lang, voice: u.voice ? u.voice.name : null }); },
          };
          class MockUtterance { constructor(t) { this.text = t; this.lang = ''; this.rate = 1; this.pitch = 1; this.volume = 1; this.voice = null; } }
          class InlineAudio {
            constructor(src) { this.src = src || ''; this.playsInline = false; this.paused = true; this.currentTime = 0; }
            play() { this.paused = false; window.__audioPlayedInline.push({ src: this.src, playsInline: this.playsInline }); return Promise.resolve(); }
            pause() { this.paused = true; }
          }
          Object.defineProperty(window, 'SpeechSynthesisUtterance', { value: MockUtterance, configurable: true, writable: true });
          Object.defineProperty(window, 'speechSynthesis', { value: synthMock, configurable: true, writable: true });
          Object.defineProperty(window, 'Audio', { value: InlineAudio, configurable: true, writable: true });
        })();""")

        preview_payloads: list[dict] = []
        vpage.route(
            "**/api/v1/tts/status",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "enabled": True,
                    "ready": True,
                    "api_key_configured": True,
                    "model": "gemini-2.5-flash-preview-tts",
                    "default_voice": "Charon",
                    "available_voices": [
                        {"id": "Charon", "label_en": "Charon — Calm, informative advisor", "label_ar": "شارون — مستشار هادئ وواضح"},
                        {"id": "Aoede", "label_en": "Aoede — Warm, expressive advisor", "label_ar": "آويدي — مستشارة دافئة ومعبّرة"},
                        {"id": "Sulafat", "label_en": "Sulafat — Warm, reassuring advisor", "label_ar": "سلافات — مستشارة دافئة ومطمئنة"},
                    ],
                    "browser_fallback_available": True,
                    "arabic_english_voice_blocked": True,
                }),
            ),
        )
        vpage.route(
            "**/api/v1/tts/preview",
            lambda route: (
                preview_payloads.append(json.loads(route.request.post_data or "{}")),
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({
                        "mode_used": "gemini_tts",
                        "voice_name": json.loads(route.request.post_data or "{}").get("voice_name", "Charon"),
                        "mime_type": "audio/wav",
                        "audio_base64": tiny_wav_b64,
                        "cached": False,
                    }),
                ),
            )[-1],
        )

        vpage.goto(f"{voice_server}/app", wait_until="networkidle")
        vpage.wait_for_selector("#home-voice-select", timeout=12000)

        # Verify all 3 voices present, Charon default, 0px mobile overflow, and preview calls /tts/preview with selected voice
        voice_vals = vpage.locator("#home-voice-select option").evaluate_all("els => els.map(e => e.value)")
        assert voice_vals == ["Charon", "Aoede", "Sulafat"]
        assert vpage.locator("#home-voice-select").input_value() == "Charon"
        assert vpage.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)") <= 1

        vpage.select_option("#home-voice-select", "Aoede")
        vpage.locator("#btn-home-voice-preview").tap()
        vpage.wait_for_function("() => window.__audioPlayedInline.length >= 1", timeout=8000)
        assert preview_payloads[-1] == {"lang": "en", "voice_name": "Aoede"}
        assert vpage.evaluate("() => window.__audioPlayedInline[0].playsInline") is True

        # Switch to Arabic with server TTS disabled -> MUST refuse English system voice for Arabic (0 speak calls!)
        vpage.unroute("**/api/v1/tts/status")
        vpage.route(
            "**/api/v1/tts/status",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"enabled": False, "ready": False, "api_key_configured": False, "browser_fallback_available": True}),
            ),
        )
        vpage.goto(f"{voice_server}/app", wait_until="networkidle")
        vpage.wait_for_selector("#home-voice-select", timeout=12000)
        # Persisted voice selection survives reload
        assert vpage.locator("#home-voice-select").input_value() == "Aoede"
        vpage.locator(".mobile-bar button[data-lang-btn='ar']").tap()
        vpage.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)
        assert vpage.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)") <= 1
        vpage.locator("#btn-home-speak").tap()
        assert vpage.evaluate("() => window.__spokenEnOnly.length") == 0, "English voice MUST NEVER speak Arabic!"
        assert vpage.evaluate("() => window.__oasisguardVoiceDiag && window.__oasisguardVoiceDiag.code") == "arabic_voice_unavailable"
        assert "لن يُقرأ النص العربي بصوت إنجليزي" in vpage.locator("#home-voice-status").inner_text()

        # --- 7. ARABIC ASSISTANT CLOUD QUOTA FALLBACK + RAPID VOICE/LANGUAGE SWITCHING + TOOLBAR PAUSE/STOP ---
        vpage.unroute("**/api/v1/tts/status")
        vpage.route(
            "**/api/v1/tts/status",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "enabled": True,
                    "ready": True,
                    "api_key_configured": True,
                    "model": "gemini-2.5-flash-preview-tts",
                    "default_voice": "Charon",
                    "browser_fallback_available": True,
                    "arabic_english_voice_blocked": True,
                }),
            ),
        )
        synth_payloads: list[dict] = []
        vpage.route(
            "**/api/v1/tts/synthesize",
            lambda route: (
                synth_payloads.append(json.loads(route.request.post_data or "{}")),
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({
                        "mode_used": "browser_fallback",
                        "audio_origin": "device_browser_tts",
                        "content_kind": "dynamic_answer",
                        "fallback_category": "quota_exceeded",
                        "fallback_reason": "Gemini TTS returned HTTP 429 (quota exceeded).",
                        "audio_base64": None,
                    }),
                ),
            )[-1],
        )
        vpage.goto(f"{voice_server}/?page=assistant", wait_until="networkidle")
        vpage.wait_for_selector("#chat-voice-select", timeout=12000)
        # Switch to Arabic, ask a question, press Listen -> cloud 429 falls back, English voice stays BLOCKED (0 calls),
        # and user sees the accurate Arabic cloud rate-limit explanation (not a bare missing-device-voice warning)!
        vpage.locator(".mobile-bar button[data-lang-btn='ar']").tap()
        vpage.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)
        vpage.fill("#chat-input", "هل يمكنني خفض الري اليوم؟")
        vpage.locator("#chat-form button[type='submit']").tap()
        vpage.wait_for_selector("[data-speak-msg='1']", timeout=12000)
        vpage.locator("[data-speak-msg='1']").tap()
        vpage.wait_for_function(
            "() => (document.getElementById('chat-voice-status')?.innerText || '').includes('حد الاستخدام المجاني')",
            timeout=8000,
        )
        assert synth_payloads[-1]["content_kind"] == "dynamic_answer"
        assert vpage.evaluate("() => window.__spokenEnOnly.length") == 0
        # Rapid voice switch + single state-aware toolbar Preview -> Playing ("إيقاف الصوت") -> Stop -> Idle ("معاينة الصوت")
        vpage.select_option("#chat-voice-select", "Sulafat")
        vpage.locator("#btn-chat-voice-preview").tap()
        vpage.wait_for_function(
            "() => document.getElementById('btn-chat-voice-preview')?.getAttribute('data-tts-state') === 'playing'",
            timeout=8000,
        )
        assert "إيقاف الصوت" in vpage.locator("#btn-chat-voice-preview").inner_text()
        vpage.locator("#btn-chat-voice-preview").tap()
        vpage.wait_for_function(
            "() => document.getElementById('btn-chat-voice-preview')?.getAttribute('data-tts-state') === 'idle'",
            timeout=8000,
        )
        assert "معاينة الصوت" in vpage.locator("#btn-chat-voice-preview").inner_text()
        vp_ctx.close()
        browser.close()

    assert errors == [], f"Gemini TTS E2E errors: {errors}"
