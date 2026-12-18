"""Phase 9 Playwright E2E tests for OasisGuard Virtual Field Station (ESP32 Hardware Simulation Prototype).

Verifies interactive controls (scenarios, start/pause/step/reset, pipeline bridge, sensor failure blocking),
English LTR & Arabic RTL layouts, desktop/tablet/mobile zero-overflow responsiveness, keyboard navigation,
and captures verification screenshots.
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
SHOT_DIR = REPO_ROOT / "docs" / "screenshots" / "v09_virtual_field_station"
API_PORT = 8029
BASE_URL = f"http://127.0.0.1:{API_PORT}"


@pytest.fixture(scope="module")
def phase9_server(tmp_path_factory):
    log_path = tmp_path_factory.mktemp("p9_api") / "uvicorn.log"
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
    env["OASISGUARD_INTERNAL_API_TOKEN"] = "phase9-s2s-secret"
    env["OASISGUARD_SESSION_SECRET"] = "phase9-hmac-secret"
    env["OASISGUARD_DATABASE_PATH"] = str(tmp_path_factory.mktemp("p9_db") / "p9.db")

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
            if sess.get(f"{BASE_URL}/api/v1/health", timeout=2).status_code == 200:
                ready = True
                break
        except Exception:
            pass
        time.sleep(0.35)
    assert ready, f"Phase 9 API server failed to start; see {log_path}"

    yield BASE_URL

    proc.terminate()
    try:
        proc.wait(timeout=8)
    except Exception:
        proc.kill()
    log_fp.close()
    for k, v in saved_proxies.items():
        os.environ[k] = v


@pytest.mark.e2e
def test_phase9_virtual_field_station_desktop_en_and_ar_rtl(phase9_server: str):
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        console_errors: list[str] = []
        page.on("pageerror", lambda err: console_errors.append(str(err)))

        page.goto(f"{phase9_server}/?page=simulation", wait_until="networkidle")
        panel = page.locator("#virtual-field-station-panel")
        panel.wait_for(state="visible", timeout=10000)

        # Verify SIMULATED TELEMETRY badge & hardware concept SVG
        assert "SIMULATED TELEMETRY" in page.locator("#vfs-sim-badge").inner_text()
        assert page.locator("#virtual-field-station-panel svg.vfs-diagram-svg").count() == 1
        assert page.locator("#virtual-field-station-panel .vfs-chart-box svg").count() == 2

        # Keyboard focusability check on scenario & playback controls
        page.locator('[data-vfs-scenario="high_salinity"]').focus()
        page.keyboard.press("Enter")
        page.wait_for_timeout(450)
        assert page.locator('[data-vfs-scenario="high_salinity"]').get_attribute("aria-pressed") == "true"

        # Step +15m twice to populate trend charts deterministically
        page.click("#btn-vfs-step")
        page.wait_for_timeout(350)
        page.click("#btn-vfs-step")
        page.wait_for_timeout(350)

        # Start and Pause controls
        page.click("#btn-vfs-start")
        page.wait_for_timeout(350)
        assert page.locator("#btn-vfs-start").is_disabled()
        page.click("#btn-vfs-pause")
        page.wait_for_timeout(350)
        assert page.locator("#btn-vfs-pause").is_disabled()

        # Connect valid simulated telemetry to existing FastAPI analysis pipeline
        page.click("#btn-vfs-analyze")
        page.wait_for_timeout(700)
        assert "SIMULATED TELEMETRY" in page.locator("#status-strip").inner_text()
        assert "Bulk EC as Lab ECe" in page.locator("#vfs-pipeline-status").inner_text()

        # Check zero horizontal overflow on desktop
        overflow_en = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        assert overflow_en <= 1, f"Desktop EN overflow: {overflow_en}px"

        panel.scroll_into_view_if_needed()
        panel.screenshot(path=str(SHOT_DIR / "01_vfs_desktop_en_high_salinity.png"))

        # Switch to Sensor Failure scenario & step to fault state -> must be safely blocked
        page.click('[data-vfs-scenario="sensor_failure"]')
        page.wait_for_timeout(450)
        page.click("#btn-vfs-step")
        page.wait_for_timeout(450)
        assert page.locator("#vfs-pipeline-status.is-blocked").count() == 1
        panel.screenshot(path=str(SHOT_DIR / "02_vfs_desktop_en_sensor_failure.png"))

        # Reset & switch back to Normal, then test Arabic RTL
        page.click("#btn-vfs-reset")
        page.wait_for_timeout(350)
        page.click('[data-vfs-scenario="normal"]')
        page.wait_for_timeout(400)
        page.click("#btn-vfs-step")
        page.wait_for_timeout(350)
        page.click('.topbar [data-lang-btn="ar"]')
        page.wait_for_timeout(600)

        assert page.evaluate("() => document.documentElement.dir") == "rtl"
        assert "SIMULATED TELEMETRY" in page.locator("#vfs-sim-badge").inner_text()
        overflow_ar = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        assert overflow_ar <= 1, f"Desktop AR RTL overflow: {overflow_ar}px"
        panel.scroll_into_view_if_needed()
        panel.screenshot(path=str(SHOT_DIR / "03_vfs_desktop_ar_rtl.png"))

        assert not console_errors, f"Uncaught page errors: {console_errors}"
        browser.close()


@pytest.mark.e2e
def test_phase9_virtual_field_station_mobile_and_tablet_responsive(phase9_server: str):
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # Mobile 390x844
        mob_ctx = browser.new_context(viewport={"width": 390, "height": 844})
        mob_page = mob_ctx.new_page()
        mob_page.goto(f"{phase9_server}/?page=simulation", wait_until="networkidle")
        mob_panel = mob_page.locator("#virtual-field-station-panel")
        mob_panel.wait_for(state="visible", timeout=10000)
        mob_page.click('[data-vfs-scenario="excess_irrigation"]')
        mob_page.wait_for_timeout(450)
        overflow_mob = mob_page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        assert overflow_mob <= 1, f"Mobile 390px overflow: {overflow_mob}px"
        mob_panel.scroll_into_view_if_needed()
        mob_panel.screenshot(path=str(SHOT_DIR / "04_vfs_mobile_390_en.png"))
        mob_ctx.close()

        # Tablet 768x1024
        tab_ctx = browser.new_context(viewport={"width": 768, "height": 1024})
        tab_page = tab_ctx.new_page()
        tab_page.goto(f"{phase9_server}/?page=simulation", wait_until="networkidle")
        tab_panel = tab_page.locator("#virtual-field-station-panel")
        tab_panel.wait_for(state="visible", timeout=10000)
        tab_page.click("#btn-vfs-step")
        tab_page.wait_for_timeout(400)
        overflow_tab = tab_page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        assert overflow_tab <= 1, f"Tablet 768px overflow: {overflow_tab}px"
        tab_panel.scroll_into_view_if_needed()
        tab_panel.screenshot(path=str(SHOT_DIR / "05_vfs_tablet_768_en.png"))
        tab_ctx.close()

        browser.close()


@pytest.mark.e2e
def test_phase9_stale_analysis_banner_en_ar_and_recovery(phase9_server: str):
    """Regression test:
    1. Analyze valid simulated telemetry -> current SIMULATED TELEMETRY status.
    2. Switch to Sensor Failure -> retained analysis MUST be labeled
       'Last valid analysis — outdated telemetry' (EN) and 'آخر تحليل صالح — بيانات استشعار قديمة' (AR)
       across status strip, Simulation, and Home (never presenting previous recommendations as current).
    3. Switching to Normal Conditions WITHOUT re-analyzing MUST keep stale status active.
    4. Clicking 'Analyze Simulated Telemetry' on valid Normal telemetry MUST restore current analysis status.
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        console_errors: list[str] = []
        page.on("pageerror", lambda err: console_errors.append(str(err)))

        page.goto(f"{phase9_server}/?page=simulation", wait_until="networkidle")
        page.locator("#virtual-field-station-panel").wait_for(state="visible", timeout=10000)

        # 1. Analyze valid High Salinity telemetry -> current SIMULATED TELEMETRY status
        page.click('[data-vfs-scenario="high_salinity"]')
        page.wait_for_timeout(400)
        page.click("#btn-vfs-analyze")
        page.wait_for_timeout(700)
        assert "SIMULATED TELEMETRY" in page.locator("#status-strip").inner_text()
        assert page.locator("#vfs-stale-analysis-banner").count() == 0

        # 2. Telemetry becomes stale/invalid (Sensor Failure) -> retained analysis labeled outdated (EN)
        page.click('[data-vfs-scenario="sensor_failure"]')
        page.wait_for_timeout(600)
        assert "Last valid analysis — outdated telemetry" in page.locator("#status-vfs-stale-pill").inner_text()
        assert "Last valid analysis — outdated telemetry" in page.locator("#vfs-stale-analysis-banner").inner_text()
        assert "Last valid analysis — outdated telemetry" in page.locator("#vfs-pipeline-status").inner_text()

        # Check Home view also refuses to present previous recommendations as current
        page.click('#desktop-nav [data-page="home"]')
        page.wait_for_timeout(450)
        assert "Last valid analysis — outdated telemetry" in page.locator(".caution-banner").first.inner_text()

        # Switch to Arabic RTL and verify Arabic stale-analysis label on Home & Simulation
        page.click('.topbar [data-lang-btn="ar"]')
        page.wait_for_timeout(500)
        assert "آخر تحليل صالح — بيانات استشعار قديمة" in page.locator("#status-vfs-stale-pill").inner_text()
        assert "آخر تحليل صالح — بيانات استشعار قديمة" in page.locator(".caution-banner").first.inner_text()

        page.click('#desktop-nav [data-page="simulation"]')
        page.wait_for_timeout(500)
        assert "آخر تحليل صالح — بيانات استشعار قديمة" in page.locator("#vfs-stale-analysis-banner").inner_text()

        # Switch back to English for recovery check
        page.click('.topbar [data-lang-btn="en"]')
        page.wait_for_timeout(450)

        # 3. Switching back to Normal Conditions alone MUST NOT clear stale status until analyzed
        page.click('[data-vfs-scenario="normal"]')
        page.wait_for_timeout(450)
        assert page.locator("#vfs-stale-analysis-banner").count() == 1
        assert "Last valid analysis — outdated telemetry" in page.locator("#status-vfs-stale-pill").inner_text()

        # 4. Analyzing valid Normal measurements restores current analysis status
        page.click("#btn-vfs-analyze")
        page.wait_for_timeout(700)
        assert page.locator("#vfs-stale-analysis-banner").count() == 0
        assert page.locator("#status-vfs-stale-pill").count() == 0
        assert "SIMULATED TELEMETRY" in page.locator("#status-strip").inner_text()
        assert "Valid Simulated Telemetry Connected" in page.locator("#vfs-pipeline-status").inner_text()

        assert not console_errors, f"Uncaught page errors: {console_errors}"
        browser.close()


@pytest.mark.e2e
def test_phase91_my_farm_numeric_validation_default_imported_weather_and_custom_irrigation(phase9_server: str):
    """P0 regression test: verify My Farm submits default values (area=1000), imported weather
    ET0 (e.g., 3.77), and modified non-round irrigation/salinity values (8256 L/day, 2.48 dS/m)
    through the visible UI without HTML5 stepMismatch validation failures."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        console_errors: list[str] = []
        page.on("pageerror", lambda err: console_errors.append(str(err)))

        page.goto(f"{phase9_server}/?page=my_farm", wait_until="networkidle")
        page.locator("#farm-config-form").wait_for(state="visible", timeout=10000)

        # 1. Submit default values (area=1000 previously failed min=1 step=10)
        assert page.evaluate("() => document.getElementById('farm-config-form').checkValidity()") is True
        page.click('#farm-config-form button[type="submit"]')
        page.wait_for_timeout(450)

        # 2. Enter imported weather ET0 (3.77), custom baseline (8256), and 2-decimal ECw (2.48)
        page.fill("#cfg-area", "1000")
        page.fill("#cfg-et0", "3.77")
        page.fill("#cfg-base", "8256")
        page.fill("#cfg-ec", "2.48")
        assert page.evaluate("() => document.getElementById('farm-config-form').checkValidity()") is True

        with page.expect_response(lambda r: "/api/v1/analyze" in r.url and r.status == 200):
            page.click('#farm-config-form button[type="submit"]')
        page.wait_for_timeout(450)

        # 3. Verify Home reflects the exact submitted 8,256 L/day value
        page.click('#desktop-nav [data-page="home"]')
        page.wait_for_timeout(450)
        assert "8,256 L/day" in page.locator(".kpi-pair").inner_text()
        assert not console_errors, f"Uncaught page errors: {console_errors}"
        browser.close()


@pytest.mark.e2e
def test_phase91_authoritative_snapshot_excess_to_vfs_sensor_failure_assistant_report_recovery(phase9_server: str):
    """P0/P1 end-to-end audit reproduction:
    Excess Irrigation (12,000 L/day) -> Virtual Field Station Normal Conditions -> Home ->
    Sensor Failure -> AI Assistant (withholds guidance, never uses 12,000 preset) ->
    Report export (contains stale-data warning inside exported file) -> Recovery ->
    Arabic Analytics translation check."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        console_errors: list[str] = []
        page.on("pageerror", lambda err: console_errors.append(str(err)))

        page.goto(f"{phase9_server}/?page=home", wait_until="networkidle")
        page.locator("#global-source-select").wait_for(state="visible", timeout=10000)

        # 1. Select Excess Irrigation (12,000 L/day, ECw 1.2)
        page.select_option("#global-source-select", "demo:excess")
        page.wait_for_timeout(600)
        assert "12,000 L/day" in page.locator(".kpi-pair").inner_text()

        # 2. Navigate to Simulation, activate & analyze Normal Conditions in Virtual Field Station
        page.click('#desktop-nav [data-page="simulation"]')
        page.locator("#virtual-field-station-panel").wait_for(state="visible", timeout=10000)
        page.click('[data-vfs-scenario="normal"]')
        page.wait_for_timeout(400)
        page.click("#btn-vfs-analyze")
        page.wait_for_timeout(700)
        vfs_vol_text = page.locator("#vfs-val-volume").inner_text().strip()

        # 3. Navigate to Home -> MUST show the simulated telemetry baseline, NOT 12,000 L/day
        page.click('#desktop-nav [data-page="home"]')
        page.wait_for_timeout(500)
        home_kpi_text = page.locator(".kpi-pair").inner_text()
        assert vfs_vol_text in home_kpi_text
        assert "12,000 L/day" not in home_kpi_text
        assert "SIMULATED TELEMETRY" in home_kpi_text

        # 4. Return to Simulation and activate Sensor Failure
        page.click('#desktop-nav [data-page="simulation"]')
        page.wait_for_timeout(450)
        page.click('[data-vfs-scenario="sensor_failure"]')
        page.wait_for_timeout(600)
        assert "Last valid analysis — outdated telemetry" in page.locator("#status-vfs-stale-pill").inner_text()

        # 5. Navigate to AI Assistant and ask about water conservation
        page.click('#desktop-nav [data-page="assistant"]')
        page.locator("#chat-input").wait_for(state="visible", timeout=10000)
        page.fill("#chat-input", "Can I safely reduce irrigation to conserve water?")
        with page.expect_response(lambda r: "/api/v1/copilot/chat" in r.url and r.status == 200):
            page.click('#chat-form button[type="submit"]')
        page.wait_for_timeout(500)
        chat_text = page.locator("#chat-thread").inner_text()
        assert "Last valid analysis — outdated telemetry" in chat_text
        assert "withheld" in chat_text.lower()
        assert "12,000" not in chat_text

        # 6. Navigate to Reports and verify actual downloaded report files contain stale-data warning
        page.click('#desktop-nav [data-page="reports"]')
        page.locator('[data-dl="farmer:md"]').wait_for(state="visible", timeout=10000)
        with page.expect_download() as dl_md:
            page.click('[data-dl="farmer:md"]')
        exported_md = Path(dl_md.value.path()).read_text(encoding="utf-8")
        assert "Last valid analysis — outdated telemetry" in exported_md
        with page.expect_download() as dl_html:
            page.click('[data-dl="expert:html"]')
        exported_html = Path(dl_html.value.path()).read_text(encoding="utf-8")
        assert "Last valid analysis — outdated telemetry" in exported_html

        # 7. Check Arabic Analytics translations (P1)
        page.click('.topbar [data-lang-btn="ar"]')
        page.wait_for_timeout(450)
        page.click('#desktop-nav [data-page="analytics"]')
        page.wait_for_timeout(500)
        analytics_ar = page.locator("#view-root").inner_text()
        assert "آخر تحليل صالح — بيانات استشعار قديمة" in analytics_ar
        for leftover_en in ("Conservative default target", "ML predictions served", "Live IoT connected", "Autonomous valves"):
            assert leftover_en not in analytics_ar

        # 8. Recover by returning to Simulation (EN), selecting Normal Conditions, and re-analyzing
        page.click('.topbar [data-lang-btn="en"]')
        page.wait_for_timeout(400)
        page.click('#desktop-nav [data-page="simulation"]')
        page.wait_for_timeout(450)
        page.click('[data-vfs-scenario="normal"]')
        page.wait_for_timeout(450)
        assert page.locator("#vfs-stale-analysis-banner").count() == 1
        page.click("#btn-vfs-analyze")
        page.wait_for_timeout(700)
        assert page.locator("#vfs-stale-analysis-banner").count() == 0
        assert "SIMULATED TELEMETRY" in page.locator("#status-strip").inner_text()

        assert not console_errors, f"Uncaught page errors: {console_errors}"
        browser.close()


@pytest.mark.e2e
def test_phase91_language_switch_en_ar_en_preserves_retained_stale_snapshot_across_all_views(
    phase9_server: str,
) -> None:
    """Regression for staging d6cea70 defect:
    Excess Irrigation (12,000 L/day, ECw 1.20) -> VFS Normal Conditions (8,256 L/day, ECw 2.48)
    -> Sensor Failure -> Assistant -> Reports -> EN -> AR -> EN -> Simulation -> Home -> Assistant
    must NEVER overwrite the retained authoritative snapshot (8,256 / 2.48) with manual preset
    values (12,000 / 1.20) while stale telemetry remains active.
    """
    live_server_url = phase9_server
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": 1440, "height": 900},
            locale="en-US",
            accept_downloads=True,
        )
        page = ctx.new_page()
        console_errors: list[str] = []
        page.on("pageerror", lambda e: console_errors.append(str(e)))
        copilot_requests: list[dict] = []

        def _capture_copilot(route):
            try:
                copilot_requests.append(json.loads(route.request.post_data or "{}"))
            except Exception:
                pass
            route.continue_()

        page.route("**/api/v1/copilot/chat", _capture_copilot)

        page.goto(f"{live_server_url}/?page=home", wait_until="networkidle")
        page.wait_for_selector(".kpi-pair", timeout=15000)

        # 1. Select Demo farm — Excess irrigation (12,000 L/day, ECw 1.20)
        page.select_option("#global-source-select", "demo:excess")
        page.wait_for_function(
            "() => document.body.innerText.includes('12,000')",
            timeout=15000,
        )

        # 2-3. Open Simulation and analyze Normal Conditions virtual telemetry (8,256 L/day, ECw 2.48)
        page.click('#desktop-nav [data-page="simulation"]')
        page.wait_for_selector("#vfs-heading", timeout=15000)
        page.click('[data-vfs-scenario="normal"]')
        page.wait_for_timeout(350)
        page.click("#btn-vfs-analyze")
        page.wait_for_function(
            "() => document.body.innerText.includes('8,256') && document.getElementById('status-strip').innerText.includes('SIMULATED TELEMETRY')",
            timeout=15000,
        )

        # 4. Activate Sensor Failure
        page.click('[data-vfs-scenario="sensor_failure"]')
        page.wait_for_selector("#vfs-stale-analysis-banner", timeout=15000)

        # 5. Open AI Assistant and verify retained snapshot (8,256 L/day, 2.48 dS/m)
        page.click('#desktop-nav [data-page="assistant"]')
        page.wait_for_selector("#chat-input", timeout=15000)
        page.fill("#chat-input", "Can we reduce irrigation today?")
        page.click('#chat-form button[type="submit"]')
        page.wait_for_function(
            "() => document.getElementById('chat-thread').innerText.includes('8,256')",
            timeout=15000,
        )
        chat_before = page.locator("#chat-thread").inner_text()
        assert "8,256" in chat_before
        assert "2.48" in chat_before
        assert "12,000" not in chat_before
        assert "withheld" in chat_before.lower()

        # 6. Open Reports, switch EN -> AR -> EN (verifying stale banners + downloaded JSON stays 8,256)
        page.click('#desktop-nav [data-page="reports"]')
        page.wait_for_selector("#vfs-stale-analysis-banner", timeout=15000)
        page.click('.topbar [data-lang-btn="ar"]')
        page.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=10000)
        assert "آخر تحليل صالح — بيانات استشعار قديمة" in page.locator("#view-root").inner_text()

        page.click('.topbar [data-lang-btn="en"]')
        page.wait_for_function("() => document.documentElement.dir === 'ltr'", timeout=10000)
        assert "Last valid analysis — outdated telemetry" in page.locator("#view-root").inner_text()

        with page.expect_download() as dl_json:
            page.click('[data-dl="expert:json"]')
        exported_json = Path(dl_json.value.path()).read_text(encoding="utf-8")
        assert "8256" in exported_json or "8,256" in exported_json
        assert "Last valid analysis — outdated telemetry" in exported_json
        assert '"reported_irrigation_l_per_day": 12000' not in exported_json

        # 7. Return to Simulation (previously triggered refreshAnalysis -> overwrote snapshot with 12,000 / 1.20!)
        page.click('#desktop-nav [data-page="simulation"]')
        page.wait_for_selector("#vfs-stale-analysis-banner", timeout=15000)
        page.wait_for_function(
            "() => !document.getElementById('loading-bar') || document.getElementById('loading-bar').hidden",
            timeout=15000,
        )
        page.wait_for_timeout(500)
        sim_text = page.locator("#view-root").inner_text()
        assert "8,256" in sim_text
        assert "Last valid analysis — outdated telemetry" in sim_text
        assert "12,000 L/d" not in sim_text

        # Also test direct EN -> AR -> EN while ON Simulation
        page.click('.topbar [data-lang-btn="ar"]')
        page.wait_for_function(
            "() => document.documentElement.dir === 'rtl' && (!document.getElementById('loading-bar') || document.getElementById('loading-bar').hidden)",
            timeout=15000,
        )
        page.wait_for_timeout(400)
        assert "8,256" in page.locator("#view-root").inner_text()
        assert "12,000 L/d" not in page.locator("#view-root").inner_text()

        page.click('.topbar [data-lang-btn="en"]')
        page.wait_for_function(
            "() => document.documentElement.dir === 'ltr' && (!document.getElementById('loading-bar') || document.getElementById('loading-bar').hidden)",
            timeout=15000,
        )
        page.wait_for_timeout(400)
        assert "8,256" in page.locator("#view-root").inner_text()
        assert "12,000 L/d" not in page.locator("#view-root").inner_text()

        # 8. Return to Home and verify retained baseline & stale banner remain 8,256 (NOT 12,000)
        page.click('#desktop-nav [data-page="home"]')
        page.wait_for_selector(".kpi-pair", timeout=15000)
        home_text = page.locator("#view-root").inner_text()
        assert "8,256" in home_text
        assert "12,000 L/day" not in home_text
        assert "Last valid analysis — outdated telemetry" in home_text

        # 9. Query AI Assistant again after EN -> AR -> EN + Simulation + Home round-trip
        page.click('#desktop-nav [data-page="assistant"]')
        page.wait_for_selector("#chat-input", timeout=15000)
        page.fill("#chat-input", "Can we reduce irrigation today?")
        page.click('#chat-form button[type="submit"]')
        page.wait_for_function(
            "() => document.getElementById('chat-thread').innerText.includes('8,256')",
            timeout=15000,
        )
        chat_after = page.locator("#chat-thread").inner_text()
        assert "8,256" in chat_after
        assert "2.48" in chat_after
        assert "12,000" not in chat_after
        assert "1.20 dS/m" not in chat_after
        assert "withheld" in chat_after.lower()

        # Verify actual POST payload sent to /api/v1/copilot/chat carried 8,256 & 2.48 & telemetry_stale=True
        assert len(copilot_requests) >= 2
        last_req = copilot_requests[-1]
        assert last_req["dashboard_context"].get("telemetry_stale") is True
        assert last_req["dashboard_context"].get("source_mode") == "simulated_telemetry"
        assert abs(float(last_req["analysis"]["reported_irrigation_l_per_day"]) - 8256.0) < 1.0
        assert abs(float(last_req["analysis"]["salinity"]["value_ds_m"]) - 2.48) < 0.05

        assert not console_errors, f"Uncaught page errors: {console_errors}"
        browser.close()


