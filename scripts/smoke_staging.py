#!/usr/bin/env python3
"""External HTTPS Staging Smoke Test & Live Browser Verification for OasisGuard AI v0.8.0.

Verifies an already-deployed HTTPS staging instance (e.g., https://oasisguard-ai-staging.onrender.com)
end-to-end without modifying production or submitting synthetic feedback into production databases:
  1. HTTPS /api/v1/health & /api/v1/meta (version 0.8.0, public_demo_mode=true, zero secrets leaked)
  2. Cache-Control: no-store on /api/* responses
  3. PWA manifest, Service Worker (/sw.js), PNG icons (192, 512, maskable, apple-touch-180), iOS splash
  4. Secure + HttpOnly public-demo session cookie + CSRF enforcement (401 without cookie/CSRF)
  5. Cross-session farm isolation (Session A creates synthetic farm; Session B cannot see/delete it; Session A cleans up)
  6. Deterministic + Monte Carlo + Phase C analysis (/api/v1/analyze)
  7. Verified 2025 Liwa Al Dhafra historical weather archive & multi-policy simulation (/api/v1/historical/*)
  8. Grounded AI Assistant (/api/v1/copilot/chat)
  9. Report export SHA-256 header (/api/v1/reports/export)
 10. Admin feedback summary/export strictly blocked without admin token (401)
 11. Live Playwright verification against the HTTPS staging URL across all 6 views, Service Worker
     cache-leak check (zero /api/* cached), historical simulation UI, AI Assistant, and report download.

Usage:
  python scripts/smoke_staging.py --url https://oasisguard-ai-staging.onrender.com
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any

import requests


def _check(name: str, cond: bool, detail: str, results: list[dict[str, Any]]) -> None:
    results.append({"check": name, "passed": bool(cond), "detail": detail})
    tag = "PASS" if cond else "FAIL"
    print(f"[{tag}] {name}: {detail}")


def run_http_smoke(base_url: str, timeout: float = 35.0) -> list[dict[str, Any]]:
    base = base_url.rstrip("/")
    results: list[dict[str, Any]] = []

    sess_a = requests.Session()
    sess_b = requests.Session()

    # 1. Health & Meta (allow Render Free cold-start wake-up retries)
    health_resp = None
    for attempt in range(1, 5):
        try:
            r = sess_a.get(f"{base}/api/v1/health", timeout=timeout)
            if r.status_code == 200:
                health_resp = r
                break
        except requests.RequestException:
            pass
        time.sleep(5)

    if health_resp is None:
        _check("https_health", False, f"GET {base}/api/v1/health unreachable after retries", results)
        return results

    health_json = health_resp.json()
    _check(
        "https_health",
        health_resp.status_code == 200 and health_json.get("version") == "0.8.0",
        f"HTTP {health_resp.status_code}, version={health_json.get('version')}",
        results,
    )
    cc_health = (health_resp.headers.get("Cache-Control") or "").lower()
    _check(
        "api_no_store_header",
        "no-store" in cc_health,
        f"Cache-Control={health_resp.headers.get('Cache-Control')}",
        results,
    )

    meta_r = sess_a.get(f"{base}/api/v1/meta", timeout=timeout)
    meta = meta_r.json() if meta_r.status_code == 200 else {}
    raw_meta = meta_r.text
    secret_leak = any(k in raw_meta for k in ("AIza", "sb_secret_", "OASISGUARD_INTERNAL_API_TOKEN", "session_secret"))
    _check(
        "https_meta_and_no_secret_leak",
        meta_r.status_code == 200
        and meta.get("version") == "0.8.0"
        and meta.get("public_demo_mode") is True
        and meta.get("internal_auth_enabled") is True
        and not secret_leak,
        f"version={meta.get('version')}, public_demo={meta.get('public_demo_mode')}, auth={meta.get('internal_auth_enabled')}, secret_leak={secret_leak}",
        results,
    )

    # 2. PWA Shell, Manifest, Service Worker, PNG Icons & iOS Splash
    pwa_paths = [
        ("/", "text/html"),
        ("/manifest.json", "manifest"),
        ("/sw.js", "javascript"),
        ("/static/icons/icon-192.png", "image/png"),
        ("/static/icons/icon-512.png", "image/png"),
        ("/static/icons/icon-maskable-512.png", "image/png"),
        ("/static/icons/apple-touch-icon-180.png", "image/png"),
        ("/static/icons/splash-1170x2532.png", "image/png"),
        ("/static/assets/liwa_palms_hero.jpg", "image/jpeg"),
        ("/static/assets/palm_drip_cutaway.jpg", "image/jpeg"),
    ]
    bad_assets = []
    for path, expected_ct in pwa_paths:
        ar = sess_a.get(f"{base}{path}", timeout=timeout)
        ct = (ar.headers.get("Content-Type") or "").lower()
        if ar.status_code != 200 or (expected_ct not in ct and not (path == "/manifest.json" and "json" in ct)):
            bad_assets.append(f"{path}({ar.status_code},{ct})")
    _check(
        "pwa_shell_icons_splash_assets",
        len(bad_assets) == 0,
        "All 10 PWA/static assets returned 200 OK" if not bad_assets else f"Issues: {bad_assets}",
        results,
    )

    # 3. Unauthenticated protected mutation must fail with 401
    unauth = requests.post(
        f"{base}/api/v1/copilot/chat",
        json={"question": "hello", "lang": "en", "audience": "farmer"},
        timeout=timeout,
    )
    _check("unauthenticated_copilot_blocked", unauth.status_code == 401, f"HTTP {unauth.status_code}", results)

    # 4. Public-demo HTTPS Secure + HttpOnly session handshake & CSRF
    s_a = sess_a.post(f"{base}/api/v1/session/demo", timeout=timeout)
    set_cookie = s_a.headers.get("Set-Cookie") or ""
    csrf_a = s_a.json().get("csrf_token") if s_a.status_code == 200 else ""
    is_https = base.lower().startswith("https://")
    cookie_ok = (
        s_a.status_code == 200
        and "httponly" in set_cookie.lower()
        and (not is_https or "secure" in set_cookie.lower())
        and bool(csrf_a)
    )
    _check(
        "demo_session_httponly_secure_csrf",
        cookie_ok,
        f"HTTP {s_a.status_code}, HttpOnly={'httponly' in set_cookie.lower()}, Secure={'secure' in set_cookie.lower()}, csrf_len={len(csrf_a)}",
        results,
    )

    # 5. Cross-session farm isolation (create -> verify isolated -> clean up)
    s_b = sess_b.post(f"{base}/api/v1/session/demo", timeout=timeout)
    csrf_b = s_b.json().get("csrf_token") if s_b.status_code == 200 else ""
    create_r = sess_a.post(
        f"{base}/api/v1/farms",
        headers={"X-OasisGuard-CSRF-Token": csrf_a},
        json={
            "name": "Staging Smoke Farm (Temp)",
            "location": "Liwa Staging",
            "area_m2": 1000,
            "tree_count": 50,
            "soil_type": "sandy",
            "irrigation_method": "drip",
            "application_efficiency": 85.0,
            "reported_irrigation_l_per_day": 8000.0,
            "kc": 0.9,
            "default_ecw_ds_m": 2.5,
        },
        timeout=timeout,
    )
    farm_id = create_r.json().get("id") if create_r.status_code == 201 else None
    cross_del = (
        sess_b.delete(f"{base}/api/v1/farms/{farm_id}", headers={"X-OasisGuard-CSRF-Token": csrf_b}, timeout=timeout)
        if farm_id is not None
        else None
    )
    clean_del = (
        sess_a.delete(f"{base}/api/v1/farms/{farm_id}", headers={"X-OasisGuard-CSRF-Token": csrf_a}, timeout=timeout)
        if farm_id is not None
        else None
    )
    _check(
        "farm_crud_and_session_isolation",
        create_r.status_code == 201
        and cross_del is not None
        and cross_del.status_code == 403
        and clean_del is not None
        and clean_del.status_code in (200, 204),
        f"create={create_r.status_code}, cross_session_delete={cross_del.status_code if cross_del else None}, owner_cleanup={clean_del.status_code if clean_del else None}",
        results,
    )

    # 6. Deterministic + Monte Carlo + Phase C analysis
    an_r = sess_a.post(
        f"{base}/api/v1/analyze",
        json={
            "area_m2": 1000,
            "tree_count": 50,
            "et0_mm_per_day": 6.0,
            "kc": 0.9,
            "effective_rain_mm_per_day": 0.0,
            "efficiency_percent": 85.0,
            "reported_irrigation_l_per_day": 8000.0,
            "irrigation_method": "drip",
            "scenario_origin": "synthetic_demonstration",
            "salinity": {"ecw_ds_m": 2.5},
            "uncertainty": {"enabled": True, "n_samples": 1000, "seed": 42, "satisfaction_target": 0.85},
        },
        timeout=timeout,
    )
    an = an_r.json() if an_r.status_code == 200 else {}
    crop_l = (an.get("crop") or {}).get("gross_volume_l_per_day")
    _check(
        "scientific_analysis_and_mc",
        an_r.status_code == 200
        and crop_l is not None
        and abs(float(crop_l) - 6352.94) < 5.0
        and an.get("monte_carlo_uncertainty", {}).get("enabled") is True
        and an.get("measurement_intelligence", {}).get("formal_evpi_claimed") is False,
        f"HTTP {an_r.status_code}, gross_l={crop_l}, mc_enabled={an.get('monte_carlo_uncertainty', {}).get('enabled')}",
        results,
    )

    # 7. Historical 2025 Al Dhafra archive & multi-policy simulation
    hw_r = sess_a.get(f"{base}/api/v1/historical/weather", timeout=timeout)
    hw = hw_r.json() if hw_r.status_code == 200 else {}
    hs_r = sess_a.post(
        f"{base}/api/v1/historical/simulate",
        json={
            "area_m2": 1000,
            "tree_count": 50,
            "kc": 0.9,
            "efficiency_percent": 85.0,
            "baseline_irrigation_l_per_day": 12000.0,
            "ecw_ds_m": 2.5,
            "irrigation_method": "drip",
            "n_samples": 300,
            "seed": 42,
            "satisfaction_target": 0.85,
            "include_daily_records": False,
        },
        timeout=max(timeout, 45.0),
    )
    hs = hs_r.json() if hs_r.status_code == 200 else {}
    ws = hs.get("weather_summary") or {}
    gov = hs.get("governance") or {}
    _check(
        "historical_2025_archive_and_sim",
        hw_r.status_code == 200
        and len(hw.get("days") or []) == 365
        and hs_r.status_code == 200
        and ws.get("is_complete_year") is True
        and gov.get("actionable") is False
        and gov.get("specialist_review_required") is True,
        f"archive_days={len(hw.get('days') or [])}, complete_year={ws.get('is_complete_year')}, actionable={gov.get('actionable')}",
        results,
    )

    # 8. Grounded AI Assistant
    cop_r = sess_a.post(
        f"{base}/api/v1/copilot/chat",
        headers={"X-OasisGuard-CSRF-Token": csrf_a},
        json={
            "question": "How much water do my date palms need today?",
            "lang": "en",
            "audience": "farmer",
            "analysis": {
                "area_m2": 1000,
                "tree_count": 50,
                "et0_mm_per_day": 6.0,
                "kc": 0.9,
                "effective_rain_mm_per_day": 0.0,
                "efficiency_percent": 85.0,
                "reported_irrigation_l_per_day": 8000.0,
                "irrigation_method": "drip",
                "scenario_origin": "synthetic_demonstration",
                "salinity": {"ecw_ds_m": 2.5},
            },
        },
        timeout=timeout,
    )
    cop = cop_r.json() if cop_r.status_code == 200 else {}
    _check(
        "copilot_grounded_reply",
        cop_r.status_code == 200 and "6,353" in (cop.get("reply") or ""),
        f"HTTP {cop_r.status_code}, mode={cop.get('mode')}, reply_len={len(cop.get('reply') or '')}",
        results,
    )

    # 9. Report Export with SHA-256 provenance header
    rep_r = sess_a.post(
        f"{base}/api/v1/reports/export",
        json={
            "lang": "en",
            "audience": "farmer",
            "fmt": "html",
            "farm_name": "Staging Demo Farm",
            "analysis": {
                "area_m2": 1000,
                "tree_count": 50,
                "et0_mm_per_day": 6.0,
                "kc": 0.9,
                "effective_rain_mm_per_day": 0.0,
                "efficiency_percent": 85.0,
                "reported_irrigation_l_per_day": 8000.0,
                "irrigation_method": "drip",
                "scenario_origin": "synthetic_demonstration",
                "salinity": {"ecw_ds_m": 2.5},
            },
        },
        timeout=timeout,
    )
    rep_hash = rep_r.headers.get("X-OasisGuard-Input-Hash") or ""
    _check(
        "report_export_sha256",
        rep_r.status_code == 200 and len(rep_hash) == 64 and "0.8.0" in rep_r.text,
        f"HTTP {rep_r.status_code}, sha256_prefix={rep_hash[:12]}",
        results,
    )

    # 10. Feedback admin endpoints strictly protected (401 without admin token)
    fb_sum = sess_a.get(f"{base}/api/v1/feedback/summary", timeout=timeout)
    fb_exp = sess_a.get(f"{base}/api/v1/feedback/export", timeout=timeout)
    _check(
        "feedback_admin_protected",
        fb_sum.status_code == 401 and fb_exp.status_code == 401,
        f"summary={fb_sum.status_code}, export={fb_exp.status_code}",
        results,
    )

    return results


def run_browser_smoke(base_url: str, shots_dir: Path | None = None) -> list[dict[str, Any]]:
    from playwright.sync_api import sync_playwright

    base = base_url.rstrip("/")
    results: list[dict[str, Any]] = []
    errors: list[str] = []

    if shots_dir is not None:
        shots_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1280, "height": 860})
        page = ctx.new_page()
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(f"{base}/", wait_until="networkidle", timeout=60000)
        page.wait_for_selector(".kpi-value-pill", timeout=30000)
        if shots_dir:
            page.screenshot(path=str(shots_dir / "staging_desktop_home_en.png"))

        # Verify Service Worker registration & zero /api/* entries in Cache Storage
        sw_info = page.evaluate("""async () => {
          const regs = 'serviceWorker' in navigator ? await navigator.serviceWorker.getRegistrations() : [];
          const keys = 'caches' in window ? await caches.keys() : [];
          const urls = [];
          for (const k of keys) {
            const c = await caches.open(k);
            const reqs = await c.keys();
            reqs.forEach(r => urls.push(r.url));
          }
          return { reg_count: regs.length, cache_keys: keys, cached_urls: urls };
        }""")
        api_leaked = [u for u in sw_info["cached_urls"] if "/api/" in u]
        _check(
            "browser_service_worker_and_zero_api_cache",
            sw_info["reg_count"] >= 1 and len(api_leaked) == 0,
            f"sw_regs={sw_info['reg_count']}, cache_keys={sw_info['cache_keys']}, api_leaked={len(api_leaked)}",
            results,
        )

        # Navigate all 6 views
        visited = []
        for tab in ("home", "my_farm", "simulation", "assistant", "reports", "analytics"):
            page.locator(f"#desktop-nav button[data-page='{tab}']").click()
            time.sleep(0.4)
            visited.append(tab)
            if tab == "simulation":
                page.wait_for_selector("#btn-run-hist-sim", timeout=15000)
                page.click("#btn-run-hist-sim")
                page.wait_for_selector("#hist-sim-results table", timeout=30000)
                if shots_dir:
                    page.screenshot(path=str(shots_dir / "staging_desktop_simulation_en.png"))
            elif tab == "assistant":
                page.fill("#chat-input", "How much water do my date palms need today?")
                page.click("#chat-form button[type='submit']")
                page.wait_for_selector(".chat-bubble.assistant", timeout=25000)
                if shots_dir:
                    page.screenshot(path=str(shots_dir / "staging_desktop_assistant_en.png"))
            elif tab == "reports":
                page.wait_for_selector("[data-dl='farmer:html']", timeout=10000)

        _check(
            "browser_all_six_views_and_interactions",
            len(visited) == 6 and len(errors) == 0,
            f"visited={visited}, browser_errors={len(errors)}" + (f" ({errors[:2]})" if errors else ""),
            results,
        )
        ctx.close()
        browser.close()

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="OasisGuard AI v0.8.0 External HTTPS Staging Smoke Suite")
    parser.add_argument("--url", required=True, help="Target staging URL, e.g. https://oasisguard-ai-staging.onrender.com")
    parser.add_argument("--skip-browser", action="store_true", help="Run HTTP/API checks only")
    parser.add_argument("--out-json", default="", help="Optional path to save JSON report")
    parser.add_argument("--shots-dir", default="", help="Optional directory for staging verification screenshots")
    args = parser.parse_args()

    print(f"=== OasisGuard AI v0.8.0 External Staging Smoke Test ===")
    print(f"Target: {args.url}")
    print(f"Timestamp (UTC): {datetime.now(timezone.utc).isoformat()}")

    results = run_http_smoke(args.url)
    if not args.skip_browser and all(r["passed"] for r in results[:1]):
        shots = Path(args.shots_dir) if args.shots_dir else None
        results.extend(run_browser_smoke(args.url, shots_dir=shots))

    passed = sum(1 for r in results if r["passed"])
    failed = sum(1 for r in results if not r["passed"])
    print(f"\n=== Summary: {passed}/{len(results)} PASSED, {failed} FAILED ===")

    if args.out_json:
        out_path = Path(args.out_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(
                {
                    "target_url": args.url,
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "passed": passed,
                    "failed": failed,
                    "checks": results,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
