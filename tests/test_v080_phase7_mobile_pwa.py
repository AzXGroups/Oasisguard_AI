"""Phase 7 TDD regression tests: Mobile PWA readiness, icons/splash, HTTPS Secure cookies,
no-store credential protection, consecutive calendar-date validation, and staging configs."""

from __future__ import annotations

from datetime import date, timedelta
import json
import os
from pathlib import Path
import tempfile
from unittest import mock

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.config import get_settings
from app.main import create_app
from oasisguard.decision.historical_simulation import (
    DEFAULT_ARCHIVE_PATH,
    HistoricalSimulationConfig,
    compute_archive_days_sha256,
    load_historical_weather_archive,
    run_historical_simulation,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _build_client(env_overrides: dict[str, str]) -> tuple[TestClient, tempfile.TemporaryDirectory]:
    tmp = tempfile.TemporaryDirectory()
    db_path = Path(tmp.name) / "phase7_test.db"
    env = {
        "OASISGUARD_DATABASE_PATH": str(db_path),
        "OASISGUARD_GEMINI_API_KEY": "",
        **env_overrides,
    }
    get_settings.cache_clear()
    with mock.patch.dict(os.environ, env, clear=False):
        app = create_app()
    return TestClient(app), tmp


def test_phase7_pwa_png_icons_splash_manifest_and_ios_meta():
    icons_dir = REPO_ROOT / "backend" / "app" / "static" / "icons"
    expected_pngs = {
        "icon-192.png": (192, 192),
        "icon-512.png": (512, 512),
        "icon-maskable-512.png": (512, 512),
        "apple-touch-icon-180.png": (180, 180),
        "splash-1170x2532.png": (1170, 2532),
    }
    for fname, dims in expected_pngs.items():
        p = icons_dir / fname
        assert p.exists(), f"Missing PWA asset: {p}"
        with Image.open(p) as im:
            assert im.size == dims, f"{fname} size {im.size} != {dims}"

    manifest = json.loads((REPO_ROOT / "backend" / "app" / "static" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["display"] == "standalone"
    assert manifest["theme_color"] == "#12372A"
    assert manifest["background_color"] == "#12372A"
    icon_srcs = {i["src"]: i for i in manifest["icons"]}
    assert "/static/icons/icon-192.png" in icon_srcs
    assert "/static/icons/icon-512.png" in icon_srcs
    assert "/static/icons/icon-maskable-512.png" in icon_srcs
    assert icon_srcs["/static/icons/icon-maskable-512.png"]["purpose"] == "maskable"

    index_html = (REPO_ROOT / "backend" / "app" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'apple-touch-icon-180.png' in index_html
    assert 'apple-touch-startup-image' in index_html
    assert 'apple-mobile-web-app-title' in index_html
    assert 'viewport-fit=cover' in index_html

    # Safe areas & standalone display mode present in stylesheet
    styles_css = (REPO_ROOT / "backend" / "app" / "static" / "styles.css").read_text(encoding="utf-8")
    assert "env(safe-area-inset-top" in styles_css
    assert "env(safe-area-inset-bottom" in styles_css
    assert "display-mode: standalone" in styles_css

    # Service Worker strictly excludes /api/*, non-GET, and Cache-Control: no-store / Set-Cookie responses
    sw_js = (REPO_ROOT / "backend" / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert 'url.pathname.startsWith("/api/")' in sw_js
    assert "no-store" in sw_js


def test_phase7_https_secure_cookies_no_store_headers_and_session_mint_rate_limit():
    client, tmp = _build_client(
        {
            "OASISGUARD_PUBLIC_DEMO_MODE": "true",
            "OASISGUARD_INTERNAL_API_TOKEN": "s2s-secret-phase7",
            "OASISGUARD_SESSION_SECRET": "hmac-secret-phase7",
            "OASISGUARD_PUBLIC_DEMO_SESSION_MINT_RPM": "3",
        }
    )
    try:
        # 1. Under HTTPS (reverse-proxy X-Forwarded-Proto: https), session cookie MUST include Secure + HttpOnly + SameSite=Lax
        r_https = client.post("/api/v1/session/demo", headers={"X-Forwarded-Proto": "https"})
        assert r_https.status_code == 200
        cookie_hdr = r_https.headers.get("set-cookie", "").lower()
        assert "oasisguard_demo_session=" in cookie_hdr
        assert "httponly" in cookie_hdr
        assert "samesite=lax" in cookie_hdr
        assert "secure" in cookie_hdr
        assert "no-store" in r_https.headers.get("cache-control", "").lower()

        # 2. Protected /api/* responses carry Cache-Control: no-store so SW/proxies never cache them
        r_farms = client.get("/api/v1/farms")
        assert r_farms.status_code == 200
        assert "no-store" in r_farms.headers.get("cache-control", "").lower()

        # 3. Session minting abuse rate limit triggers 429 on rapid cookie-less session creation floods
        # 1st already used by client above on same testclient IP -> 2nd and 3rd pass, 4th -> 429
        assert TestClient(client.app).post("/api/v1/session/demo").status_code == 200
        assert TestClient(client.app).post("/api/v1/session/demo").status_code == 200
        burst = TestClient(client.app).post("/api/v1/session/demo")
        assert burst.status_code == 429

        # 4. Static PNG icons and splash screen serve HTTP 200
        for p in (
            "/static/icons/icon-192.png",
            "/static/icons/icon-512.png",
            "/static/icons/icon-maskable-512.png",
            "/static/icons/apple-touch-icon-180.png",
            "/static/icons/splash-1170x2532.png",
        ):
            ir = client.get(p)
            assert ir.status_code == 200
            assert ir.headers.get("content-type") == "image/png"
    finally:
        client.app.state.repository.close()
        get_settings.cache_clear()
        tmp.cleanup()


def test_phase7_complete_year_validates_actual_consecutive_calendar_dates(tmp_path: Path):
    base_archive = load_historical_weather_archive(DEFAULT_ARCHIVE_PATH)
    cfg = HistoricalSimulationConfig(
        area_m2=1000.0,
        tree_count=50,
        kc=0.9,
        efficiency_percent=85.0,
        baseline_daily_liters=8000.0,
        ecw_ds_m=2.5,
        mc_samples=150,
        seed=42,
        include_daily_timeline=False,
    )

    # 1. Real consecutive 365-day archive passes full-year calendar validation
    real_sim = run_historical_simulation(config=cfg)
    assert real_sim["weather_summary"]["is_complete_year"] is True
    assert real_sim["weather_summary"]["date_coverage_reason"] == "complete_consecutive_year"
    assert real_sim["policies"]["fixed_baseline"]["annual_volume_m3"] == pytest.approx(2920.0, abs=0.01)

    # 2. 365 DUPLICATE rows of 2025-01-01 MUST NOT pass as a complete year!
    dup_days = [dict(base_archive["days"][0]) for _ in range(365)]
    dup_arch = {
        **base_archive,
        "archive_id": "dup_365",
        "day_count": 365,
        "days": dup_days,
        "days_sha256": compute_archive_days_sha256(dup_days),
    }
    p_dup = tmp_path / "dup.json"
    p_dup.write_text(json.dumps(dup_arch), encoding="utf-8")
    dup_sim = run_historical_simulation(archive_path=p_dup, config=cfg)
    assert dup_sim["weather_summary"]["is_complete_year"] is False
    assert dup_sim["weather_summary"]["date_coverage_reason"] == "duplicate_dates_detected"
    assert dup_sim["policies"]["fixed_baseline"]["annual_volume_m3"] is None
    assert dup_sim["policies"]["uncertainty_aware"]["water_difference_vs_baseline_pct"] is None

    # 3. 365 NON-CONSECUTIVE dates (skipping 2025-07-10 and adding 2026-01-01) MUST NOT pass as a complete year!
    gap_days = [dict(d) for d in base_archive["days"] if d["date"] != "2025-07-10"]
    extra = dict(base_archive["days"][0], date="2026-01-01")
    gap_days.append(extra)
    assert len(gap_days) == 365
    gap_arch = {
        **base_archive,
        "archive_id": "gap_365",
        "day_count": 365,
        "days": gap_days,
        "days_sha256": compute_archive_days_sha256(gap_days),
    }
    p_gap = tmp_path / "gap.json"
    p_gap.write_text(json.dumps(gap_arch), encoding="utf-8")
    gap_sim = run_historical_simulation(archive_path=p_gap, config=cfg)
    assert gap_sim["weather_summary"]["is_complete_year"] is False
    assert gap_sim["weather_summary"]["date_coverage_reason"] == "non_consecutive_date_gap"
    assert gap_sim["policies"]["fixed_baseline"]["annual_volume_m3"] is None


def test_phase7_staging_deployment_configs_isolated_from_production():
    staging_render = (REPO_ROOT / "render.staging.yaml").read_text(encoding="utf-8")
    staging_compose = (REPO_ROOT / "docker-compose.staging.yml").read_text(encoding="utf-8")
    install_guide = (REPO_ROOT / "docs" / "MOBILE_INSTALL_GUIDE.md").read_text(encoding="utf-8")

    # Staging Render blueprint uses a distinct service name, dev branch, and autoDeploy: false
    assert "name: oasisguard-ai-staging" in staging_render
    assert "name: oasisguard-ai-demo" not in staging_render
    assert "branch: dev/v0.8-phase-a" in staging_render
    assert "autoDeploy: false" in staging_render
    assert "healthCheckPath: /api/v1/health" in staging_render

    # Local staging Docker Compose builds the real production Dockerfile on a separate port
    assert "dockerfile: Dockerfile" in staging_compose
    assert "OASISGUARD_UI_MODE=pwa" in staging_compose
    assert "/api/v1/health" in staging_compose

    # Bilingual Android Chrome & iOS Safari installation guide exists
    assert "Android Chrome" in install_guide and "iOS Safari" in install_guide
    assert "أندرويد" in install_guide and "آيفون" in install_guide
    assert "physical" in install_guide.lower()
