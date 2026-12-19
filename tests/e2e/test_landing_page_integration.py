"""Regression tests for the animated OasisGuard AI landing page (/) and dashboard (/app) integration.

Covers ANTIGRAVITY_INTEGRATION.md acceptance criteria:
- Route separation (/ landing, /app & /app/ dashboard, /?source=pwa & /?page=... legacy preserved)
- Static asset versioning, cache headers, manifest identity preservation & SW offline isolation
- Honest modeled-evidence figures and intact external research / YouTube links
- Zero /api/* or provider requests on landing-only visits
- Canvas animation frame progression, pause/play motion toggle, and reduced-motion mode
- English LTR / Arabic RTL switching, Yearly/Daily comparison chart, desktop & mobile touch scroll
- Standalone PWA redirect from plain / to /app and service worker cache upgrade
"""

from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys
import time

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
import pytest
import requests

from app.config import get_settings

REPO_ROOT = Path(__file__).resolve().parents[2]
LANDING_PORT = 8027
BASE_URL = f"http://127.0.0.1:{LANDING_PORT}"


def test_landing_routes_manifest_sw_and_evidence_integrity(tmp_path):
    orig_db = os.environ.get("OASISGUARD_DATABASE_PATH")
    os.environ["OASISGUARD_DATABASE_PATH"] = str(tmp_path / "landing_api.db")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    client = TestClient(app)
    try:
        # 1. Root serves landing page, /app serves dashboard, legacy deep links preserved
        landing = client.get("/")
        assert landing.status_code == 200
        assert "Every drop" in landing.text
        assert "id=\"water\"" in landing.text
        assert "oasisguard-ai-demo.onrender.com" not in landing.text
        assert landing.text.count('href="/app"') == 3
        assert "https://youtu.be/G0EWEUMcWp0" in landing.text
        assert "OasisGuard_AI_Scientific_Research_Dossier_Final.pdf" in landing.text
        assert "OasisGuard_AI_Numerical_Verification_Report.pdf" in landing.text
        for honest_token in ("21.4", "365", "938.2", "4,380", "3,441.8", "synthetic", "AzX"):
            assert honest_token in landing.text

        for dash_path in ("/app", "/app/", "/?source=pwa", "/?page=simulation", "/?page=my_farm"):
            r = client.get(dash_path)
            assert r.status_code == 200, f"Expected 200 for {dash_path}"
            assert 'id="view-root"' in r.text, f"Expected dashboard shell for {dash_path}"
            assert 'id="mobile-nav"' in r.text

        # 2. Landing static assets and cache headers
        for path in (
            "/static/landing/style.css",
            "/static/landing/app.js",
            "/static/landing/water.js",
        ):
            r = client.get(path)
            assert r.status_code == 200
            cc = r.headers.get("Cache-Control", "").lower()
            assert "no-cache" in cc and "must-revalidate" in cc
            assert "no-store" not in cc

        for img_path in ("/static/landing/assets/palms.jpg", "/static/landing/assets/drip.jpg"):
            r = client.get(img_path)
            assert r.status_code == 200
            assert len(r.content) > 100_000
            assert "max-age=86400" in r.headers.get("Cache-Control", "")

        # 3. Manifest preserves identity (id="/", scope="/") and launches /app?source=pwa
        manifest = client.get("/manifest.json").json()
        assert manifest["id"] == "/"
        assert manifest["scope"] == "/"
        assert manifest["start_url"] == "/app?source=pwa"
        assert all(s["url"].startswith("/app?page=") for s in manifest["shortcuts"])

        # 4. Service worker pre-caches both shells and versioned landing+dashboard assets
        sw_text = client.get("/sw.js").text
        assert re.search(r'const CACHE_NAME = "oasisguard-shell-v\d+"', sw_text)
        assert '"/app"' in sw_text and '"/app?source=pwa"' in sw_text and '"/"' in sw_text
        assert "isDashboardNavigation" in sw_text
        for match in re.findall(r'(?:src|href)="(/static/landing/[^"?]+\?v=[^"]+)"', landing.text):
            assert f'"{match}"' in sw_text, f"Missing versioned landing asset in sw.js: {match}"
            assert client.get(match).status_code == 200
    finally:
        get_settings.cache_clear()
        if orig_db is None:
            os.environ.pop("OASISGUARD_DATABASE_PATH", None)
        else:
            os.environ["OASISGUARD_DATABASE_PATH"] = orig_db


@pytest.fixture(scope="module")
def landing_server(tmp_path_factory):
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join([str(REPO_ROOT / "src"), str(REPO_ROOT / "backend")])
    env["NO_PROXY"] = "127.0.0.1,localhost,::1"
    env["OASISGUARD_PUBLIC_DEMO_MODE"] = "true"
    env["OASISGUARD_DATABASE_PATH"] = str(tmp_path_factory.mktemp("landing_db") / "landing.db")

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
            str(LANDING_PORT),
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
def test_landing_animation_i18n_scroll_cta_and_offline_pwa(landing_server: str, tmp_path):
    errors: list[str] = []
    api_calls_on_landing: list[str] = []
    external_calls_on_landing: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # 1. Desktop 1440x900: animation, pause/play, language toggle, yearly/daily chart, zero API calls, CTA -> /app
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

        def _track_req(req):
            url = req.url
            if url.startswith(landing_server):
                if "/api/" in url:
                    api_calls_on_landing.append(url)
            elif url.startswith("http"):
                external_calls_on_landing.append(url)

        page.on("request", _track_req)
        page.goto(f"{landing_server}/", wait_until="networkidle")
        page.wait_for_function("() => document.querySelector('#water')?.width > 0", timeout=10000)
        page.wait_for_timeout(500)

        assert api_calls_on_landing == [], f"Landing must not call /api/*: {api_calls_on_landing}"
        assert external_calls_on_landing == [], f"Landing must not call external providers: {external_calls_on_landing}"

        # Canvas moves across frames
        frame1 = page.evaluate("() => document.querySelector('#water').toDataURL()")
        page.wait_for_timeout(650)
        frame2 = page.evaluate("() => document.querySelector('#water').toDataURL()")
        assert frame1 != frame2, "Expected water refraction canvas to animate across frames"

        # Pause motion freezes animation
        page.click("#motion")
        assert page.evaluate("() => document.documentElement.classList.contains('still')")
        assert "Play motion" in page.inner_text("#motion")
        paused1 = page.evaluate("() => document.querySelector('#water').toDataURL()")
        page.wait_for_timeout(450)
        paused2 = page.evaluate("() => document.querySelector('#water').toDataURL()")
        assert paused1 == paused2, "Expected paused canvas to remain static"
        page.click("#motion")
        assert not page.evaluate("() => document.documentElement.classList.contains('still')")

        # Yearly / Daily comparison toggle
        assert "4,380 m³/year" in page.inner_text(".comparison")
        page.click("[data-mode='day']")
        assert "12,000 L/day" in page.inner_text(".comparison")
        assert "9,430 L/day" in page.inner_text(".comparison")

        # Desktop English overflow check
        assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")

        # Language switch EN -> AR RTL
        page.click("#lang")
        page.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=5000)
        assert "لكل قطرة" in page.inner_text("h1")
        assert "لتر/يوم" in page.inner_text(".comparison")
        assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
        page.click("[data-mode='year']")
        assert "م³/سنة" in page.inner_text(".comparison")

        # Switch back to EN and click CTA -> /app (wait for dashboard + API session)
        page.click("#lang")
        page.wait_for_function("() => document.documentElement.dir === 'ltr'", timeout=5000)
        page.remove_listener("request", _track_req)
        page.locator(".header a.button[href='/app']").click()
        page.wait_for_url(f"{landing_server}/app", timeout=10000)
        page.wait_for_selector(".kpi-value-pill", timeout=12000)
        ctx.close()

        # 2. Reduced motion automatically loads in .still state
        rctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        rpage = rctx.new_page()
        rpage.goto(f"{landing_server}/", wait_until="networkidle")
        assert rpage.evaluate("() => document.documentElement.classList.contains('still')")
        assert "Play motion" in rpage.inner_text("#motion")
        rctx.close()

        # 3. Mobile 390x844 touch scroll + EN/AR overflow
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
        mpage = mctx.new_page()
        mpage.on("pageerror", lambda e: errors.append(f"mobile pageerror: {e}"))
        mpage.goto(f"{landing_server}/", wait_until="networkidle")
        mpage.wait_for_function("() => document.querySelector('#water')?.width > 0", timeout=10000)
        assert mpage.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")

        cdp = mctx.new_cdp_session(mpage)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 195, "y": 560}]})
        for y in range(535, 160, -25):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 195, "y": y}]})
            time.sleep(0.015)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        time.sleep(0.3)
        assert mpage.evaluate("() => window.scrollY") > 150

        mpage.click("#lang")
        mpage.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=5000)
        assert mpage.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
        mctx.close()

        # 4. Standalone PWA on plain / redirects straight to /app
        sctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        sctx.add_init_script("""
          const orig = window.matchMedia.bind(window);
          window.matchMedia = (q) => q.includes('display-mode: standalone')
            ? { matches: true, media: q, onchange: null, addListener(){}, removeListener(){}, addEventListener(){}, removeEventListener(){}, dispatchEvent(){return false;} }
            : orig(q);
        """)
        spage = sctx.new_page()
        spage.goto(f"{landing_server}/", wait_until="networkidle")
        spage.wait_for_url(f"{landing_server}/app", timeout=10000)
        spage.wait_for_selector("#view-root", timeout=10000)

        # 5. Service Worker upgrades old cache (seed legacy cache BEFORE SW registers/activates)
        uctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        upage = uctx.new_page()
        upage.goto(f"{landing_server}/manifest.json", wait_until="networkidle")
        upage.evaluate("async () => { await caches.open('oasisguard-shell-v094'); }")
        upage.goto(f"{landing_server}/app?source=pwa", wait_until="networkidle")
        upage.wait_for_function(
            "async () => { const reg = await navigator.serviceWorker.ready; return !!reg.active; }",
            timeout=10000,
        )
        upage.wait_for_function(
            "async () => !(await caches.keys()).includes('oasisguard-shell-v094')",
            timeout=10000,
        )
        sw_body = requests.get(f"{landing_server}/sw.js", timeout=5, proxies={"http": None, "https": None}).text
        sw_cache_name = re.search(r'const CACHE_NAME = "(oasisguard-shell-v\d+)"', sw_body).group(1)
        cache_audit = upage.evaluate(f"""async () => {{
          const keys = await caches.keys();
          const c = await caches.open('{sw_cache_name}');
          const reqs = (await c.keys()).map(r => new URL(r.url).pathname + new URL(r.url).search);
          return {{ keys, reqs }};
        }}""")
        assert sw_cache_name in cache_audit["keys"]
        assert "oasisguard-shell-v094" not in cache_audit["keys"]
        assert "/app" in cache_audit["reqs"]
        assert not any("/api/" in r for r in cache_audit["reqs"])

        uctx.set_offline(True)
        upage.goto(f"{landing_server}/app?source=pwa", wait_until="domcontentloaded")
        assert upage.locator("#view-root").count() == 1
        assert upage.locator("#water").count() == 0, "Offline dashboard must NEVER return landing page!"
        uctx.close()
        sctx.close()

        browser.close()

    assert errors == [], f"Landing integration browser errors: {errors}"
