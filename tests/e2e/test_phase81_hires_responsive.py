"""Phase 8.1 High-Resolution Responsive Scaling QA Suite.

Verifies OasisGuard AI v0.8.0 across:
- All 8 target resolutions: 390x844, 768x1024, 1366x768, 1920x1080, 2560x1440, 3440x1440, 3840x2160 (4K), 5120x2880 (5K)
- Browser zoom & OS display scaling at 100%, 125%, 150%, and 200% (effective CSS viewports + device_scale_factor)
- Chromium, Firefox, and WebKit across English (LTR) and Arabic (RTL)
- All 6 dashboard pages (Home, My Farm, Simulation, AI Assistant, Reports, Advanced Analytics) including SVG charts & HiDPI canvases

NOTE: All checks execute in automated headless browser viewport emulation (`physical_device_tested=False`).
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
SHOTS_DIR = REPO_ROOT / "docs" / "screenshots" / "v08_hires_scaling" / "after"
API_PORT = 8026
BASE_URL = f"http://127.0.0.1:{API_PORT}"

TARGET_RESOLUTIONS = [
    ("mobile_390x844", 390, 844, True, 0.99, 15.5),
    ("tablet_768x1024", 768, 1024, True, 0.99, 15.5),
    ("laptop_1366x768", 1366, 768, False, 0.98, 15.5),
    ("fhd_1920x1080", 1920, 1080, False, 0.90, 17.5),
    ("qhd_2560x1440", 2560, 1440, False, 0.90, 19.5),
    ("ultrawide_3440x1440", 3440, 1440, False, 0.90, 22.0),
    ("uhd4k_3840x2160", 3840, 2160, False, 0.90, 23.0),
    ("uhd5k_5120x2880", 5120, 2880, False, 0.88, 26.5),
]

ZOOM_AND_SCALING_MATRIX = [
    # 5K physical display at 100%, 125%, 150%, 200% OS/browser scaling
    ("5k_100pct", 5120, 2880, 1.0),
    ("5k_125pct", 4096, 2304, 1.25),
    ("5k_150pct", 3413, 1920, 1.5),
    ("5k_200pct", 2560, 1440, 2.0),
    # FHD physical display at 100%, 125%, 150%, 200% browser zoom
    ("fhd_100pct", 1920, 1080, 1.0),
    ("fhd_125pct", 1536, 864, 1.25),
    ("fhd_150pct", 1280, 720, 1.5),
    ("fhd_200pct", 960, 540, 2.0),
]


@pytest.fixture(scope="module")
def hires_server(tmp_path_factory):
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = tmp_path_factory.mktemp("hires_api") / "uvicorn.log"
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
    env["OASISGUARD_INTERNAL_API_TOKEN"] = "hires-s2s-secret"
    env["OASISGUARD_SESSION_SECRET"] = "hires-hmac-secret"
    env["OASISGUARD_DATABASE_PATH"] = str(tmp_path_factory.mktemp("hires_db") / "hires.db")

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
        pytest.fail("Phase 8.1 HiRes QA server failed to start.")

    yield BASE_URL

    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        proc.kill()
    log_fp.close()
    os.environ.update(saved_proxies)


@pytest.mark.e2e
def test_phase81_all_eight_resolutions_and_zoom_scaling_matrix(hires_server: str):
    """Verify all 8 resolutions (390px..5120px) + 100%/125%/150%/200% zoom/DPR scaling with zero overflow or overlap."""
    errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # 1. All 8 target resolutions
        for name, w, h, is_mob, min_used_ratio, min_root_px in TARGET_RESOLUTIONS:
            ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=is_mob, has_touch=is_mob)
            page = ctx.new_page()
            page.on("pageerror", lambda err: errors.append(f"{name} pageerror: {err}"))
            page.goto(f"{hires_server}/app", wait_until="networkidle")
            page.wait_for_selector(".kpi-value-pill", timeout=15000)

            metrics = page.evaluate("""() => {
              const vw = window.innerWidth;
              const main = document.querySelector('.main-area');
              const sb = document.querySelector('.sidebar');
              const mainRect = main ? main.getBoundingClientRect() : { width: 0 };
              const sbRect = sb && getComputedStyle(sb).display !== 'none' ? sb.getBoundingClientRect() : { width: 0 };
              const rootFs = parseFloat(getComputedStyle(document.documentElement).fontSize);
              const overflowPx = Math.max(0, document.documentElement.scrollWidth - vw);
              const tiles = Array.from(document.querySelectorAll('.kpi-tile')).map(el => el.getBoundingClientRect());
              let overlap = false;
              if (tiles.length >= 2) {
                const a = tiles[0], b = tiles[1];
                overlap = !(a.right <= b.left + 1 || b.right <= a.left + 1 || a.bottom <= b.top + 1 || b.bottom <= a.top + 1);
              }
              return {
                used_ratio: (sbRect.width + mainRect.width) / vw,
                root_fs: rootFs,
                overflow_px: overflowPx,
                kpi_overlap: overlap,
              };
            }""")
            assert metrics["overflow_px"] <= 1, f"{name}: horizontal overflow {metrics['overflow_px']}px"
            assert not metrics["kpi_overlap"], f"{name}: KPI tiles overlapped"
            assert metrics["used_ratio"] >= min_used_ratio, (
                f"{name}: horizontal usage {metrics['used_ratio']:.3f} below target {min_used_ratio}"
            )
            assert metrics["root_fs"] >= min_root_px, (
                f"{name}: root font {metrics['root_fs']:.1f}px below target {min_root_px}px"
            )
            ctx.close()

        # 2. Browser zoom & OS display scaling at 100%, 125%, 150%, 200% (5K & FHD)
        for label, css_w, css_h, dpr in ZOOM_AND_SCALING_MATRIX:
            ctx = browser.new_context(
                viewport={"width": css_w, "height": css_h},
                device_scale_factor=dpr,
            )
            page = ctx.new_page()
            page.on("pageerror", lambda err: errors.append(f"{label} pageerror: {err}"))
            page.goto(f"{hires_server}/app", wait_until="networkidle")
            page.wait_for_selector(".kpi-value-pill", timeout=15000)

            zm = page.evaluate("""() => {
              const vw = window.innerWidth;
              const overflowPx = Math.max(0, document.documentElement.scrollWidth - vw);
              const topbar = document.querySelector('.topbar');
              const tr = topbar ? topbar.getBoundingClientRect() : { right: 0 };
              return { overflow_px: overflowPx, topbar_clipped: tr.right > vw + 2, dpr: window.devicePixelRatio };
            }""")
            assert zm["overflow_px"] <= 1, f"{label}: overflow {zm['overflow_px']}px"
            assert not zm["topbar_clipped"], f"{label}: topbar clipped beyond viewport"
            ctx.close()

        browser.close()

    assert errors == [], f"Phase 8.1 resolution/zoom errors: {errors}"


@pytest.mark.e2e
@pytest.mark.parametrize("engine_name", ["chromium", "firefox", "webkit"])
def test_phase81_three_browsers_4k_5k_en_ar_and_all_six_pages(hires_server: str, engine_name: str):
    """Verify Chromium, Firefox, and WebKit at ultra-high resolution across EN/AR RTL and all 6 pages (charts + canvases)."""
    errors: list[str] = []
    # Test 5K on Chromium & Firefox; 4K on WebKit (WinCairo WebKit software compositor is fast and stable at 4K)
    vw, vh = (5120, 2880) if engine_name in ("chromium", "firefox") else (3840, 2160)

    with sync_playwright() as p:
        launcher = getattr(p, engine_name)
        browser = launcher.launch(headless=True)
        ctx = browser.new_context(viewport={"width": vw, "height": vh})
        page = ctx.new_page()
        page.on("pageerror", lambda err: errors.append(f"{engine_name} pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"{engine_name} console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(f"{hires_server}/app", wait_until="networkidle")
        page.wait_for_selector(".kpi-value-pill", timeout=15000)

        # Verify all 6 dashboard pages in English
        for tab in ("home", "my_farm", "simulation", "assistant", "reports", "analytics"):
            page.locator(f"#desktop-nav button[data-page='{tab}']").click()
            time.sleep(0.35)
            overflow = page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
            assert overflow <= 1, f"{engine_name} {tab} EN overflow={overflow}px"

            if tab == "simulation":
                page.wait_for_selector("#sim-canvas-0", timeout=12000)
                time.sleep(0.3)
                c_dim = page.evaluate("""() => {
                  const c = document.getElementById('sim-canvas-0');
                  const r = c.getBoundingClientRect();
                  return { css_w: r.width, css_h: r.height, buf_w: c.width, buf_h: c.height };
                }""")
                assert c_dim["css_w"] >= 500, f"{engine_name} simulation canvas too narrow: {c_dim}"
                assert c_dim["css_h"] >= 290, f"{engine_name} simulation canvas too short: {c_dim}"
                assert c_dim["buf_w"] >= int(c_dim["css_w"] * 0.95), f"{engine_name} canvas backing buffer undersized: {c_dim}"
                if engine_name == "chromium":
                    page.screenshot(path=str(SHOTS_DIR / "after_uhd5k_5120x2880_simulation_en.png"), full_page=False)

            elif tab == "analytics":
                page.wait_for_selector(".chart-box svg", timeout=12000)
                svg_dim = page.evaluate("""() => {
                  const s = document.querySelector('.chart-box svg');
                  const r = s.getBoundingClientRect();
                  return { w: r.width, h: r.height };
                }""")
                assert svg_dim["w"] >= 600 and 180 <= svg_dim["h"] <= 760, f"{engine_name} SVG chart scaling off: {svg_dim}"
                if engine_name == "chromium":
                    page.screenshot(path=str(SHOTS_DIR / "after_uhd5k_5120x2880_analytics_en.png"), full_page=False)

        # Switch to Arabic RTL at ultra-high resolution and verify Home + zero overflow
        page.locator("#desktop-nav button[data-page='home']").click()
        page.click(".topbar-controls button[data-lang-btn='ar']")
        page.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=10000)
        time.sleep(0.25)
        ar_m = page.evaluate("""() => {
          const vw = window.innerWidth;
          const main = document.querySelector('.main-area').getBoundingClientRect();
          const sb = document.querySelector('.sidebar').getBoundingClientRect();
          return {
            dir: document.documentElement.dir,
            overflow: Math.max(0, document.documentElement.scrollWidth - vw),
            used_ratio: (sb.width + main.width) / vw,
          };
        }""")
        assert ar_m["dir"] == "rtl"
        assert ar_m["overflow"] <= 1, f"{engine_name} AR RTL overflow={ar_m['overflow']}px"
        assert ar_m["used_ratio"] >= 0.88, f"{engine_name} AR RTL low width usage: {ar_m['used_ratio']:.3f}"
        if engine_name == "chromium":
            page.screenshot(path=str(SHOTS_DIR / "after_uhd5k_5120x2880_home_ar.png"), full_page=False)

        ctx.close()
        browser.close()

    assert errors == [], f"{engine_name} high-res browser errors: {errors}"
