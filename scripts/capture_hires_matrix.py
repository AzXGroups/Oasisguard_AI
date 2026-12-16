#!/usr/bin/env python3
"""Capture before/after screenshots & layout coverage metrics across all 8 target resolutions."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import requests
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[1]
RESOLUTIONS = [
    ("mobile_390x844", 390, 844, True),
    ("tablet_768x1024", 768, 1024, True),
    ("laptop_1366x768", 1366, 768, False),
    ("fhd_1920x1080", 1920, 1080, False),
    ("qhd_2560x1440", 2560, 1440, False),
    ("ultrawide_3440x1440", 3440, 1440, False),
    ("uhd4k_3840x2160", 3840, 2160, False),
    ("uhd5k_5120x2880", 5120, 2880, False),
]


def start_server(port: int, db_path: Path):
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
    env["OASISGUARD_DATABASE_PATH"] = str(db_path)
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn", "app.main:create_app", "--factory",
            "--app-dir", str(REPO_ROOT / "backend"),
            "--host", "127.0.0.1", "--port", str(port),
        ],
        cwd=str(REPO_ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    sess = requests.Session()
    sess.trust_env = False
    for _ in range(40):
        try:
            if sess.get(f"http://127.0.0.1:{port}/api/v1/health", timeout=2).status_code == 200:
                return proc, saved_proxies
        except Exception:
            pass
        time.sleep(0.25)
    proc.terminate()
    raise RuntimeError("Failed to start local server")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["before", "after"], required=True)
    parser.add_argument("--port", type=int, default=8025)
    args = parser.parse_args()

    out_dir = REPO_ROOT / "docs" / "screenshots" / "v08_hires_scaling" / args.phase
    out_dir.mkdir(parents=True, exist_ok=True)
    db_path = REPO_ROOT / f"tmp_hires_{args.phase}.db"
    proc, saved = start_server(args.port, db_path)
    base_url = f"http://127.0.0.1:{args.port}"
    metrics = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for name, w, h, is_mob in RESOLUTIONS:
                ctx = browser.new_context(
                    viewport={"width": w, "height": h},
                    is_mobile=is_mob,
                    has_touch=is_mob,
                )
                page = ctx.new_page()
                page.goto(f"{base_url}/", wait_until="networkidle")
                page.wait_for_selector(".kpi-value-pill", timeout=15000)
                time.sleep(0.3)

                m = page.evaluate("""() => {
                  const vw = window.innerWidth;
                  const vh = window.innerHeight;
                  const main = document.querySelector('.main-area');
                  const sb = document.querySelector('.sidebar');
                  const mainRect = main ? main.getBoundingClientRect() : { width: 0 };
                  const sbRect = sb && getComputedStyle(sb).display !== 'none' ? sb.getBoundingClientRect() : { width: 0 };
                  const rootFs = parseFloat(getComputedStyle(document.documentElement).fontSize);
                  const kpi = document.querySelector('.kpi-value-pill');
                  const kpiFs = kpi ? parseFloat(getComputedStyle(kpi).fontSize) : 0;
                  const overflowPx = Math.max(0, document.documentElement.scrollWidth - vw);
                  return {
                    vw, vh,
                    sidebar_px: Math.round(sbRect.width),
                    main_px: Math.round(mainRect.width),
                    used_pct: Math.round(((sbRect.width + mainRect.width) / vw) * 1000) / 10,
                    root_font_px: Math.round(rootFs * 10) / 10,
                    kpi_font_px: Math.round(kpiFs * 10) / 10,
                    overflow_px: Math.round(overflowPx),
                  };
                }""")
                m["name"] = name
                metrics.append(m)
                shot_path = out_dir / f"{args.phase}_{name}_en.png"
                page.screenshot(path=str(shot_path), full_page=False)
                print(f"[{args.phase.upper()}] {name:20s} ({w}x{h}) -> used={m['used_pct']:5.1f}% (sb={m['sidebar_px']}px, main={m['main_px']}px), root={m['root_font_px']}px, kpi={m['kpi_font_px']}px, overflow={m['overflow_px']}px")
                ctx.close()
            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        if db_path.exists():
            db_path.unlink()
        os.environ.update(saved)

    (out_dir / f"metrics_{args.phase}.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
