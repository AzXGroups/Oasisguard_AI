"""One-command strict TDD & cross-browser QA release gate for OasisGuard AI.

Runs:
1. Full Pytest unit, scientific, and FastAPI regression suite (`tests/` + `backend/tests/`).
2. Cross-browser Playwright, WCAG 2.1 AA accessibility, and performance audits across
   Chromium, Firefox, and WebKit (`tests/e2e/`).

Exits non-zero on ANY regression, accessibility violation, or performance budget failure.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
AUDIT_JSON = REPO_ROOT / "docs" / "qa_audit_latest.json"


def _run_step(title: str, args: list[str]) -> int:
    print(f"\n=== {title} ===")
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join([str(REPO_ROOT / "src"), str(REPO_ROOT / "backend")])
    env["NO_PROXY"] = "127.0.0.1,localhost"
    proc = subprocess.run(args, cwd=str(REPO_ROOT), env=env)
    return proc.returncode


def main() -> int:
    rc_unit = _run_step(
        "1. Pytest Unit, Scientific & API Regression Suite",
        [sys.executable, "-m", "pytest", "-v", "tests", "backend/tests"],
    )
    if rc_unit != 0:
        print("\nFAILED: Baseline/unit regression suite failed. Fix before proceeding.")
        return rc_unit

    rc_e2e = _run_step(
        "2. Cross-Browser Playwright + Accessibility + Performance Audit (Chromium, Firefox, WebKit)",
        [sys.executable, "-m", "pytest", "-v", "-m", "e2e", "tests/e2e"],
    )

    if AUDIT_JSON.exists():
        data = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
        print("\n=== Measured Cross-Browser Audit Summary ===")
        print(
            f"Execution Environment: {data.get('execution_environment')} "
            f"(physical_device_tested={data.get('physical_device_tested')})"
        )
        for row in data.get("matrix_results", []):
            m = row["meta"]
            p = row["performance"]["measured"]
            a = row["accessibility"]
            print(
                f"- {m['browser_engine']:8s} {m['viewport_label']:15s} {m['lang'].upper()} | "
                f"overflow={row['overflow_px']}px | a11y_ok={a['passed']} ({a['contrast_samples_checked']} contrast checks) | "
                f"DCL={p['dom_content_loaded_ms']}ms Load={p['load_event_ms']}ms KPI={p['time_to_kpi_ms']}ms "
                f"API={p['api_analyze_ms']}ms Assets={p['total_asset_kb']}KB | perf_ok={row['performance']['passed']}"
            )

    return rc_e2e


if __name__ == "__main__":
    raise SystemExit(main())
