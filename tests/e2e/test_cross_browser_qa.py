"""Cross-browser Playwright E2E, WCAG 2.1 AA Accessibility, and Performance Audit Suite.

Covers Chromium, Firefox, and WebKit across Desktop (1440x900) and Mobile Emulated (390x844)
viewports in English (LTR) and Arabic (RTL).

IMPORTANT: All mobile runs in this suite are headless browser viewport emulation
(physical_device_tested=False) and are explicitly labeled as such in all outputs.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

import pytest
import requests
from playwright.sync_api import sync_playwright

from oasisguard.qa_audit import (
    PerformanceBudgets,
    QAReportMetadata,
    evaluate_accessibility_snapshot,
    evaluate_performance_metrics,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SHOTS_DIR = REPO_ROOT / "docs" / "screenshots" / "v08_qa_matrix"
AUDIT_JSON = REPO_ROOT / "docs" / "qa_audit_latest.json"
API_PORT = 8015
BASE_URL = f"http://127.0.0.1:{API_PORT}"

ENGINES = ("chromium", "firefox", "webkit")
VIEWPORT_CASES = (
    ("desktop", 1440, 900),
    ("tablet_emulated", 768, 1024),
    ("mobile_emulated", 390, 844),
)

A11Y_COLLECTOR_JS = r"""() => {
  function isVisible(el) {
    if (!el) return false;
    const st = window.getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  }

  function effectiveBg(el) {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const bg = window.getComputedStyle(cur).backgroundColor;
      if (bg && bg !== 'transparent' && !bg.endsWith(', 0)') && bg !== 'rgba(0, 0, 0, 0)') {
        return bg;
      }
      cur = cur.parentElement;
    }
    return 'rgb(250, 248, 243)';
  }

  const imgs = Array.from(document.querySelectorAll('img')).filter(isVisible);
  const images_missing_alt = imgs.filter(i => !i.hasAttribute('alt')).map(i => i.src);
  const broken_images = imgs.filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src);

  const controls = Array.from(document.querySelectorAll('button, a[href], input, select, textarea')).filter(isVisible);
  const unlabeled_controls = [];
  const undersized_touch_targets = [];
  for (const el of controls) {
    if (el.classList.contains('skip-link')) continue;
    const aria = (el.getAttribute('aria-label') || el.getAttribute('title') || '').trim();
    const labelText = el.id ? (document.querySelector(`label[for="${el.id}"]`)?.innerText || '').trim() : '';
    const wrappedLabel = el.closest('label') ? (el.closest('label').getAttribute('aria-label') || el.closest('label').innerText || '').trim() : '';
    const txt = (el.innerText || el.value || el.getAttribute('placeholder') || '').trim();
    if (!aria && !labelText && !wrappedLabel && !txt) {
      unlabeled_controls.push(`${el.tagName.toLowerCase()}#${el.id || el.className}`);
    }
    // Check touch target height on buttons & nav items (excluding tiny inline badges/select internals)
    if (el.tagName === 'BUTTON' && !el.classList.contains('lang-btn')) {
      const r = el.getBoundingClientRect();
      if (r.height < 40 || r.width < 40) {
        undersized_touch_targets.push(`${el.tagName.toLowerCase()}#${el.id || el.className} (${Math.round(r.width)}x${Math.round(r.height)})`);
      }
    }
  }

  const positive_tabindex_count = Array.from(document.querySelectorAll('[tabindex]')).filter(el => {
    const v = parseInt(el.getAttribute('tabindex') || '0', 10);
    return !Number.isNaN(v) && v > 0;
  }).length;

  const sampleSelectors = [
    'h1.page-title',
    '.kpi-title',
    '.kpi-value-pill',
    '.kpi-tag',
    '.caution-banner',
    '.sim-card-title',
    '.btn-primary',
    '.nav-btn.active',
    '.bnav-btn.active',
    '.pill-sim',
    '.pill-low',
  ];
  const contrast_samples = [];
  for (const sel of sampleSelectors) {
    const el = document.querySelector(sel);
    if (!isVisible(el)) continue;
    const st = window.getComputedStyle(el);
    contrast_samples.push({
      selector: sel,
      text: (el.innerText || '').trim().slice(0, 40),
      color: st.color,
      background: effectiveBg(el),
      font_size_px: parseFloat(st.fontSize) || 16,
      font_weight: parseInt(st.fontWeight, 10) || 400,
    });
  }

  return {
    lang: document.documentElement.lang,
    dir: document.documentElement.dir,
    has_main: !!document.querySelector('main'),
    h1_count: document.querySelectorAll('h1').length,
    has_skip_link: !!document.querySelector('.skip-link'),
    nav_count: document.querySelectorAll('nav').length,
    images_missing_alt,
    broken_images,
    unlabeled_controls,
    positive_tabindex_count,
    undersized_touch_targets,
    contrast_samples,
    scroll_width: document.documentElement.scrollWidth,
    inner_width: window.innerWidth,
  };
}"""

PERF_COLLECTOR_JS = r"""() => {
  const nav = performance.getEntriesByType('navigation')[0];
  const paints = performance.getEntriesByType('paint') || [];
  const fcpEntry = paints.find(e => e.name === 'first-contentful-paint');
  const resources = performance.getEntriesByType('resource') || [];
  const staticResources = resources.filter(r => !r.name.includes('/api/v1/'));
  const totalBytes = staticResources.reduce((acc, r) => acc + (r.encodedBodySize || r.transferSize || 0), 0);
  return {
    dom_content_loaded_ms: nav ? Math.max(0, nav.domContentLoadedEventEnd) : -1,
    load_event_ms: nav ? Math.max(0, nav.loadEventEnd) : -1,
    fcp_ms: fcpEntry ? Math.round(fcpEntry.startTime * 10) / 10 : null,
    resource_count: staticResources.length,
    reported_asset_kb: Math.round((totalBytes / 1024) * 10) / 10,
  };
}"""


def _measure_static_asset_disk_kb() -> float:
    """Authoritative size of assets loaded by the main page (HTML + CSS + JS + images + icon)."""
    static_dir = REPO_ROOT / "backend" / "app" / "static"
    files = [
        static_dir / "index.html",
        static_dir / "styles.css",
        static_dir / "app.js",
        static_dir / "icon.svg",
        static_dir / "assets" / "liwa_palms_hero.jpg",
        static_dir / "assets" / "palm_drip_cutaway.jpg",
    ]
    total = sum(f.stat().st_size for f in files if f.exists())
    return round(total / 1024.0, 1)


def _measure_api_timings() -> tuple[float, float]:
    sess = requests.Session()
    sess.trust_env = False

    t0 = time.perf_counter()
    r_h = sess.get(f"{BASE_URL}/api/v1/health", timeout=5)
    r_h.raise_for_status()
    health_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    payload = {
        "area_m2": 1000.0,
        "tree_count": 50,
        "et0_mm_per_day": 6.0,
        "et0_origin": "synthetic_demonstration",
        "kc": 0.9,
        "kc_origin": "synthetic_demonstration",
        "effective_rain_mm_per_day": 0.0,
        "rain_origin": "synthetic_demonstration",
        "efficiency_percent": 85.0,
        "reported_irrigation_l_per_day": 8000.0,
        "reported_irrigation_origin": "synthetic_demonstration",
        "irrigation_method": "drip",
        "salinity": {
            "kind": "ecw",
            "value_ds_m": 2.5,
            "origin": "synthetic_demonstration",
            "ecw_alert_ds_m": 2.7,
        },
        "uncertainty": {
            "enabled": True,
            "n_samples": 1000,
            "seed": 42,
            "min_satisfaction_fraction": 0.85,
        },
        "scenario_origin": "synthetic_demonstration",
    }
    t1 = time.perf_counter()
    r_a = sess.post(f"{BASE_URL}/api/v1/analyze", json=payload, timeout=10)
    r_a.raise_for_status()
    analyze_ms = round((time.perf_counter() - t1) * 1000.0, 1)
    return health_ms, analyze_ms


@pytest.fixture(scope="session")
def live_api_server(tmp_path_factory):
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = tmp_path_factory.mktemp("qa_api") / "uvicorn.log"
    log_fp = open(log_path, "w", encoding="utf-8")

    # Strip Windows HTTP(S)_PROXY for local loopback testing so WebKit WinCairo connects directly to 127.0.0.1
    saved_proxies = {}
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        if k in os.environ:
            saved_proxies[k] = os.environ.pop(k)
    os.environ["NO_PROXY"] = "127.0.0.1,localhost,::1"

    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join([str(REPO_ROOT / "src"), str(REPO_ROOT / "backend")])
    env["NO_PROXY"] = "127.0.0.1,localhost,::1"
    # Test the ACTUAL production cloud container security configuration (public demo + internal S2S token + HMAC session secret)
    env["OASISGUARD_PUBLIC_DEMO_MODE"] = "true"
    env["OASISGUARD_DEMO_READ_ONLY_FARMS"] = "false"
    env["OASISGUARD_INTERNAL_API_TOKEN"] = "qa-prod-config-internal-s2s-token"
    env["OASISGUARD_SESSION_SECRET"] = "qa-prod-config-session-hmac-secret"
    env["OASISGUARD_PUBLIC_DEMO_WRITE_RATE_LIMIT_RPM"] = "60"
    env["OASISGUARD_PUBLIC_DEMO_SESSION_MINT_RPM"] = "120"
    env["OASISGUARD_DATABASE_PATH"] = str(tmp_path_factory.mktemp("qa_db") / "qa_demo.db")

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
        pytest.fail(f"FastAPI test server failed to start. Log: {log_path.read_text(encoding='utf-8', errors='replace')}")

    yield BASE_URL

    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        proc.kill()
    log_fp.close()
    os.environ.update(saved_proxies)


@pytest.fixture(scope="session")
def audit_collector():
    records: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_environment": "headless_browser_emulation",
        "physical_device_tested": False,
        "matrix_results": [],
        "functional_results": [],
    }
    yield records
    AUDIT_JSON.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_JSON.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")


@pytest.mark.e2e
@pytest.mark.accessibility
@pytest.mark.performance
@pytest.mark.parametrize("engine_name", ENGINES)
@pytest.mark.parametrize("viewport_label,width,height", VIEWPORT_CASES)
@pytest.mark.parametrize("lang", ("en", "ar"))
def test_cross_browser_matrix_a11y_and_performance(
    live_api_server: str,
    audit_collector: dict[str, Any],
    engine_name: str,
    viewport_label: str,
    width: int,
    height: int,
    lang: str,
):
    """Verify layout, WCAG 2.1 AA accessibility, and measured performance across Chromium, Firefox, and WebKit."""
    browser_errors: list[str] = []
    api_health_ms, api_analyze_ms = _measure_api_timings()
    disk_asset_kb = _measure_static_asset_disk_kb()

    with sync_playwright() as p:
        browser = getattr(p, engine_name).launch(headless=True)
        browser_version = browser.version
        ctx = browser.new_context(viewport={"width": width, "height": height})
        page = ctx.new_page()
        page.on("pageerror", lambda err: browser_errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: browser_errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        t_start = time.perf_counter()
        page.goto(f"{live_api_server}/app", wait_until="networkidle")
        page.wait_for_selector(".kpi-value-pill", timeout=12000)
        time_to_kpi_ms = round((time.perf_counter() - t_start) * 1000.0, 1)

        if lang == "ar":
            page.locator("button[data-lang-btn='ar']:visible").first.click()
            page.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=8000)
            time.sleep(0.35)

        # Capture clean resting screenshot for every browser × viewport × language (desktop, tablet, mobile in EN & AR)
        shot_name = f"{engine_name}_{viewport_label}_{width}px_{lang}.png"
        page.screenshot(path=str(SHOTS_DIR / shot_name), full_page=False)

        # P2 #11: Verify on mobile/tablet (<=900px) that water KPIs and guidance appear ABOVE decorative hero photo
        if viewport_label == "mobile_emulated":
            y_positions = page.evaluate("""() => ({
                kpiY: document.querySelector('.kpi-pair')?.getBoundingClientRect().top ?? 9999,
                cautionY: document.querySelector('.caution-banner')?.getBoundingClientRect().top ?? 9999,
                heroY: document.querySelector('.hero-photo-card')?.getBoundingClientRect().top ?? 0,
            })""")
            assert y_positions["kpiY"] < y_positions["heroY"], f"Mobile KPIs ({y_positions['kpiY']}) must appear above hero photo ({y_positions['heroY']})"
            assert y_positions["cautionY"] < y_positions["heroY"], f"Mobile caution ({y_positions['cautionY']}) must appear above hero photo ({y_positions['heroY']})"

        # Verify keyboard focus traversal (Tab reaches an interactive focusable element)
        page.keyboard.press("Tab")
        focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
        assert focused_tag in ("A", "BUTTON", "SELECT", "INPUT"), f"Keyboard Tab failed in {engine_name}: focused={focused_tag!r}"

        snap = page.evaluate(A11Y_COLLECTOR_JS)
        perf_raw = page.evaluate(PERF_COLLECTOR_JS)

        ctx.close()
        browser.close()

    meta = QAReportMetadata(
        release_label="v0.8.0-dev",
        browser_engine=engine_name,
        browser_version=browser_version,
        viewport_label=viewport_label,
        viewport_width=width,
        viewport_height=height,
        lang=lang,
        execution_environment="headless_browser_emulation",
        physical_device_tested=False,
    )

    overflow_px = max(0, int(snap["scroll_width"]) - int(snap["inner_width"]))
    a11y_eval = evaluate_accessibility_snapshot(snap, expected_lang=lang)

    # Use authoritative asset KB (max of browser-reported transfer and disk payload) so cached loads never hide bloat
    total_asset_kb = max(float(perf_raw["reported_asset_kb"]), float(disk_asset_kb))
    perf_metrics = {
        "dom_content_loaded_ms": round(float(perf_raw["dom_content_loaded_ms"]), 1),
        "load_event_ms": round(float(perf_raw["load_event_ms"]), 1),
        "fcp_ms": perf_raw["fcp_ms"],
        "time_to_kpi_ms": time_to_kpi_ms,
        "api_health_ms": api_health_ms,
        "api_analyze_ms": api_analyze_ms,
        "total_asset_kb": round(total_asset_kb, 1),
    }
    perf_eval = evaluate_performance_metrics(perf_metrics, PerformanceBudgets())

    audit_collector["matrix_results"].append(
        {
            "meta": asdict(meta),
            "browser_errors": browser_errors,
            "overflow_px": overflow_px,
            "accessibility": a11y_eval,
            "performance": perf_eval,
            "fcp_ms": perf_raw["fcp_ms"],
            "screenshot": shot_name,
        }
    )

    assert browser_errors == [], f"[{engine_name} {viewport_label} {lang}] Browser errors: {browser_errors}"
    assert overflow_px <= 1, f"[{engine_name} {viewport_label} {lang}] Horizontal overflow: {overflow_px}px"
    assert a11y_eval["passed"], f"[{engine_name} {viewport_label} {lang}] Accessibility violations: {a11y_eval['violations']}"
    assert perf_eval["passed"], f"[{engine_name} {viewport_label} {lang}] Performance budget failures: {perf_eval['failures']}"


@pytest.mark.e2e
@pytest.mark.parametrize("engine_name", ENGINES)
def test_cross_browser_interactive_flows_and_error_recovery(
    live_api_server: str,
    audit_collector: dict[str, Any],
    engine_name: str,
):
    """Verify dynamic API recalculation, all 6 views, live AI Assistant, and HTTP 503 recovery in Chromium, Firefox, and WebKit."""
    errors: list[str] = []
    fail_once = {"active": False}

    with sync_playwright() as p:
        browser = getattr(p, engine_name).launch(headless=True)
        version = browser.version
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, service_workers="block")
        page = ctx.new_page()
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on(
            "console",
            lambda msg: errors.append(f"console.{msg.type}: {msg.text}")
            if (msg.type == "error" and not (fail_once["active"] and ("503" in msg.text or "Service Unavailable" in msg.text)))
            else None,
        )

        page.goto(f"{live_api_server}/app", wait_until="networkidle")
        page.wait_for_selector(".kpi-value-pill", timeout=12000)

        # 1. Dynamic live API recalculation (Normal 8,000 -> Excess 12,000 -> Normal)
        assert "8,000 L/day" in page.inner_text("#view-root")
        page.select_option("#global-source-select", "demo:excess")
        page.wait_for_function("() => document.getElementById('view-root').innerText.includes('12,000 L/day')", timeout=10000)
        page.select_option("#global-source-select", "demo:normal")
        page.wait_for_function("() => document.getElementById('view-root').innerText.includes('8,000 L/day')", timeout=10000)

        # 2. All 6 views load cleanly
        page.locator("#desktop-nav button[data-page='my_farm']").click()
        page.wait_for_selector("#farm-config-form", timeout=8000)

        page.locator("#desktop-nav button[data-page='simulation']").click()
        page.wait_for_selector("#sim-canvas-1", timeout=8000)
        # P1 #9: Verify 2025 Historical Annual & Seasonal Comparison executes live inside Simulation
        page.click("#btn-run-hist-sim")
        page.wait_for_function("() => document.getElementById('view-root').innerText.includes('2,920')", timeout=15000)

        page.locator("#desktop-nav button[data-page='analytics']").click()
        page.wait_for_selector(".chart-box svg", timeout=8000)
        an_txt = page.inner_text("#view-root")
        assert "Measurement Intelligence" in an_txt and "Monte Carlo" in an_txt

        page.locator("#desktop-nav button[data-page='reports']").click()
        page.wait_for_selector("[data-dl='farmer:html']", timeout=8000)

        # 3. Live grounded AI Assistant response
        page.locator("#desktop-nav button[data-page='assistant']").click()
        page.wait_for_selector("#chat-input", timeout=8000)
        page.fill("#chat-input", "How much water do my date palms need today?")
        page.click("#chat-form button[type='submit']")
        page.wait_for_selector(".chat-bubble.assistant", timeout=12000)
        assert "6,353" in page.inner_text(".chat-bubble.assistant")

        # 4. Transient HTTP 503 error recovery via Retry button
        fail_once["active"] = True

        def _handle_analyze(route):
            if fail_once["active"]:
                route.fulfill(status=503, content_type="application/json", body='{"detail":"Simulated 503"}')
            else:
                route.continue_()

        page.route("**/api/v1/analyze", _handle_analyze)
        page.select_option("#global-source-select", "demo:high_salinity")
        page.wait_for_selector("#error-banner:not([hidden])", timeout=8000)
        assert "503" in page.inner_text("#error-text")
        fail_once["active"] = False
        page.click("#btn-retry-api")
        page.wait_for_selector("#error-banner[hidden]", state="attached", timeout=10000)

        ctx.close()
        browser.close()

    audit_collector["functional_results"].append(
        {
            "browser_engine": engine_name,
            "browser_version": version,
            "execution_environment": "headless_browser_emulation",
            "physical_device_tested": False,
            "passed": len(errors) == 0,
            "errors": errors,
        }
    )
    assert errors == [], f"[{engine_name}] Functional E2E browser errors: {errors}"
