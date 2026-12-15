# Versioned Test Report — OasisGuard AI

## Release Record: `v0.8.0-dev` (Strict TDD & Cross-Browser QA Gate)

- **Date**: 2026-12-15
- **Branch**: `dev/v0.8-phase-a` (Milestone 3 `v0.7.1` preserved untouched on `main` @ `e7db926`)
- **Host Environment**: Windows (`win32`), Python `3.14.5`, Pytest `9.1.1`, Playwright `1.57.0`
- **Browser Engines Audited**: Chromium `143.0.7499.4`, Firefox `144.0.2`, WebKit `26.0`
- **Execution Mode**: **Headless Browser Viewport Emulation (`physical_device_tested = false`)** — NOT physical smartphone/tablet hardware testing
- **Workflow Standard**: [`docs/TDD_WORKFLOW.md`](docs/TDD_WORKFLOW.md)
- **Raw Measured JSON Output**: [`docs/qa_audit_latest.json`](docs/qa_audit_latest.json)

---

## 1. Executive Status Summary (`Passed` / `Failed` / `Pending`)

| Category | Status | Count / Scope | Notes |
| :--- | :---: | :---: | :--- |
| **Pytest Unit, Scientific & API Regression Suite** | **PASSED** | **128 / 128** (`19.71s`) | `0` failed, `0` skipped guardrails (`python -m pytest -v tests backend/tests`) |
| **Cross-Browser Playwright + WCAG 2.1 AA + Performance Suite** | **PASSED** | **15 / 15** (`91.30s`) | Chromium, Firefox, WebKit × Desktop (`1440×900`) & Mobile Emulated (`390×844`) × EN/AR + Interactive/503 Recovery |
| **Total Automated Release Gate** | **PASSED** | **143 / 143** | Run via `python scripts/run_qa_audit.py` (exit code `0`) |
| **Failed Automated Tests** | **NONE** | **0** | All 3 defects discovered in the initial TDD Red run were fixed and re-verified (see Section 5) |
| **Pending Verification Items** | **PENDING** | **3** | Physical iOS Safari & Android Chrome device tests, Al Dhafra field/sensor validation, and external usability testing of the `v0.8` responsive PWA |

---

## 2. Passed Tests — Pytest Regression Breakdown (`128 passed`, `0 failed`)

Command:
```powershell
python -m pytest -v tests backend/tests
```
(`pytest.ini` configures `pythonpath = backend src` and `addopts = -m "not e2e"` so the fast deterministic suite runs cleanly by default, while `-m e2e` executes the cross-browser Playwright suite.)

| Test File | Scope | Passed | Failed |
| :--- | :--- | :---: | :---: |
| `tests/test_v03_science.py` | Hargreaves fallback, LR formulas, 4-level risk rubric | 4 | 0 |
| `tests/test_v04_optimization.py` | S0/S1/S2 candidates, trade-off frontier, high salinity | 3 | 0 |
| `tests/test_v05_regressions.py` | Rain deduction, drainage losses, zero-LF undefined, infeasible LR | 4 | 0 |
| `tests/test_v06_validation.py` | FAO-29 Table 3 & 4 checks, golden hand-calc, EC25, gating, i18n parity, report hash | 8 | 0 |
| `tests/test_v061_frontier_gating.py` | Frontier feasibility, `S2_target` exact inversion preference (justified in `SCIENTIFIC_VALIDATION.md`), unsafe exclusion, `expert_review_required`, `S0` salinity | 5 | 0 |
| `tests/test_v063_stability.py` | Non-blocking `forecast_status`, loopback proxy bypass, GET retries, no 4xx/POST retry, `safe_api_get` | 7 | 0 |
| `tests/test_v070_farmer_mode.py` | Mode parity, Farmer guardrails, missing sensors, EN/AR farmer reports, Farmer Copilot offline & mocked live, Ask Copilot first-click navigation, AST undefined-name check | 8 | 0 |
| `tests/test_v080_phase_a_scientific.py` | `ECw=6 -> 12.84 dS/m` drip S2 benchmark, `S2_target` inversion & infeasibility, Maas-Hoffman `4.0/6.8/10.9` review-only gating, efficiency consistency, actual timestamps, rainfall provenance, real-farm evidence gating, U01/U02 bilingual helpers | 9 | 0 |
| `tests/test_v080_phase_b_uncertainty.py` | Vectorized Monte Carlo reproducibility & scalar equivalence, Common Random Numbers monotonicity, robust screening, uncalibrated distribution disclosures, strict specialist-review preservation | 4 | 0 |
| `tests/test_v080_virtual_farm.py` | FAO-29 40-30-20-10 4-layer root-zone profile, zero-drainage honesty, EN/AR HTML5 renderer with XSS protection, historical weather archive loader | 4 | 0 |
| `tests/test_v080_phase_c_mvp.py` | Dynamic Phase C decision-sensitivity ranking, blocking evidence priority & non-EVPI guardrails, EN/AR voice accessibility widgets, PWA manifest/icon & IoT boundary honesty | 4 | 0 |
| `tests/test_v080_responsive_web.py` | Responsive PWA shell (`/`), CSS/JS/manifest/icon/`/sw.js`, optimized `<350 KB` date palm assets with `Cache-Control: max-age=86400`, `POST /api/v1/reports/export` (SHA-256), `POST /api/v1/virtual-farm/state` | 1 | 0 |
| `tests/test_v080_tdd_harness.py` | W3C WCAG 2.1 contrast math, accessibility defect detector, performance budget evaluator, emulation-vs-physical-device provenance guardrail | 4 | 0 |
| `backend/tests/test_api.py` | FastAPI health/meta, farms validation, demo scenarios, ML/IoT boundaries | 13 | 0 |
| `backend/tests/test_irrigation.py` | FAO-56 ETc, depth-to-volume, efficiency bounds, leaching, sensitivity | 12 | 0 |
| `backend/tests/test_salinity.py` | Strict ECw/ECe/bulk separation, alert policies | 9 | 0 |
| `backend/tests/test_weather.py` | Open-Meteo parser, HTTP mock, no-invention error handling | 4 | 0 |
| `backend/tests/test_v06_api.py` | SQLite farm CRUD + demo protection, irrigation_method API, weather resolve/cache/Hargreaves | 3 | 0 |
| `backend/tests/test_v062_copilot.py` | Copilot credentials/status, EN/AR offline fallback, mocked Gemini success/503/timeout, guardrails, rate limit | 6 | 0 |
| `backend/tests/test_v071_cloud_security.py` | Internal API token (`401`), public demo session isolation (`403`), shared Demo Farm protection, read-only mode, offline fallbacks | 4 | 0 |
| `backend/tests/test_v071_copilot_conversation.py` | EN/AR greetings, self-intro, thanks, farewells, context follow-ups, off-topic redirect, `"Why is this red?"`, workspace-adaptive styles, stale-context reset | 6 | 0 |
| `backend/tests/test_v071_feedback.py` | Anonymous feedback validation, Supabase `sb_secret_` headers, webhook forwarding, admin-protected exports | 6 | 0 |

---

## 3. Passed Tests — Cross-Browser Playwright, Accessibility & Performance Matrix (`15 passed`, `0 failed`)

Command:
```powershell
python -m pytest -v -m e2e tests/e2e
```

> **Emulation Disclosure**: Every mobile row below (`390×844`) was executed in **headless browser viewport emulation** on Windows (`physical_device_tested = false`). It verifies responsive layout, DOM accessibility, network behavior, and engine rendering parity, and does **not** replace physical iOS Safari or Android Chrome device testing.

### A. Measured Accessibility & Performance Matrix (12/12 PASSED)
Budgets enforced strictly: `DCL <= 2500ms`, `Load <= 4000ms`, `Time to Live KPI <= 3500ms`, `/api/v1/health <= 250ms`, `/api/v1/analyze <= 1200ms`, `Assets <= 1500 KB`, `Overflow <= 1px`, `WCAG 2.1 AA Violations == 0`, `Browser Errors == 0`.

| Browser Engine | Viewport (Emulated) | Lang | Overflow | WCAG A11y (10 Contrast Checks) | DCL (ms) | Load (ms) | Time to KPI (ms) | `/analyze` API (ms) | Assets (KB) | Result |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Chromium `143.0.7499.4` | Desktop `1440×900` | EN | `0px` | PASS (`0` violations) | `179.2` | `328.4` | `1416.8` | `89.5` | `577.0` | **PASS** |
| Firefox `144.0.2` | Desktop `1440×900` | EN | `0px` | PASS (`0` violations) | `470.0` | `480.0` | `1858.8` | `173.0` | `577.0` | **PASS** |
| WebKit `26.0` | Desktop `1440×900` | EN | `0px` | PASS (`0` violations) | `77.0` | `142.0` | `1238.8` | `168.8` | `577.0` | **PASS** |
| Chromium `143.0.7499.4` | Mobile `390×844` (emul.) | EN | `0px` | PASS (`0` violations) | `49.7` | `165.1` | `1306.9` | `141.2` | `577.0` | **PASS** |
| Firefox `144.0.2` | Mobile `390×844` (emul.) | EN | `0px` | PASS (`0` violations) | `402.0` | `403.0` | `1778.9` | `77.9` | `577.0` | **PASS** |
| WebKit `26.0` | Mobile `390×844` (emul.) | EN | `0px` | PASS (`0` violations) | `55.0` | `101.0` | `1172.3` | `123.4` | `577.0` | **PASS** |
| Chromium `143.0.7499.4` | Desktop `1440×900` | AR | `0px` | PASS (`0` violations) | `55.1` | `174.8` | `1272.1` | `122.1` | `577.0` | **PASS** |
| Firefox `144.0.2` | Desktop `1440×900` | AR | `0px` | PASS (`0` violations) | `506.0` | `510.0` | `2152.2` | `127.1` | `577.0` | **PASS** |
| WebKit `26.0` | Desktop `1440×900` | AR | `0px` | PASS (`0` violations) | `64.0` | `94.0` | `1299.7` | `119.5` | `1019.0` | **PASS** |
| Chromium `143.0.7499.4` | Mobile `390×844` (emul.) | AR | `0px` | PASS (`0` violations) | `47.0` | `169.5` | `1310.1` | `113.6` | `577.0` | **PASS** |
| Firefox `144.0.2` | Mobile `390×844` (emul.) | AR | `0px` | PASS (`0` violations) | `383.0` | `393.0` | `1799.5` | `162.2` | `577.0` | **PASS** |
| WebKit `26.0` | Mobile `390×844` (emul.) | AR | `0px` | PASS (`0` violations) | `57.0` | `111.0` | `1250.9` | `141.1` | `1019.0` | **PASS** |

### B. Interactive Functional & HTTP 503 Error-Recovery Matrix (3/3 PASSED)
- **Chromium `143.0.7499.4`**, **Firefox `144.0.2`**, and **WebKit `26.0`** all passed:
  - Live API scenario recalculation (`Normal` `8,000 L/day` → `Excess` `12,000 L/day` → `Normal`).
  - Navigation across all 6 views (`Home`, `My Farm`, `Simulation`, `AI Assistant`, `Reports`, `Advanced Analytics`).
  - Live grounded AI Assistant response (`6,353 L/day` verified).
  - Transient HTTP `503` fault injection → visible error banner → **Retry** recovery (`0` unhandled errors).

### C. Captured Cross-Browser Screenshots (`docs/screenshots/v08_qa_matrix/`)
- `chromium_desktop_1440px_en.png`, `chromium_mobile_emulated_390px_en.png`, `chromium_desktop_1440px_ar.png`
- `firefox_desktop_1440px_en.png`, `firefox_mobile_emulated_390px_en.png`, `firefox_desktop_1440px_ar.png`
- `webkit_desktop_1440px_en.png`, `webkit_mobile_emulated_390px_en.png`, `webkit_desktop_1440px_ar.png`

---

## 4. Failed Tests

- **Current Automated Failures**: **`0`** (`143/143` passing).

---

## 5. Defects Discovered & Fixed During TDD Red → Green Cycles

1. **`pytest.ini` Root `app.py` Shadowing (`17` collection errors on initial run)**:
   - *Root Cause*: Adding `pytest.ini` placed repo root ahead of `PYTHONPATH`, causing `import app` to load root Streamlit `app.py` instead of `backend/app`.
   - *Fix*: Configured `pythonpath = backend src` in `pytest.ini`. Verified `128/128` collection and pass without manual `PYTHONPATH`.
2. **Static Asset Payload Budget Violation (`2,082.4 KB` / WebKit AR `4,029.6 KB` > `1,500 KB` budget)**:
   - *Root Cause*: Uncompressed 2K JPEGs (`liwa_palms_hero.jpg` `1,100.4 KB` + `palm_drip_cutaway.jpg` `853.6 KB`) plus missing `Cache-Control` headers on `/static/assets/*` causing WebKit to re-fetch images on language re-render.
   - *Fix*: Optimized both images to progressive `1280×720` JPEGs (`261.1 KB` and `187.5 KB`, ~77% reduction), added `Cache-Control: public, max-age=86400` middleware in `backend/app/main.py`, and added a size/header regression assertion in `tests/test_v080_responsive_web.py`. Verified payload dropped to **`577.0 KB`** (`1,019.0 KB` on WebKit AR switch).
3. **WebKit WinCairo Loopback Proxy & Service Worker Route Interception**:
   - *Root Cause*: WebKit WinCairo routed `127.0.0.1` through the Windows system proxy (`HTTP 400`) and bypassed `page.route()` after Service Worker activation during HTTP 503 fault injection.
   - *Fix*: Stripped local `HTTP(S)_PROXY` variables inside the local loopback test harness fixture and set `service_workers="block"` strictly on the HTTP 503 fault-injection context (while keeping Service Workers active in all 12 matrix tests). Verified all 15 cross-browser checks pass in Chromium, Firefox, and WebKit.

---

## 6. Pending Verification (Honest Tracking — Not Yet Executed)

| Pending Item | Reason Not Completed | Required Action |
| :--- | :--- | :--- |
| **Physical Mobile Device Testing** | Only headless Playwright viewport emulation (`390×844`) is available in the local dev environment | Test deployed URL on physical iPhone (iOS Safari PWA install, RTL touch, Web Speech fallback) and physical Android phone (Chrome PWA install, RTL touch, voice dictation) |
| **Field Sensor & Agronomic Validation** | No physical ESP32 probes or field soil-salinity logs connected (`iot_connected: false`, `field_calibrated: false`) | Validate against real Al Dhafra farm `ECw`/`ECe` laboratory samples and flow-meter logs in a future pilot |
| **External Usability Testing (`v0.8` Responsive PWA)** | Milestone 3 testers (`U01`, `U02`) evaluated `v0.7.1`; `v0.8` responsive PWA has not yet undergone external sessions | Conduct usability sessions with real participants after `v0.8` review/deployment |

---

## 7. Prior Milestone History (`v0.7.1` & `v0.8` 9-Viewport Reference)

- **Responsive Redesign 9-Viewport Chromium Check (`v0.8.0-dev`)**: Verified `320`, `375`, `390`, `430`, `768`, `1024`, `1366`, `1440`, `1920 px` in both EN LTR & AR RTL (`0` overflow, `0` errors; screenshots in `docs/screenshots/v08_redesign/`).
- **Milestone 3 (`v0.7.1` on `main` @ `e7db926`)**: Verified `102/102` tests, Streamlit `v0.7.1` Farm Dashboard & Advanced Analytics, `/api/v1/forecast/status` `4.0ms`, and live Open-Meteo `ET0` fetch (`3.77 mm/day`).
