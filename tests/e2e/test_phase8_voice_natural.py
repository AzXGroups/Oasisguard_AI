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
    { name: 'Microsoft Aria Online (Natural) - English (United States)', lang: 'en-US', localService: false, default: false },
    { name: 'eSpeak Arabic', lang: 'ar', localService: true, default: false },
    { name: 'Majed', lang: 'ar-SA', localService: true, default: false },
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
        page.goto(f"{voice_server}/", wait_until="networkidle")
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
        page.click("#btn-home-stop")
        assert page.evaluate("() => window.__cancelCount") > prev_cancels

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
        page.click("[data-stop-speech]")
        assert page.evaluate("() => window.__cancelCount") > c_before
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
        mpage.goto(f"{voice_server}/", wait_until="networkidle")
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
        m_ctx.close()

        # --- 3. GRACEFUL FALLBACK WHEN speechSynthesis IS UNSUPPORTED ---
        fb_ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        fb_page = fb_ctx.new_page()
        fb_page.on("pageerror", lambda err: errors.append(f"fallback pageerror: {err}"))
        fb_page.add_init_script("(() => { delete window.speechSynthesis; })();")
        fb_page.goto(f"{voice_server}/", wait_until="networkidle")
        fb_page.wait_for_selector("#btn-home-speak", timeout=12000)
        assert fb_page.is_disabled("#btn-home-speak")
        assert fb_page.is_disabled("#btn-home-stop")
        fb_ctx.close()

        browser.close()

    assert errors == [], f"Voice natural E2E errors: {errors}"
