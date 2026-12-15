"""Automated QA audit utilities for OasisGuard AI TDD workflow.

Provides deterministic, unit-tested evaluators for:
- WCAG 2.1 AA color contrast ratios (W3C relative luminance formula)
- Automated DOM accessibility snapshots collected via Playwright
- Measured browser & API performance budgets
- Explicit provenance separating headless browser emulation from physical devices
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
from typing import Any


_RGB_RE = re.compile(r"rgba?\(\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)(?:\s*,\s*(\d+(?:\.\d+)?))?\s*\)")


@dataclass(frozen=True)
class PerformanceBudgets:
    """Explicit performance budgets for local & demo release audits."""

    max_dom_content_loaded_ms: float = 2500.0
    max_load_event_ms: float = 4000.0
    max_time_to_kpi_ms: float = 3500.0
    max_api_health_ms: float = 250.0
    max_api_analyze_ms: float = 1200.0
    max_total_asset_kb: float = 1500.0


@dataclass(frozen=True)
class QAReportMetadata:
    """Audit execution metadata distinguishing browser emulation from physical hardware."""

    release_label: str
    browser_engine: str
    browser_version: str
    viewport_label: str
    viewport_width: int
    viewport_height: int
    lang: str
    execution_environment: str = "headless_browser_emulation"
    physical_device_tested: bool = False

    def __post_init__(self) -> None:
        if self.execution_environment == "headless_browser_emulation" and self.physical_device_tested:
            raise ValueError("Headless browser emulation cannot be marked as physical_device_tested=True.")


def parse_css_rgb(color_str: str) -> tuple[float, float, float, float] | None:
    """Parse CSS rgb()/rgba() string into (r, g, b, alpha) where r,g,b in [0,255]."""
    if not color_str:
        return None
    m = _RGB_RE.match(color_str.strip().lower())
    if not m:
        return None
    r, g, b = float(m.group(1)), float(m.group(2)), float(m.group(3))
    a = float(m.group(4)) if m.group(4) is not None else 1.0
    return (r, g, b, a)


def _linearize_channel(channel_8bit: float) -> float:
    srgb = max(0.0, min(255.0, channel_8bit)) / 255.0
    if srgb <= 0.04045:
        return srgb / 12.92
    return ((srgb + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple[float, float, float]) -> float:
    """Compute W3C WCAG 2.1 relative luminance for an (r, g, b) 8-bit tuple."""
    r, g, b = rgb
    return (
        0.2126 * _linearize_channel(r)
        + 0.7152 * _linearize_channel(g)
        + 0.0722 * _linearize_channel(b)
    )


def wcag_contrast_ratio(
    fg_rgb: tuple[float, float, float],
    bg_rgb: tuple[float, float, float],
) -> float:
    """Compute WCAG 2.1 contrast ratio in [1.0, 21.0]."""
    l1 = relative_luminance(fg_rgb)
    l2 = relative_luminance(bg_rgb)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def evaluate_accessibility_snapshot(snapshot: dict[str, Any], expected_lang: str) -> dict[str, Any]:
    """Evaluate a Playwright-collected DOM accessibility snapshot against WCAG 2.1 AA rules."""
    violations: list[str] = []

    expected_dir = "rtl" if expected_lang == "ar" else "ltr"
    if snapshot.get("lang") != expected_lang:
        violations.append(f"html[lang] mismatch: got {snapshot.get('lang')!r}, expected {expected_lang!r}")
    if snapshot.get("dir") != expected_dir:
        violations.append(f"html[dir] mismatch: got {snapshot.get('dir')!r}, expected {expected_dir!r}")

    if not snapshot.get("has_main"):
        violations.append("Missing <main> landmark")
    if snapshot.get("h1_count", 0) != 1:
        violations.append(f"Expected exactly 1 <h1>, found {snapshot.get('h1_count', 0)}")
    if not snapshot.get("has_skip_link"):
        violations.append("Missing keyboard skip-link")
    if snapshot.get("nav_count", 0) < 1:
        violations.append("Missing <nav> landmark")

    missing_alt = snapshot.get("images_missing_alt", [])
    if missing_alt:
        violations.append(f"Images missing alt attribute: {missing_alt}")
    broken_imgs = snapshot.get("broken_images", [])
    if broken_imgs:
        violations.append(f"Broken images (naturalWidth==0): {broken_imgs}")

    unlabeled_controls = snapshot.get("unlabeled_controls", [])
    if unlabeled_controls:
        violations.append(f"Interactive controls without accessible name: {unlabeled_controls}")

    positive_tabindex = snapshot.get("positive_tabindex_count", 0)
    if positive_tabindex > 0:
        violations.append(f"Found {positive_tabindex} elements with tabindex > 0 (disrupts keyboard order)")

    small_targets = snapshot.get("undersized_touch_targets", [])
    if small_targets:
        violations.append(f"Interactive controls below 44px touch target: {small_targets}")

    contrast_failures: list[dict[str, Any]] = []
    for sample in snapshot.get("contrast_samples", []):
        fg = parse_css_rgb(sample.get("color", ""))
        bg = parse_css_rgb(sample.get("background", ""))
        if not fg or not bg:
            continue
        ratio = wcag_contrast_ratio(fg[:3], bg[:3])
        font_px = float(sample.get("font_size_px", 16.0))
        is_bold = int(sample.get("font_weight", 400)) >= 700
        is_large = font_px >= 24.0 or (is_bold and font_px >= 18.66)
        min_required = 3.0 if is_large else 4.5
        if ratio < min_required:
            contrast_failures.append(
                {
                    "selector": sample.get("selector", "unknown"),
                    "text": sample.get("text", "")[:40],
                    "ratio": round(ratio, 2),
                    "required": min_required,
                    "color": sample.get("color"),
                    "background": sample.get("background"),
                }
            )
    if contrast_failures:
        violations.append(f"WCAG AA contrast failures ({len(contrast_failures)}): {contrast_failures}")

    return {
        "passed": len(violations) == 0,
        "violation_count": len(violations),
        "violations": violations,
        "contrast_samples_checked": len(snapshot.get("contrast_samples", [])),
        "contrast_failures": contrast_failures,
    }


def evaluate_performance_metrics(
    metrics: dict[str, Any],
    budgets: PerformanceBudgets = PerformanceBudgets(),
) -> dict[str, Any]:
    """Validate actual browser & API timings against explicit release budgets."""
    failures: list[str] = []

    required_keys = (
        ("dom_content_loaded_ms", budgets.max_dom_content_loaded_ms),
        ("load_event_ms", budgets.max_load_event_ms),
        ("time_to_kpi_ms", budgets.max_time_to_kpi_ms),
        ("api_health_ms", budgets.max_api_health_ms),
        ("api_analyze_ms", budgets.max_api_analyze_ms),
        ("total_asset_kb", budgets.max_total_asset_kb),
    )

    for key, limit in required_keys:
        val = metrics.get(key)
        if val is None or not isinstance(val, (int, float)) or val < 0:
            failures.append(f"Invalid or missing metric {key}={val!r}")
        elif float(val) > limit:
            failures.append(f"Budget exceeded: {key}={val:.1f} > limit {limit:.1f}")

    return {
        "passed": len(failures) == 0,
        "failure_count": len(failures),
        "failures": failures,
        "budgets": asdict(budgets),
        "measured": {k: metrics.get(k) for k, _ in required_keys},
    }
