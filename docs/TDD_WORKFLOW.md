# OasisGuard AI — Strict Test-Driven Development (TDD) & Release QA Workflow

This workflow is mandatory for all upcoming OasisGuard AI releases (`v0.8+`) across the scientific engine, FastAPI backend, bilingual responsive web application, and future hardware/telemetry interfaces.

---

## 1. Core Engineering Rules (Non-Negotiable)

1. **Baseline Regression First**: Before modifying any production code, run the full existing regression suite (`tests/` + `backend/tests/`) and confirm all baseline tests pass.
2. **Red → Green → Refactor**:
   - **Red**: Write a failing automated test specifying the exact scientific, API, accessibility, or UI behavior before implementing a feature or bug fix.
   - **Green**: Implement the minimal, clean code needed to satisfy the test without breaking any existing test.
   - **Refactor**: Clean up code while keeping all automated tests green.
3. **Tests Alongside Every Feature**: No feature, endpoint, UI view, or scientific formula may be merged without accompanying unit, API, bilingual, and (where user-facing) Playwright browser tests.
4. **Never Tamper With Expectations**: Never weaken assertions, loosen tolerances, or modify test expectations merely to obtain a passing result. If an independent scientific review proves a previous expectation was mathematically wrong, document the derivation in `SCIENTIFIC_VALIDATION.md` and record the justified change explicitly in `TEST_REPORT.md`.
5. **Never Fabricate Test Results**: Report only commands and checks actually executed, with exact measured values, exit codes, timestamps, and screenshots.
6. **Zero Critical Defects Gate**: Every critical defect discovered in Pytest, Chromium, Firefox, WebKit, WCAG accessibility checks, or performance audits must be fixed and re-verified before advancing to the next development phase.
7. **Emulation vs. Physical Device Honesty**: Always distinguish **headless browser viewport emulation** (Playwright desktop/mobile viewports) from **physical-device testing** (real iOS Safari / Android Chrome hardware). Never list browser emulation as physical hardware verification.

---

## 2. Standard Verification Commands

### A. Fast Regression Suite (Before Every Edit & Before Every Commit)
```powershell
cd C:\Users\snipe\Downloads\OasisGuard_GitHub
$env:PYTHONPATH = "src;backend"
python -m pytest -v tests backend/tests
```

### B. Full Cross-Browser Playwright + Accessibility + Performance Suite
Runs against a live FastAPI server across **Chromium**, **Firefox**, and **WebKit** on Desktop (`1440×900`) and Mobile (`390×844` viewport emulation) in both **English (LTR)** and **Arabic (RTL)**:
```powershell
cd C:\Users\snipe\Downloads\OasisGuard_GitHub
$env:PYTHONPATH = "src;backend"
python -m pytest -v -m e2e tests/e2e
```

### C. One-Command Full Release Audit Gate
Executes both the regression suite and the cross-browser QA matrix, saves screenshots to `docs/screenshots/v08_qa_matrix/`, and writes measured JSON metrics to `docs/qa_audit_latest.json`:
```powershell
cd C:\Users\snipe\Downloads\OasisGuard_GitHub
python scripts/run_qa_audit.py
```

---

## 3. Release Quality Gates

| Gate | Tooling | Mandatory Pass Criteria |
| :--- | :--- | :--- |
| **Scientific & Unit Regression** | `pytest tests backend/tests` | 100% pass, `0` failures, `0` skipped guardrails |
| **Cross-Browser Functional Matrix** | Playwright (`chromium`, `firefox`, `webkit`) | Desktop (`1440×900`) + Mobile (`390×844` emulation), EN LTR + AR RTL, `0` console/page errors, `0` horizontal overflow, live API recalculation & HTTP `503` Retry recovery |
| **Automated Accessibility (WCAG 2.1 AA)** | Playwright DOM & Computed-Style Auditor (`qa_audit.py`) | Valid `lang`/`dir`, landmarks (`<main>`, `<h1>`, `.skip-link`), non-empty image `alt`, accessible names on all interactive controls, zero `tabindex > 0`, keyboard focusability, touch targets `>= 44px`, contrast `>= 4.5:1` (normal) / `>= 3.0:1` (large) |
| **Measured Performance Audit** | Browser Navigation/Paint/Resource APIs + API RTT | `DOMContentLoaded <= 2500ms`, `Load <= 4000ms`, `Time to Live KPI <= 3500ms`, `/api/v1/health <= 250ms`, `/api/v1/analyze <= 1200ms`, total page assets `<= 1500 KB` |
| **Visual Inspection** | Captured PNG screenshots per engine | Manual visual inspection of Chromium, Firefox, and WebKit desktop/mobile captures |
| **Physical-Device Verification** | Real iOS Safari & Android Chrome phones | Tracked explicitly under **Pending** in `TEST_REPORT.md` until executed on physical hardware |

---

## 4. Versioned `TEST_REPORT.md` Policy

Every release or milestone branch update must append or update a versioned entry in `TEST_REPORT.md` containing:
1. Release/branch tag, Git commit hash, date, OS, Python version, and browser engine versions.
2. **Passed Tests**: Exact test file breakdown and counts.
3. **Failed Tests**: Any failing check (must be `0` before phase sign-off; if blocked, state root cause honestly).
4. **Pending Tests**: Explicitly track items not yet executed (e.g., physical iOS/Android hardware testing, field sensor validation, external usability sessions).
5. **Measured Performance & Accessibility Tables**: Actual timings and WCAG check counts per browser engine, clearly labeled as **headless browser viewport emulation**.
6. **Defect Log**: Every defect uncovered by the QA audit, its root cause, and verification after fix.
