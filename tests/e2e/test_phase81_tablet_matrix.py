"""Phase 8.1 High-Resolution Tablet Responsive QA Matrix.

Tests actual CSS logical viewport dimensions (accounting for native 2x device pixel ratios),
portrait & landscape orientations, split-screen multitasking widths, real touch `.tap()`
interactions, HiDPI canvas backing buffers, Arabic RTL, and safe-area inset CSS rules for:
  - High-resolution Android tablet: 2560x1600 physical @ 2x -> 1280x800 (L) / 800x1280 (P)
  - iPad Air:                      2360x1640 physical @ 2x -> 1180x820 (L) / 820x1180 (P)
  - 11-inch iPad Pro:              2420x1668 physical @ 2x -> 1210x834 (L) / 834x1210 (P)
  - 13-inch iPad Pro:              2752x2064 physical @ 2x -> 1376x1032 (L) / 1032x1376 (P)

NOTE: All tests run under automated headless browser emulation (`physical_device_tested=False`)
using Chromium (Android tablet) and WebKit (iPadOS Safari) and do not replace physical tablet QA.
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
SHOTS_DIR = REPO_ROOT / "docs" / "screenshots" / "v08_hires_scaling" / "tablets"
API_PORT = 8027
BASE_URL = f"http://127.0.0.1:{API_PORT}"

# (device_id, engine, physical_desc, dpr, orientation_or_mode, css_w, css_h, save_shot)
TABLET_MATRIX = [
    # 1. High-resolution Android tablet (2560 x 1600 @ 2x -> 1280 x 800 CSS)
    ("android_tab_2560x1600", "chromium", "2560x1600", 2.0, "landscape", 1280, 800, True),
    ("android_tab_2560x1600", "chromium", "2560x1600", 2.0, "portrait", 800, 1280, True),
    ("android_tab_2560x1600", "chromium", "2560x1600", 2.0, "split_50_50", 640, 800, True),
    ("android_tab_2560x1600", "chromium", "2560x1600", 2.0, "split_one_third", 427, 800, False),
    # 2. iPad Air (2360 x 1640 @ 2x -> 1180 x 820 CSS)
    ("ipad_air_2360x1640", "webkit", "2360x1640", 2.0, "landscape", 1180, 820, True),
    ("ipad_air_2360x1640", "webkit", "2360x1640", 2.0, "portrait", 820, 1180, True),
    ("ipad_air_2360x1640", "webkit", "2360x1640", 2.0, "split_50_50", 590, 820, False),
    ("ipad_air_2360x1640", "webkit", "2360x1640", 2.0, "slide_over", 375, 820, False),
    # 3. 11-inch iPad Pro (2420 x 1668 @ 2x -> 1210 x 834 CSS)
    ("ipad_pro_11_2420x1668", "webkit", "2420x1668", 2.0, "landscape", 1210, 834, True),
    ("ipad_pro_11_2420x1668", "webkit", "2420x1668", 2.0, "portrait", 834, 1210, True),
    ("ipad_pro_11_2420x1668", "webkit", "2420x1668", 2.0, "split_50_50", 605, 834, False),
    ("ipad_pro_11_2420x1668", "webkit", "2420x1668", 2.0, "slide_over", 375, 834, False),
    # 4. 13-inch iPad Pro (2752 x 2064 @ 2x -> 1376 x 1032 CSS)
    ("ipad_pro_13_2752x2064", "webkit", "2752x2064", 2.0, "landscape", 1376, 1032, True),
    ("ipad_pro_13_2752x2064", "webkit", "2752x2064", 2.0, "portrait", 1032, 1376, True),
    ("ipad_pro_13_2752x2064", "webkit", "2752x2064", 2.0, "split_two_thirds", 917, 1032, True),
    ("ipad_pro_13_2752x2064", "webkit", "2752x2064", 2.0, "split_50_50", 688, 1032, False),
    ("ipad_pro_13_2752x2064", "webkit", "2752x2064", 2.0, "split_one_third", 458, 1032, False),
]


@pytest.fixture(scope="module")
def tablet_server(tmp_path_factory):
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = tmp_path_factory.mktemp("tab_api") / "uvicorn.log"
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
    env["OASISGUARD_INTERNAL_API_TOKEN"] = "tablet-s2s-secret"
    env["OASISGUARD_SESSION_SECRET"] = "tablet-hmac-secret"
    env["OASISGUARD_DATABASE_PATH"] = str(tmp_path_factory.mktemp("tab_db") / "tab.db")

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
        pytest.fail("Tablet QA server failed to start.")

    yield BASE_URL

    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        proc.kill()
    log_fp.close()
    os.environ.update(saved_proxies)


@pytest.mark.e2e
def test_phase81_highres_tablets_orientations_split_screen_touch_dpr_and_safe_areas(tablet_server: str):
    """Verify Android 2560x1600, iPad Air, 11-inch & 13-inch iPad Pro across portrait, landscape & split-screen."""
    css_text = (REPO_ROOT / "backend" / "app" / "static" / "styles.css").read_text(encoding="utf-8")
    for inset_token in (
        "env(safe-area-inset-top",
        "env(safe-area-inset-bottom",
        "env(safe-area-inset-left",
        "env(safe-area-inset-right",
    ):
        assert inset_token in css_text, f"Missing safe-area CSS token: {inset_token}"

    errors: list[str] = []
    recorded: list[dict] = []

    with sync_playwright() as p:
        browsers = {
            "chromium": p.chromium.launch(headless=True),
            "webkit": p.webkit.launch(headless=True),
        }
        try:
            for dev_id, engine, phys, dpr, mode, css_w, css_h, save_shot in TABLET_MATRIX:
                ctx = browsers[engine].new_context(
                    viewport={"width": css_w, "height": css_h},
                    device_scale_factor=dpr,
                    is_mobile=True,
                    has_touch=True,
                )
                page = ctx.new_page()
                page.on("pageerror", lambda err, k=f"{dev_id}:{mode}": errors.append(f"{k} pageerror: {err}"))
                page.on(
                    "console",
                    lambda msg, k=f"{dev_id}:{mode}": errors.append(f"{k} console.{msg.type}: {msg.text}")
                    if msg.type == "error"
                    else None,
                )

                page.goto(f"{tablet_server}/app", wait_until="networkidle")
                page.wait_for_selector(".kpi-value-pill", timeout=15000)

                m = page.evaluate("""() => {
                  const vw = window.innerWidth;
                  const vh = window.innerHeight;
                  const overflowPx = Math.max(0, document.documentElement.scrollWidth - vw);
                  const sb = document.querySelector('.sidebar');
                  const bnav = document.querySelector('.bottom-nav');
                  const sbVis = sb && getComputedStyle(sb).display !== 'none';
                  const bnavVis = bnav && getComputedStyle(bnav).display !== 'none';
                  const navSelector = sbVis ? '#desktop-nav .nav-btn' : '#mobile-nav .bnav-btn';
                  const navMinH = Math.min(...Array.from(document.querySelectorAll(navSelector)).map(el => el.getBoundingClientRect().height));
                  const tiles = Array.from(document.querySelectorAll('.kpi-tile')).map(el => el.getBoundingClientRect());
                  let kpiOverlap = false;
                  if (tiles.length >= 2) {
                    const a = tiles[0], b = tiles[1];
                    kpiOverlap = !(a.right <= b.left + 1 || b.right <= a.left + 1 || a.bottom <= b.top + 1 || b.bottom <= a.top + 1);
                  }
                  const topbar = document.querySelector('.topbar').getBoundingClientRect();
                  return {
                    css_w: vw, css_h: vh,
                    dpr: window.devicePixelRatio,
                    overflow_px: Math.round(overflowPx),
                    nav_mode: sbVis ? 'sidebar' : (bnavVis ? 'bottom_nav' : 'none'),
                    nav_min_touch_h: Math.round(navMinH),
                    kpi_overlap: kpiOverlap,
                    topbar_clipped: topbar.right > vw + 2,
                  };
                }""")

                assert m["dpr"] == dpr, f"{dev_id}:{mode} unexpected DPR {m['dpr']}"
                assert m["overflow_px"] <= 1, f"{dev_id}:{mode} ({css_w}x{css_h}) overflow={m['overflow_px']}px"
                assert not m["kpi_overlap"], f"{dev_id}:{mode} KPI tiles overlapped"
                assert not m["topbar_clipped"], f"{dev_id}:{mode} topbar clipped"
                assert m["nav_mode"] in ("sidebar", "bottom_nav"), f"{dev_id}:{mode} navigation missing"
                assert m["nav_min_touch_h"] >= 44, f"{dev_id}:{mode} nav touch target < 44px: {m['nav_min_touch_h']}px"

                if save_shot:
                    page.screenshot(path=str(SHOTS_DIR / f"{dev_id}_{mode}_{css_w}x{css_h}.png"), full_page=False)

                # Real touch interaction (.tap()) on key landscape & portrait profiles
                if mode in ("landscape", "portrait"):
                    nav_prefix = "#desktop-nav" if m["nav_mode"] == "sidebar" else "#mobile-nav"
                    page.locator(f"{nav_prefix} button[data-page='simulation']").tap()
                    page.wait_for_selector("#sim-canvas-0", timeout=12000)
                    time.sleep(0.25)
                    canvas_info = page.evaluate("""() => {
                      const c = document.getElementById('sim-canvas-0');
                      const r = c.getBoundingClientRect();
                      return {
                        css_w: Math.round(r.width),
                        css_h: Math.round(r.height),
                        buf_w: c.width,
                        buf_h: c.height,
                        overflow_px: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
                      };
                    }""")
                    assert canvas_info["overflow_px"] <= 1, f"{dev_id}:{mode} Simulation overflow={canvas_info['overflow_px']}px"
                    # DPR=2 HiDPI canvas buffer verification (backing buffer ~ 2x CSS width)
                    assert canvas_info["buf_w"] >= int(canvas_info["css_w"] * 1.8), (
                        f"{dev_id}:{mode} canvas not Retina 2x sharp: {canvas_info}"
                    )

                    # Tap AI Assistant & switch Arabic RTL via touch tap on 13" iPad Pro & Android tablet
                    if dev_id in ("android_tab_2560x1600", "ipad_pro_13_2752x2064") and mode == "landscape":
                        page.locator(f"{nav_prefix} button[data-page='analytics']").tap()
                        page.wait_for_selector(".chart-box svg", timeout=12000)
                        assert page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)") <= 1
                        page.locator(f"{nav_prefix} button[data-page='home']").tap()
                        lang_sel = ".topbar-controls button[data-lang-btn='ar']" if m["nav_mode"] == "sidebar" else ".mobile-bar button[data-lang-btn='ar']"
                        page.locator(lang_sel).tap()
                        page.wait_for_function("() => document.documentElement.dir === 'rtl'", timeout=10000)
                        assert page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)") <= 1
                        page.screenshot(path=str(SHOTS_DIR / f"{dev_id}_{mode}_{css_w}x{css_h}_ar.png"), full_page=False)

                recorded.append({
                    "device": dev_id,
                    "physical": phys,
                    "engine": engine,
                    "mode": mode,
                    **m,
                })
                ctx.close()
        finally:
            for b in browsers.values():
                b.close()

    (SHOTS_DIR / "tablet_matrix_metrics.json").write_text(json.dumps(recorded, indent=2), encoding="utf-8")
    assert errors == [], f"Tablet matrix browser errors: {errors}"
