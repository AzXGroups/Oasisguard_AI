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
