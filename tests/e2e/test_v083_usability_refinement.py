"""Regression tests for v0.8.3 usability refinements (U04).

Covers:
- Sequential actual-stage loading indicators (EN & AR RTL) without artificial delays
- Impossible vs. unusual-but-valid field validation on My Farm (Desktop & Mobile)
- Inline field highlighting, error/warning messages beside inputs, and input retention on failure
- Preservation of scientific decimal inputs (ET0=3.77), landing page (/), and mobile RTL zero overflow
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright
import pytest
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
PORT = 8031
BASE_URL = f"http://127.0.0.1:{PORT}"


@pytest.fixture(scope="module")
def usability_server(tmp_path_factory):
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join([str(REPO_ROOT / "src"), str(REPO_ROOT / "backend")])
    env["NO_PROXY"] = "127.0.0.1,localhost,::1"
    env["OASISGUARD_PUBLIC_DEMO_MODE"] = "true"
    env["OASISGUARD_DATABASE_PATH"] = str(tmp_path_factory.mktemp("u04_db") / "u04.db")

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:create_app",
            "--factory",
            "--app-dir",
            str(REPO_ROOT / "backend"),
            "--host",
            "127.0.0.1",
            "--port",
            str(PORT),
        ],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    sess = requests.Session()
    sess.trust_env = False
    for _ in range(40):
        try:
            if sess.get(f"{BASE_URL}/api/v1/health", timeout=2).status_code == 200:
                break
        except Exception:
            pass
        time.sleep(0.25)
    yield BASE_URL
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        proc.kill()


@pytest.mark.e2e
def test_sequential_loading_and_two_tier_validation_en_ar_desktop_mobile(usability_server: str):
    errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # 1. Desktop EN (1440x900)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        page.add_init_script("""
          window.__ttsTransitions = [];
          const obs = new MutationObserver((muts) => {
            for (const m of muts) {
              if (m.type === 'attributes' && m.attributeName === 'data-tts-state' && m.target) {
                window.__ttsTransitions.push({
                  key: m.target.getAttribute('data-tts-key'),
                  state: m.target.getAttribute('data-tts-state'),
                  text: (m.target.textContent || '').trim(),
                });
              }
            }
          });
          document.addEventListener('DOMContentLoaded', () => {
            obs.observe(document.body, { subtree: true, attributes: true, attributeFilter: ['data-tts-state'] });
          });
        """)

        # Verify landing page is preserved at /
        page.goto(f"{usability_server}/", wait_until="networkidle")
        assert "Every drop" in page.inner_text("h1")

        # Navigate to /app and My Farm
        page.goto(f"{usability_server}/app?page=my_farm", wait_until="networkidle")
        page.wait_for_selector("#farm-config-form", timeout=12000)

        # Enter impossible values + keep custom valid baseline
        page.fill("#cfg-area", "0")
        page.fill("#cfg-trees", "12.5")
        page.fill("#cfg-et0", "45")
        page.fill("#cfg-base", "8256")

        analyze_requests: list[dict] = []
        page.on(
            "request",
            lambda req: analyze_requests.append(req.post_data_json) if req.url.endswith("/api/v1/analyze") else None,
        )

        page.click('#farm-config-form button[type="submit"]')
        page.wait_for_selector("#farm-validation-summary:not([hidden])", timeout=3000)

        # Must block /api/v1/analyze, highlight invalid fields, show inline messages, and retain values
        assert analyze_requests == [], f"Invalid form should not call /analyze: {analyze_requests}"
        assert "field-invalid" in (page.locator("#cfg-area").locator("..").get_attribute("class") or "")
        assert page.get_attribute("#cfg-area", "aria-invalid") == "true"
        assert "greater than 0" in page.inner_text("#cfg-area-feedback")
        assert "whole number" in page.inner_text("#cfg-trees-feedback")
        assert "between 0 and 30" in page.inner_text("#cfg-et0-feedback")
        assert page.input_value("#cfg-area") == "0"
        assert page.input_value("#cfg-trees") == "12.5"
        assert page.input_value("#cfg-et0") == "45"
        assert page.input_value("#cfg-base") == "8256"

        # Now enter unusual-but-valid values (area=50, trees=10, et0=3.77 decimal, ec=18)
        page.fill("#cfg-area", "50")
        page.fill("#cfg-trees", "10")
        page.fill("#cfg-et0", "3.77")
        page.fill("#cfg-ec", "18")

        assert "field-warning" in (page.locator("#cfg-area").locator("..").get_attribute("class") or "")
        assert "Unusual but valid" in page.inner_text("#cfg-area-feedback")
        assert "Extreme salinity" in page.inner_text("#cfg-ec-feedback")
        assert page.get_attribute("#cfg-area", "aria-invalid") is None

        # Delay /api/v1/analyze briefly in browser route to observe real "Calculating water requirements…" stage
        def _slow_analyze(route):
            time.sleep(0.35)
            route.continue_()

        page.route("**/api/v1/analyze", _slow_analyze)
        page.click('#farm-config-form button[type="submit"]')
        page.wait_for_function(
            "() => document.getElementById('loading-bar')?.getAttribute('data-loading-stage') === 'calculating'",
            timeout=5000,
        )
        assert "Calculating water requirements" in page.inner_text("#loading-bar")
        page.wait_for_function(
            "() => document.getElementById('loading-bar')?.hidden === true",
            timeout=8000,
        )
        page.unroute("**/api/v1/analyze")
        assert len(analyze_requests) == 1
        assert analyze_requests[0]["et0_mm_per_day"] == 3.77
        assert analyze_requests[0]["area_m2"] == 50
        ctx.close()

        # 2. Mobile Arabic RTL (390x844)
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
        mpage = mctx.new_page()
        mpage.on("pageerror", lambda e: errors.append(f"mobile pageerror: {e}"))
        mpage.goto(f"{usability_server}/app?page=my_farm", wait_until="networkidle")
        mpage.wait_for_selector("#farm-config-form", timeout=12000)

        mpage.locator("button[data-lang-btn='ar']:visible").first.click()
        mpage.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)

        mpage.fill("#cfg-area", "-5")
        mpage.click('#farm-config-form button[type="submit"]')
        mpage.wait_for_selector("#cfg-area-feedback.is-error", timeout=3000)
        assert "أكبر من 0" in mpage.inner_text("#cfg-area-feedback")
        assert mpage.input_value("#cfg-area") == "-5"
        assert mpage.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")

        # Verify mobile touch scroll still works on My Farm with validation messages visible
        cdp = mctx.new_cdp_session(mpage)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 195, "y": 540}]})
        for y in range(515, 180, -25):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 195, "y": y}]})
            time.sleep(0.015)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        time.sleep(0.3)
        assert mpage.evaluate("() => window.scrollY") > 100
        mctx.close()

        # 3. Preserve unsaved farm form values and validation state across EN -> AR -> EN switching
        lctx = browser.new_context(viewport={"width": 1280, "height": 800})
        lpage = lctx.new_page()
        lpage.on("pageerror", lambda e: errors.append(f"lang-preserve pageerror: {e}"))
        lpage.goto(f"{usability_server}/app?page=my_farm", wait_until="networkidle")
        lpage.wait_for_selector("#farm-config-form", timeout=12000)

        lpage.fill("#cfg-area", "0")
        lpage.fill("#cfg-trees", "12.5")
        lpage.fill("#cfg-base", "8256")
        lpage.fill("#cfg-ec", "18")
        lpage.check("#cfg-drainage")
        lpage.click('#farm-config-form button[type="submit"]')
        lpage.wait_for_selector("#farm-validation-summary:not([hidden])", timeout=3000)

        # Switch EN -> AR
        lpage.locator("button[data-lang-btn='ar']:visible").first.click()
        lpage.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)
        assert lpage.input_value("#cfg-area") == "0"
        assert lpage.input_value("#cfg-trees") == "12.5"
        assert lpage.input_value("#cfg-base") == "8256"
        assert lpage.input_value("#cfg-ec") == "18"
        assert lpage.is_checked("#cfg-drainage") is True
        assert lpage.get_attribute("#cfg-area", "aria-invalid") == "true"
        assert "أكبر من 0" in lpage.inner_text("#cfg-area-feedback")
        assert "ملوحة مرتفعة جداً" in lpage.inner_text("#cfg-ec-feedback")
        assert not lpage.locator("#farm-validation-summary").get_attribute("hidden")

        # Switch AR -> EN
        lpage.locator("button[data-lang-btn='en']:visible").first.click()
        lpage.wait_for_function("() => document.documentElement.dir === 'ltr'", timeout=8000)
        assert lpage.input_value("#cfg-area") == "0"
        assert lpage.input_value("#cfg-trees") == "12.5"
        assert lpage.input_value("#cfg-base") == "8256"
        assert lpage.input_value("#cfg-ec") == "18"
        assert lpage.is_checked("#cfg-drainage") is True
        assert lpage.get_attribute("#cfg-area", "aria-invalid") == "true"
        assert "greater than 0" in lpage.inner_text("#cfg-area-feedback")
        assert "Extreme salinity" in lpage.inner_text("#cfg-ec-feedback")
        lctx.close()

        browser.close()

    assert errors == [], f"v0.8.3 usability test errors: {errors}"


@pytest.mark.e2e
def test_single_state_aware_audio_button_home_assistant_previews_en_ar(usability_server: str):
    """Verify one state-aware playback button across Home, AI Assistant, and Voice Previews (EN & AR)."""
    import base64
    import io
    import json
    import wave

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(b"\x00\x00" * 24000)  # 1.0s silent WAV
    wav_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    errors: list[str] = []
    tts_calls: list[dict] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1280, "height": 840})
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        page.add_init_script("""
          window.__ttsTransitions = [];
          const obs = new MutationObserver((muts) => {
            for (const m of muts) {
              if (m.type === 'attributes' && m.attributeName === 'data-tts-state' && m.target) {
                window.__ttsTransitions.push({
                  key: m.target.getAttribute('data-tts-key'),
                  state: m.target.getAttribute('data-tts-state'),
                  text: (m.target.textContent || '').trim(),
                });
              }
            }
          });
          document.addEventListener('DOMContentLoaded', () => {
            obs.observe(document.body, { subtree: true, attributes: true, attributeFilter: ['data-tts-state'] });
          });
        """)

        page.route(
            "**/api/v1/tts/status",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(
                    {
                        "enabled": True,
                        "ready": True,
                        "default_voice": "Charon",
                        "cache_schema_version": "v3-clean-in-math",
                        "available_voices": [
                            {"id": "Charon", "label_en": "Charon — Calm, informative advisor", "label_ar": "شارون — مستشار هادئ وواضح"},
                        ],
                    }
                ),
            ),
        )

        def _mock_tts(route):
            body = json.loads(route.request.post_data or "{}")
            tts_calls.append({"url": route.request.url, **body})
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(
                    {
                        "mode_used": "gemini_tts",
                        "audio_origin": "live_cloud_tts",
                        "voice_name": body.get("voice_name", "Charon"),
                        "audio_base64": wav_b64,
                        "mime_type": "audio/wav",
                        "cached": False,
                    }
                ),
            )

        page.route("**/api/v1/tts/synthesize", _mock_tts)
        page.route("**/api/v1/tts/preview", _mock_tts)

        page.goto(f"{usability_server}/app", wait_until="networkidle")
        page.wait_for_selector("#btn-home-speak", timeout=12000)

        # Single button only (no separate Pause/Stop buttons)
        assert page.locator("#btn-home-pause").count() == 0
        assert page.locator("#btn-home-stop").count() == 0
        assert "Listen to today's summary" in page.inner_text("#btn-home-speak")
        assert page.get_attribute("#btn-home-speak", "data-tts-state") == "idle"

        # 1. Home summary: Idle -> Loading ("Preparing audio…") -> Playing ("Stop audio") -> Stop -> Idle
        page.click("#btn-home-speak")
        page.wait_for_function(
            "() => document.getElementById('btn-home-speak')?.getAttribute('data-tts-state') === 'playing'",
            timeout=8000,
        )
        assert any(
            t["key"] == "home_summary" and t["state"] == "loading" and "Preparing audio" in t["text"]
            for t in page.evaluate("() => window.__ttsTransitions")
        )
        assert "Stop audio" in page.inner_text("#btn-home-speak")
        assert tts_calls[-1]["voice_name"] == "Charon"

        # Click same button to stop -> returns to Idle
        page.click("#btn-home-speak")
        assert page.get_attribute("#btn-home-speak", "data-tts-state") == "idle"
        assert "Listen to today's summary" in page.inner_text("#btn-home-speak")

        # Second click uses client cache (no extra /tts/synthesize call) and returns to Idle when finished
        before_count = len(tts_calls)
        page.click("#btn-home-speak")
        assert page.get_attribute("#btn-home-speak", "data-tts-state") == "playing"
        assert len(tts_calls) == before_count
        page.wait_for_function(
            "() => document.getElementById('btn-home-speak')?.getAttribute('data-tts-state') === 'idle'",
            timeout=5000,
        )

        # 2. Home Voice Preview: Idle -> Loading -> Playing -> Stop -> Idle
        assert "Preview voice" in page.inner_text("#btn-home-voice-preview")
        page.click("#btn-home-voice-preview")
        page.wait_for_function(
            "() => document.getElementById('btn-home-voice-preview')?.getAttribute('data-tts-state') === 'playing'",
            timeout=8000,
        )
        assert any(
            t["key"] == "home_preview" and t["state"] == "loading" and "Preparing audio" in t["text"]
            for t in page.evaluate("() => window.__ttsTransitions")
        )
        assert "Stop audio" in page.inner_text("#btn-home-voice-preview")
        page.click("#btn-home-voice-preview")
        assert page.get_attribute("#btn-home-voice-preview", "data-tts-state") == "idle"

        # 3. AI Assistant (Arabic RTL): toolbar preview + message Listen button
        page.locator("button[data-lang-btn='ar']:visible").first.click()
        page.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)
        assert "استمع لملخص اليوم" in page.inner_text("#btn-home-speak")

        # Rapid language-switch safety: start Home audio in AR then switch back to EN while playing
        page.click("#btn-home-speak")
        page.wait_for_function(
            "() => document.getElementById('btn-home-speak')?.getAttribute('data-tts-state') === 'playing'",
            timeout=8000,
        )
        page.locator("button[data-lang-btn='en']:visible").first.click()
        page.wait_for_function("() => document.documentElement.dir === 'ltr'", timeout=8000)
        assert page.get_attribute("#btn-home-speak", "data-tts-state") == "idle"

        # Navigate to AI Assistant in Arabic and verify single-button controls
        page.locator("button[data-lang-btn='ar']:visible").first.click()
        page.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)
        page.locator("#desktop-nav button[data-page='assistant']").click()
        page.wait_for_selector("#btn-chat-voice-preview", timeout=8000)
        assert page.locator("#btn-chat-voice-pause").count() == 0
        assert page.locator("#btn-chat-voice-stop").count() == 0

        page.locator("[data-quick-q]").first.click()
        page.wait_for_selector("[data-speak-msg='1']", timeout=12000)
        assert page.locator("[data-pause-speech]").count() == 0
        assert page.locator("[data-stop-speech]").count() == 0
        assert "استمع" in page.inner_text("[data-speak-msg='1']")

        page.click("[data-speak-msg='1']")
        page.wait_for_function(
            "() => document.querySelector(\"[data-speak-msg='1']\")?.getAttribute('data-tts-state') === 'playing'",
            timeout=8000,
        )
        assert any(
            t["key"] == "chat_msg:1" and t["state"] == "loading" and "جارٍ تجهيز الصوت" in t["text"]
            for t in page.evaluate("() => window.__ttsTransitions")
        )
        assert "إيقاف الصوت" in page.inner_text("[data-speak-msg='1']")
        page.click("[data-speak-msg='1']")
        assert page.get_attribute("[data-speak-msg='1']", "data-tts-state") == "idle"
        assert "استمع" in page.inner_text("[data-speak-msg='1']")

        ctx.close()
        browser.close()

    assert errors == [], f"Single-button audio control test errors: {errors}"


@pytest.mark.e2e
def test_judge_home_2025_discoverability_and_savings_context_en_ar(usability_server: str):
    """P0/P1 regression: Home 1-click 2025 comparison entry, panel ordering above VFS, and savings context (EN/AR)."""
    errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1280, "height": 840})
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

        page.goto(f"{usability_server}/app", wait_until="networkidle")
        page.wait_for_selector("#home-hist-2025-card", timeout=12000)

        card_en = page.inner_text("#home-hist-2025-card")
        for token in ("4,380", "2,690", "365", "3,441.8", "21.42%", "Not measured field savings"):
            assert token in card_en, f"Missing expected benchmark token {token!r} in Home 2025 card"

        # 1-click launch from Home -> Simulation (Excess Irrigation 2025 comparison auto-runs)
        page.click("#btn-home-run-2025-excess")
        page.wait_for_selector("#hist-sim-takeaway", timeout=20000)

        # Verify #hist-sim-panel appears ABOVE #virtual-field-station-panel in DOM order
        hist_above_vfs = page.evaluate("""() => {
          const hist = document.getElementById('hist-sim-panel');
          const vfs = document.getElementById('virtual-field-station-panel');
          if (!hist || !vfs) return false;
          return Boolean(hist.compareDocumentPosition(vfs) & Node.DOCUMENT_POSITION_FOLLOWING);
        }""")
        assert hist_above_vfs is True, "Expected #hist-sim-panel to be rendered above #virtual-field-station-panel"

        takeaway_en = page.inner_text("#hist-sim-takeaway")
        for token in ("4,380", "2,690", "365", "3,441.8", "21.42%", "NOT field-measured savings"):
            assert token in takeaway_en, f"Missing {token!r} in #hist-sim-takeaway: {takeaway_en}"

        # P1 savings explanation present on Simulation & Reports
        page.locator("#savings-figures-note summary").click()
        note_en = page.inner_text("#savings-figures-note")
        assert "Daily Best-Feasible" in note_en and "365×day" in note_en

        page.locator("#desktop-nav button[data-page='reports']").click()
        page.wait_for_selector("#pumping-basis-note", timeout=8000)
        assert "365×day" in page.inner_text("#pumping-basis-note")
        assert "distinct from the 365-day seasonal historical weather simulation" in page.inner_text("#pumping-basis-note")

        # Switch to Arabic RTL and check mobile viewport overflow + localized labels
        page.set_viewport_size({"width": 390, "height": 844})
        page.locator("button[data-lang-btn='ar']:visible").first.click()
        page.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)
        assert "تضرب فرق اليوم الواحد" in page.inner_text("#pumping-basis-note")
        assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")

        page.locator("#mobile-nav button[data-page='home']").click()
        page.wait_for_selector("#home-hist-2025-card", timeout=8000)
        assert "4,380" in page.inner_text("#home-hist-2025-card")
        assert "3,441.8" in page.inner_text("#home-hist-2025-card")
        assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")

        # Verify Arabic historical scientific limitation paragraph is translated (not raw English)
        page.locator("#mobile-nav button[data-page='simulation']").click()
        page.wait_for_selector("#hist-sim-scientific-limitation", timeout=10000)
        lim_ar = page.inner_text("#hist-sim-scientific-limitation")
        assert "حالة التوازن المستقر" in lim_ar and "صرف تحت سطحي" in lim_ar
        assert "Daily modeled ECe_ss values" not in lim_ar
        assert "Leaching volumes assume unobstructed" not in lim_ar

        ctx.close()
        browser.close()

    assert errors == [], f"Judge UX discoverability test errors: {errors}"
