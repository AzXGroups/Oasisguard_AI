"""Phase 8 Playwright E2E Regression Tests — Race Safety, Zero Mixed-Language Flicker & Safe Copilot Markdown."""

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
API_PORT = 8022
BASE_URL = f"http://127.0.0.1:{API_PORT}"


@pytest.fixture(scope="module")
def phase8_server(tmp_path_factory):
    log_path = tmp_path_factory.mktemp("p8_api") / "uvicorn.log"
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
    env["OASISGUARD_INTERNAL_API_TOKEN"] = "phase8-s2s-secret"
    env["OASISGUARD_SESSION_SECRET"] = "phase8-hmac-secret"
    env["OASISGUARD_DATABASE_PATH"] = str(tmp_path_factory.mktemp("p8_db") / "p8.db")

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
        time.sleep(0.25)

    if not ready:
        proc.terminate()
        log_fp.close()
        pytest.fail("Phase 8 E2E server failed to start.")

    yield BASE_URL

    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        proc.kill()
    log_fp.close()
    os.environ.update(saved_proxies)


@pytest.mark.e2e
def test_phase8_no_stale_overwrite_no_mixed_language_and_xss_safe_markdown(phase8_server: str):
    errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1280, "height": 860})
        page = ctx.new_page()
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(f"{phase8_server}/app", wait_until="networkidle")
        page.wait_for_selector(".kpi-value-pill", timeout=12000)

        # 1. Stale dashboard prevention: delay a slow request for Normal while quickly switching to Excess (12,000 L/day)
        delay_next_normal = {"active": True}

        def _delay_normal(route):
            body = route.request.post_data or ""
            if delay_next_normal["active"] and '"reported_irrigation_l_per_day":8000' in body:
                delay_next_normal["active"] = False
                time.sleep(0.9)
            route.continue_()

        page.route("**/api/v1/analyze", _delay_normal)
        page.select_option("#global-source-select", "demo:normal")
        time.sleep(0.1)
        page.select_option("#global-source-select", "demo:excess")
        page.wait_for_function("() => document.body.innerText.includes('12,000')", timeout=10000)
        # Wait past the delayed 0.9s Normal response and assert 12,000 L/day was NOT overwritten back to 8,000 L/day
        time.sleep(1.1)
        assert "12,000" in page.inner_text("#view-root")
        page.unroute("**/api/v1/analyze")

        # 2. Zero temporary mixed-language content during EN -> AR switch (instant client-side re-render, and Simulation refreshes localized vfState)
        page.click(".topbar-controls button[data-lang-btn='ar']")
        time.sleep(0.05)
        immediate_txt = page.inner_text("#view-root")
        assert page.evaluate("() => document.documentElement.dir") == "rtl"
        assert "Estimated crop water need" not in immediate_txt
        assert "الاحتياج المائي" in immediate_txt
        page.click(".topbar-controls button[data-lang-btn='en']")
        page.wait_for_function("() => document.documentElement.dir === 'ltr'", timeout=10000)

        # 3. Safe Markdown formatting & XSS neutralization in AI Assistant
        page.locator("#desktop-nav button[data-page='assistant']").click()
        page.wait_for_selector("#chat-input", timeout=8000)

        def _mock_md_xss(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=(
                    '{"reply":"### Daily Water Summary\\n\\n'
                    'Your palms need **6,353 L/day** (`127 L/palm`).\\n\\n'
                    '- Check drip lines\\n- Confirm soil ECe\\n\\n'
                    '> **Important note**: Modeled advisory only. '
                    '<script>window.__xss=1</script><img src=x onerror=\\"window.__xss=2\\">",'
                    '"mode":"offline_deterministic_fallback"}'
                ),
            )

        page.route("**/api/v1/copilot/chat", _mock_md_xss)
        page.fill("#chat-input", "Test markdown and xss safety")
        page.click("#chat-form button[type='submit']")
        page.wait_for_selector(".chat-bubble.assistant .chat-md strong", timeout=10000)

        bubble_html = page.inner_html(".chat-bubble.assistant .chat-md")
        bubble_txt = page.inner_text(".chat-bubble.assistant .chat-md")
        assert "<strong>6,353 L/day</strong>" in bubble_html
        assert "<code>127 L/palm</code>" in bubble_html
        assert '<ul class="chat-list">' in bubble_html
        assert '<blockquote class="chat-quote">' in bubble_html
        assert "**" not in bubble_txt
        assert "<script>" not in bubble_html.lower()
        assert "&lt;script&gt;" in bubble_html
        assert page.evaluate("() => window.__xss") is None

        ctx.close()
        browser.close()

    assert errors == [], f"Phase 8 E2E browser errors: {errors}"


@pytest.mark.e2e
def test_phase8_parallel_startup_has_no_session_race_and_hist_sim_renders_365d_tables(phase8_server: str):
    """Delay /session/demo during parallel bootstrap while user immediately submits Copilot chat -> single handshake, zero 401s."""
    errors: list[str] = []
    session_calls = {"count": 0}
    copilot_statuses: list[int] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1280, "height": 860})
        page = ctx.new_page()
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        def _delay_session(route):
            session_calls["count"] += 1
            time.sleep(0.55)
            route.continue_()

        page.on("response", lambda r: copilot_statuses.append(r.status) if "/api/v1/copilot/chat" in r.url else None)
        page.route("**/api/v1/session/demo", _delay_session)

        page.goto(f"{phase8_server}/app", wait_until="domcontentloaded")
        # Immediately switch to AI Assistant and submit while /session/demo is still delayed in parallel bootstrap!
        page.wait_for_selector("#desktop-nav button[data-page='assistant']", timeout=8000)
        page.click("#desktop-nav button[data-page='assistant']")
        page.wait_for_selector("#chat-input", timeout=8000)
        page.fill("#chat-input", "How much water do my date palms need today?")
        page.click("#chat-form button[type='submit']")
        page.wait_for_selector(".chat-bubble.assistant .chat-md strong", timeout=15000)

        assert session_calls["count"] == 1, f"Expected single-flight session handshake, got {session_calls['count']}"
        assert copilot_statuses == [200], f"Expected zero 401 races on Copilot during parallel startup, got {copilot_statuses}"

        # Also verify Simulation page renders the genuine 365-day historical comparison tables inside #hist-sim-panel
        page.click("#desktop-nav button[data-page='simulation']")
        page.wait_for_selector("#btn-run-hist-sim", timeout=10000)
        page.click("#btn-run-hist-sim")
        page.wait_for_selector("#hist-sim-panel table.og-table", timeout=15000)
        panel_txt = page.inner_text("#hist-sim-panel")
        assert "365d" in panel_txt and "Fixed Baseline" in panel_txt and "Uncertainty-Aware" in panel_txt

        ctx.close()
        browser.close()

    assert errors == [], f"Parallel startup / historical UI errors: {errors}"
