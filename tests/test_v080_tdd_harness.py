"""Unit tests for the OasisGuard AI TDD QA harness (WCAG contrast, accessibility, performance, provenance)."""

from __future__ import annotations

import pytest

from oasisguard.qa_audit import (
    PerformanceBudgets,
    QAReportMetadata,
    evaluate_accessibility_snapshot,
    evaluate_performance_metrics,
    parse_css_rgb,
    wcag_contrast_ratio,
)


def test_wcag_contrast_ratio_exact_benchmarks_and_palette():
    # Exact W3C black-on-white benchmark = 21:1
    assert wcag_contrast_ratio((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0, abs=0.01)
    assert wcag_contrast_ratio((128, 128, 128), (128, 128, 128)) == pytest.approx(1.0, abs=0.001)

    # OasisGuard palette verification: Forest (#12372A) on Warm Ivory (#FAF8F3) & Sage Pill (#D3E4CC)
    forest = (18, 55, 42)
    ivory = (250, 248, 243)
    sage_pill = (211, 228, 204)
    assert wcag_contrast_ratio(forest, ivory) >= 12.0
    assert wcag_contrast_ratio(forest, sage_pill) >= 9.0

    # Parse rgb() and rgba() strings accurately
    assert parse_css_rgb("rgb(18, 55, 42)") == (18.0, 55.0, 42.0, 1.0)
    assert parse_css_rgb("rgba(255, 255, 255, 0.9)") == (255.0, 255.0, 255.0, 0.9)


def test_accessibility_evaluator_passes_clean_snapshot_and_catches_real_defects():
    clean = {
        "lang": "ar",
        "dir": "rtl",
        "has_main": True,
        "h1_count": 1,
        "has_skip_link": True,
        "nav_count": 2,
        "images_missing_alt": [],
        "broken_images": [],
        "unlabeled_controls": [],
        "positive_tabindex_count": 0,
        "undersized_touch_targets": [],
        "contrast_samples": [
            {
                "selector": "h1.page-title",
                "text": "مزرعتي",
                "color": "rgb(18, 55, 42)",
                "background": "rgb(250, 248, 243)",
                "font_size_px": 32,
                "font_weight": 800,
            }
        ],
    }
    res_ok = evaluate_accessibility_snapshot(clean, expected_lang="ar")
    assert res_ok["passed"] is True
    assert res_ok["violation_count"] == 0

    broken = {
        **clean,
        "dir": "ltr",  # Wrong direction for Arabic
        "h1_count": 0,
        "images_missing_alt": ["hero.jpg"],
        "unlabeled_controls": ["button#unnamed"],
        "positive_tabindex_count": 2,
        "undersized_touch_targets": ["button.tiny (24x24)"],
        "contrast_samples": [
            {
                "selector": "p.faint",
                "text": "Low contrast",
                "color": "rgb(190, 190, 190)",
                "background": "rgb(250, 248, 243)",
                "font_size_px": 14,
                "font_weight": 400,
            }
        ],
    }
    res_bad = evaluate_accessibility_snapshot(broken, expected_lang="ar")
    assert res_bad["passed"] is False
    assert res_bad["violation_count"] >= 6
    assert len(res_bad["contrast_failures"]) == 1


def test_performance_evaluator_enforces_budgets_strictly():
    budgets = PerformanceBudgets(
        max_dom_content_loaded_ms=2500.0,
        max_load_event_ms=4000.0,
        max_time_to_kpi_ms=3500.0,
        max_api_health_ms=250.0,
        max_api_analyze_ms=1200.0,
        max_total_asset_kb=1500.0,
    )
    passing = {
        "dom_content_loaded_ms": 210.0,
        "load_event_ms": 480.0,
        "time_to_kpi_ms": 540.0,
        "api_health_ms": 8.0,
        "api_analyze_ms": 95.0,
        "total_asset_kb": 420.0,
    }
    assert evaluate_performance_metrics(passing, budgets)["passed"] is True

    bloated = {**passing, "total_asset_kb": 1980.0, "api_analyze_ms": 1850.0}
    res_bad = evaluate_performance_metrics(bloated, budgets)
    assert res_bad["passed"] is False
    assert res_bad["failure_count"] == 2

    invalid = {**passing, "load_event_ms": -5.0}
    assert evaluate_performance_metrics(invalid, budgets)["passed"] is False


def test_qa_metadata_forbids_claiming_emulation_as_physical_device():
    meta = QAReportMetadata(
        release_label="v0.8.0-dev",
        browser_engine="webkit",
        browser_version="26.0",
        viewport_label="mobile_emulated",
        viewport_width=390,
        viewport_height=844,
        lang="en",
    )
    assert meta.execution_environment == "headless_browser_emulation"
    assert meta.physical_device_tested is False

    with pytest.raises(ValueError, match="physical_device_tested"):
        QAReportMetadata(
            release_label="v0.8.0-dev",
            browser_engine="webkit",
            browser_version="26.0",
            viewport_label="mobile_emulated",
            viewport_width=390,
            viewport_height=844,
            lang="en",
            execution_environment="headless_browser_emulation",
            physical_device_tested=True,
        )
