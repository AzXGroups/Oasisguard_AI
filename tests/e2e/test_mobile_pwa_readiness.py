"""Phase 7 Playwright Mobile PWA Readiness Suite (Automated Mobile Browser Emulation).

Tests Android Chromium and iOS WebKit mobile emulation (390x844, is_mobile=True, has_touch=True):
- PWA installability metadata, PNG icons, standalone safe-area styling, bilingual install guide
- Service Worker cache audit (ZERO /api/* or credential entries cached)
- Offline mode banner (distinguishing cached content from live data) & online recovery
- Poor connection / API timeout handling (AbortController) + Retry recovery
- Public-demo HttpOnly session expiry recovery (401 -> automatic re-handshake -> success)
- Voice dictation microphone permission-denied graceful text fallback & spoken response trigger

IMPORTANT: All tests in this module run under automated headless mobile browser emulation
(physical_device_tested=False) and do not replace physical Android/iOS hardware verification.
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import time

import pytest
import requests
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
SHOTS_DIR = REPO_ROOT / "docs" / "screenshots" / "v08_mobile_pwa"
API_PORT = 8019
BASE_URL = f"http://127.0.0.1:{API_PORT}"


@pytest.fixture(scope="module")
def mobile_pwa_server(tmp_path_factory):
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = tmp_path_factory.mktemp("pwa_api") / "uvicorn.log"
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
    env["OASISGUARD_DEMO_READ_ONLY_FARMS"] = "false"
    env["OASISGUARD_INTERNAL_API_TOKEN"] = "phase7-s2s-internal-secret"
    env["OASISGUARD_SESSION_SECRET"] = "phase7-hmac-session-secret"
    env["OASISGUARD_PUBLIC_DEMO_WRITE_RATE_LIMIT_RPM"] = "60"
    env["OASISGUARD_PUBLIC_DEMO_SESSION_MINT_RPM"] = "60"
    env["OASISGUARD_DATABASE_PATH"] = str(tmp_path_factory.mktemp("pwa_db") / "pwa_demo.db")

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
            str(API_PORT),
        ],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=log_fp,
        stderr=subprocess.STDOUT,
    )

    sess = requests.Session()
    sess.trust_env = False
    ready = False
    for _ in range(40):
        try:
            r = sess.get(f"{BASE_URL}/api/v1/health", timeout=2)
            if r.status_code == 200:
                ready = True
                break
        except Exception:
            pass
        time.sleep(0.25)

    if not ready:
        proc.terminate()
        log_fp.close()
        pytest.fail("Mobile PWA test server failed to start.")

    yield BASE_URL

    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        proc.kill()
    log_fp.close()
    os.environ.update(saved_proxies)


@pytest.mark.e2e
def test_mobile_pwa_android_chrome_offline_timeout_session_recovery_and_voice(mobile_pwa_server: str):
    """Automated Android Chrome mobile emulation (physical_device_tested=False)."""
    errors: list[str] = []
    expected_net_fault = {"active": False}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=2,
        )
        page = ctx.new_page()
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on(
            "console",
            lambda msg: errors.append(f"console.{msg.type}: {msg.text}")
            if (msg.type == "error" and not expected_net_fault["active"])
            else None,
        )

        # Inject controlled voice mocks before app loads (microphone permission denied + SpeechSynthesis spy)
        page.add_init_script("""(() => {
          window.__spokenUtterances = [];
          if (window.speechSynthesis) {
            window.speechSynthesis.speak = (u) => {
              window.__spokenUtterances.push({ text: u.text, lang: u.lang });
            };
          }
          class MockDeniedSR {
            start() {
              setTimeout(() => {
                if (this.onerror) this.onerror({ error: 'not-allowed' });
                if (this.onend) this.onend();
              }, 30);
            }
          }
          Object.defineProperty(window, 'SpeechRecognition', { value: MockDeniedSR, configurable: true, writable: true });
          Object.defineProperty(window, 'webkitSpeechRecognition', { value: MockDeniedSR, configurable: true, writable: true });
        })();""")

        page.goto(f"{mobile_pwa_server}/app", wait_until="networkidle")
        page.wait_for_selector(".kpi-value-pill", timeout=12000)
        time.sleep(0.5)
        page.screenshot(path=str(SHOTS_DIR / "android_emul_home_en.png"), full_page=False)

        # 1. Verify Service Worker cache contains ONLY static shell assets (ZERO /api/* or secrets)
        cached_urls = page.evaluate("""async () => {
          const keys = await caches.keys();
          const urls = [];
          for (const k of keys) {
            const c = await caches.open(k);
            const reqs = await c.keys();
            reqs.forEach(r => urls.push(r.url));
          }
          return urls;
        }""")
        assert all("/api/" not in u for u in cached_urls), f"API response leaked into SW cache: {cached_urls}"

        # 2. Verify bilingual Android & iOS installation guide on Reports page
        page.locator("#mobile-nav button[data-page='reports']").click()
        page.wait_for_selector("[data-dl='farmer:html']", timeout=8000)
        rep_txt = page.inner_text("#view-root")
        assert "Android (Google Chrome)" in rep_txt and "iPhone / iPad (iOS Safari)" in rep_txt
        page.locator("#view-root .section-stack > .card").nth(1).scroll_into_view_if_needed()
        time.sleep(0.2)
        page.screenshot(path=str(SHOTS_DIR / "android_emul_install_guide_en.png"), full_page=False)

        # 3. Verify Voice Input microphone permission-denied graceful text fallback + spoken AI response
        page.locator("#mobile-nav button[data-page='assistant']").click()
        page.wait_for_selector("#chat-mic-btn", timeout=8000)
        page.click("#chat-mic-btn")
        page.wait_for_selector("#chat-voice-status:not([hidden])", timeout=5000)
        assert "Microphone permission denied" in page.inner_text("#chat-voice-status")

        # Send question via text fallback -> verifies session cookie + CSRF works & assistant reply renders
        page.fill("#chat-input", "How much water do my date palms need today?")
        page.click("#chat-form button[type='submit']")
        page.wait_for_selector(".chat-bubble.assistant", timeout=12000)
        assert "6,353" in page.inner_text(".chat-bubble.assistant")

        # Click Listen button on assistant reply -> verifies SpeechSynthesis invoked
        page.click("[data-speak-msg='1']")
        spoken = page.evaluate("() => window.__spokenUtterances")
        assert len(spoken) >= 1 and "6,353" in spoken[-1]["text"]
        page.screenshot(path=str(SHOTS_DIR / "android_emul_voice_fallback_en.png"), full_page=False)

        # 4. Session expiry recovery: clear HttpOnly cookie -> next protected Copilot call hits 401 -> auto re-mints session -> succeeds!
        expected_net_fault["active"] = True
        ctx.clear_cookies()
        page.fill("#chat-input", "hello")
        page.click("#chat-form button[type='submit']")
        page.wait_for_function("() => document.querySelectorAll('.chat-bubble.assistant').length >= 2", timeout=12000)
        expected_net_fault["active"] = False

        # 5. Offline mode clearly distinguishes cached shell/snapshot from live data & recovers online
        page.locator("#mobile-nav button[data-page='home']").click()
        page.wait_for_selector(".kpi-value-pill", timeout=8000)
        expected_net_fault["active"] = True
        ctx.set_offline(True)
        page.evaluate("() => window.dispatchEvent(new Event('offline'))")
        page.wait_for_selector("#offline-banner:not([hidden])", timeout=5000)
        assert "Offline mode" in page.inner_text("#offline-text")
        assert "CACHED SNAPSHOT (OFFLINE)" in page.inner_text("#status-strip")
        page.evaluate("() => window.scrollTo(0, 0)")
        time.sleep(0.2)
        page.screenshot(path=str(SHOTS_DIR / "android_emul_offline_banner_en.png"), full_page=False)

        ctx.set_offline(False)
        page.evaluate("() => window.dispatchEvent(new Event('online'))")
        page.wait_for_selector("#offline-banner[hidden]", state="attached", timeout=8000)
        expected_net_fault["active"] = False

        # 6. Poor connection / API timeout handling (AbortController) + Retry recovery
        stall = {"active": True}

        def _stall_analyze(route):
            if stall["active"]:
                time.sleep(1.2)
                try:
                    route.abort("timedout")
                except Exception:
                    pass
            else:
                route.continue_()

        expected_net_fault["active"] = True
        page.evaluate("() => { window.__OG_API_TIMEOUT_MS__ = 350; }")
        page.route("**/api/v1/analyze", _stall_analyze)
        page.select_option("#global-source-select", "demo:excess")
        page.wait_for_selector("#error-banner:not([hidden])", timeout=8000)
        assert "timed out" in page.inner_text("#error-text").lower()

        stall["active"] = False
        page.evaluate("() => { window.__OG_API_TIMEOUT_MS__ = 15000; }")
        page.click("#btn-retry-api")
        page.wait_for_selector("#error-banner[hidden]", state="attached", timeout=10000)
        expected_net_fault["active"] = False

        ctx.close()
        browser.close()

    assert errors == [], f"Android Chrome mobile emulation errors: {errors}"


@pytest.mark.e2e
def test_mobile_pwa_ios_webkit_safari_emulation_rtl_and_safe_areas(mobile_pwa_server: str):
    """Automated iOS WebKit Safari mobile emulation (physical_device_tested=False)."""
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.webkit.launch(headless=True)
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=2,
        )
        page = ctx.new_page()
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(f"{mobile_pwa_server}/app", wait_until="networkidle")
        page.wait_for_selector(".kpi-value-pill", timeout=12000)

        # Verify Apple touch icon & splash links exist in head
        apple_ok = page.evaluate("""() => ({
          touchIcon: !!document.querySelector('link[rel="apple-touch-icon"][href*="apple-touch-icon-180.png"]'),
          splashImg: !!document.querySelector('link[rel="apple-touch-startup-image"][href*="splash-1170x2532.png"]'),
          capable: document.querySelector('meta[name="apple-mobile-web-app-capable"]')?.content === 'yes',
          scrollW: document.documentElement.scrollWidth,
          innerW: window.innerWidth,
        })""")
        assert apple_ok["touchIcon"] and apple_ok["splashImg"] and apple_ok["capable"]
        assert apple_ok["scrollW"] <= apple_ok["innerW"] + 1

        # Switch to Arabic RTL on iOS WebKit mobile emulation and capture screenshot
        page.locator("button[data-lang-btn='ar']:visible").first.click()
        page.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)
        time.sleep(0.4)
        page.screenshot(path=str(SHOTS_DIR / "ios_webkit_emul_home_ar.png"), full_page=False)

        # Verify Arabic installation instructions on Reports
        page.locator("#mobile-nav button[data-page='reports']").click()
        page.wait_for_selector("[data-dl='farmer:html']", timeout=8000)
        rep_ar = page.inner_text("#view-root")
        assert "أندرويد" in rep_ar and "آيفون" in rep_ar

        ctx.close()
        browser.close()

    assert errors == [], f"iOS WebKit mobile emulation errors: {errors}"


@pytest.mark.e2e
def test_mobile_pwa_touch_scroll_no_trap_and_standalone_viewport(mobile_pwa_server: str):
    """Regression test: verify vertical touch scrolling works without body/shell scroll traps."""
    errors: list[str] = []

    def _touch_swipe_vertical(cdp, x: int, y_start: int, y_end: int) -> None:
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y_start}]})
        step = -25 if y_end < y_start else 25
        for y in range(y_start + step, y_end + step, step):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y}]})
            time.sleep(0.015)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        time.sleep(0.35)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # 1. Android mobile PWA viewport (360x740)
        ctx = browser.new_context(
            viewport={"width": 360, "height": 740},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=2,
        )
        page = ctx.new_page()
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(f"{mobile_pwa_server}/?source=pwa", wait_until="networkidle")
        page.wait_for_selector(".kpi-value-pill", timeout=12000)

        layout = page.evaluate("""() => {
          const html = document.documentElement;
          const body = document.body;
          const shell = document.querySelector('.app-shell');
          const mbar = document.querySelector('.mobile-bar');
          const bnav = document.querySelector('.bottom-nav');
          const bnavBtn = document.querySelector('.bnav-btn');
          const csHtml = getComputedStyle(html);
          const csBody = getComputedStyle(body);
          const csShell = getComputedStyle(shell);
          let standaloneTargetsHtmlNotBody = false;
          for (const sheet of document.styleSheets) {
            try {
              for (const rule of sheet.cssRules) {
                if (rule.conditionText && rule.conditionText.includes('display-mode: standalone')) {
                  const cssText = rule.cssText;
                  if (cssText.includes('html') && cssText.includes('overscroll-behavior-y: contain')) {
                    standaloneTargetsHtmlNotBody = true;
                  }
                }
              }
            } catch (_) {}
          }
          return {
            htmlOverflowX: csHtml.overflowX,
            bodyOverflowY: csBody.overflowY,
            shellOverflowX: csShell.overflowX,
            shellOverflowY: csShell.overflowY,
            mobileBarH: mbar ? mbar.getBoundingClientRect().height : 0,
            bottomNavH: bnav ? bnav.getBoundingClientRect().height : 0,
            bnavBtnH: bnavBtn ? bnavBtn.getBoundingClientRect().height : 0,
            scrollH: html.scrollHeight,
            clientH: html.clientHeight,
            standaloneTargetsHtmlNotBody,
          };
        }""")
        assert layout["htmlOverflowX"] == "clip"
        assert layout["bodyOverflowY"] == "visible"
        assert layout["shellOverflowX"] == "clip"
        assert layout["shellOverflowY"] == "visible"
        assert layout["standaloneTargetsHtmlNotBody"] is True
        assert layout["mobileBarH"] <= 64
        assert layout["bottomNavH"] <= 62
        assert layout["bnavBtnH"] >= 44
        assert layout["scrollH"] > layout["clientH"]

        cdp = ctx.new_cdp_session(page)
        assert page.evaluate("() => window.scrollY") == 0
        _touch_swipe_vertical(cdp, 180, 560, 180)
        y_down = page.evaluate("() => window.scrollY")
        assert y_down > 150, f"Expected vertical touch swipe to scroll down, got scrollY={y_down}"

        _touch_swipe_vertical(cdp, 180, 220, 560)
        y_up = page.evaluate("() => window.scrollY")
        assert y_up < y_down, f"Expected reverse touch swipe to scroll back up, got {y_up} >= {y_down}"

        # Also verify Arabic RTL touch scrolling works
        page.evaluate("() => window.scrollTo(0, 0)")
        page.locator("button[data-lang-btn='ar']:visible").first.click()
        page.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)
        time.sleep(0.3)
        _touch_swipe_vertical(cdp, 180, 560, 180)
        y_ar = page.evaluate("() => window.scrollY")
        assert y_ar > 150, f"Expected Arabic RTL touch swipe to scroll down, got scrollY={y_ar}"
        ctx.close()

        # 2. Desktop regression check (1440x900)
        dctx = browser.new_context(viewport={"width": 1440, "height": 900})
        dpage = dctx.new_page()
        dpage.goto(f"{mobile_pwa_server}/app", wait_until="networkidle")
        dpage.wait_for_selector(".kpi-value-pill", timeout=12000)
        desk = dpage.evaluate("""() => ({
          sidebarDisplay: getComputedStyle(document.querySelector('.sidebar')).display,
          bottomNavDisplay: getComputedStyle(document.querySelector('.bottom-nav')).display,
          scrollW: document.documentElement.scrollWidth,
          innerW: window.innerWidth,
        })""")
        assert desk["sidebarDisplay"] == "flex"
        assert desk["bottomNavDisplay"] == "none"
        assert desk["scrollW"] <= desk["innerW"] + 1
        dctx.close()

        browser.close()

    assert errors == [], f"Mobile PWA scroll regression errors: {errors}"
