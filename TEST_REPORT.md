# Versioned Test Report — OasisGuard AI

## Release Record: `v0.8.0` (Independent Review Corrections — P0/P1/P2 + Production Auth 3-Browser QA)

- **Date**: 2026-12-16
- **Branch**: `dev/v0.8-phase-a` (Milestone 3 `v0.7.1` preserved untouched on `main` @ `e7db926`)
- **Host Environment**: Windows (`win32`), Python `3.14.5`, Pytest `9.1.1`, Playwright `1.57.0`
- **Browser Engines Audited**: Chromium `143.0.7499.4`, Firefox `144.0.2`, WebKit `26.0`
- **Viewports Audited**: Desktop (`1440×900`), Tablet Emulated (`768×1024`), Mobile Emulated (`390×844`) — in both **English (LTR)** and **Arabic (RTL)**
- **Execution Mode**: **Headless Browser Viewport Emulation (`physical_device_tested = false`)** — NOT physical smartphone/tablet hardware testing
- **Workflow Standard**: [`docs/TDD_WORKFLOW.md`](docs/TDD_WORKFLOW.md)
- **Raw Measured JSON Output**: [`docs/qa_audit_latest.json`](docs/qa_audit_latest.json)

---

## 1. Executive Status Summary (`Passed` / `Failed` / `Pending`)

| Category | Status | Count / Scope | Notes |
| :--- | :---: | :---: | :--- |
| **Pytest Unit, Scientific & API Regression Suite** | **PASSED** | **141 / 141** | `0` failed, `0` skipped guardrails (133 preserved + 8 new P0/P1/P2 independent review correction regression tests) |
| **Cross-Browser Playwright + WCAG 2.1 AA + Performance Suite (Production Auth Config)** | **PASSED** | **21 / 21** (`186.52s`) | Executed against production-mode `OASISGUARD_PUBLIC_DEMO_MODE=true` + `OASISGUARD_INTERNAL_API_TOKEN` + `OASISGUARD_SESSION_SECRET`; 18 matrix cells (Chromium, Firefox, WebKit × Desktop/Tablet/Mobile × EN/AR) + 3 interactive E2E (incl. live 2025 historical simulation & HTTP `503` recovery) |
| **Total Automated Release Gate** | **PASSED** | **162 / 162** | Executed via `python scripts/run_qa_audit.py` (exit code `0`) |
| **Failed Automated Tests** | **NONE** | **0** | All 12 independent review findings (`P0 #1–4`, `P1 #5–9`, `P2 #10–12`) fixed and verified via TDD |
| **Pending Verification Items** | **PENDING** | **4** | Linux Docker image build (`docker` CLI not installed on this Windows host), physical iOS/Android hardware testing, Al Dhafra field/sensor validation, and external `v0.8` usability sessions |

---

## 2. Passed Tests — Pytest Regression Breakdown (`141 passed`, `0 failed`)

Command:
```powershell
python -m pytest -v tests backend/tests
```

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
| `tests/test_v080_phase_d_historical.py` | Verified 365-day Liwa 2025 archive provenance & SHA-256 checksum, missing-data Hargreaves fallback/exclusion, seasonal/annual multi-policy accounting & Phase B exact equivalence, infeasible-day transparency (never `0 L/day` savings), guardrails, reproducibility, and FastAPI `/api/v1/historical/*` visual-farm contract | 5 | 0 |
| `tests/test_v080_review_corrections.py` | Independent ChatGPT audit fixes: P0 #1 cloud PWA Dockerfile/start_cloud.sh/render.yaml, P0 #2 HttpOnly public-demo session cookie + CSRF + isolation + 429 rate limit, P0 #3 consistent advisory-only historical daily/frame status, P0 #4 zero fabricated `previous_ece_ds_m`, P1 #5 honest unbounded non-finite `ECe` quantiles (strict JSON), P1 #6 incomplete-period vs annual totals, P1 #7 isolated historical playback, P1 #8 identical shared-MC across all 3 policies + 5 benchmarks, P1 #9 UI historical comparison, P2 #10–12 `v0.8.0` sync + `os.pathsep` + mobile order + `"Low modeled risk"` | 8 | 0 |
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

## 3. Passed Tests — Cross-Browser Playwright, Accessibility & Performance Matrix (`21 passed`, `0 failed`)

Command:
```powershell
python -m pytest -v -m e2e tests/e2e
```

> **Emulation Disclosure**: Every tablet (`768×1024`) and mobile (`390×844`) row below was executed in **headless browser viewport emulation** on Windows (`physical_device_tested = false`). It validates responsive layout, WCAG 2.1 AA DOM rules, API integration, and 3-engine rendering parity, and does **not** replace physical iOS Safari or Android Chrome device testing.

### A. Measured Accessibility & Performance Matrix (18/18 PASSED)
Budgets enforced strictly: `DCL <= 2500ms`, `Load <= 4000ms`, `Time to Live KPI <= 3500ms`, `/api/v1/health <= 250ms`, `/api/v1/analyze <= 1200ms`, `Assets <= 1500 KB`, `Overflow <= 1px`, `WCAG 2.1 AA Violations == 0`, `Browser Errors == 0`.

| Browser Engine | Viewport (Emulated) | Lang | Overflow | WCAG A11y (10 Contrast Checks) | DCL (ms) | Load (ms) | Time to KPI (ms) | `/analyze` API (ms) | Assets (KB) | Result |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Chromium `143.0.7499.4` | Desktop `1440×900` | EN | `0px` | PASS (`0` violations) | `201.5` | `318.7` | `1392.1` | `98.4` | `577.0` | **PASS** |
| Firefox `144.0.2` | Desktop `1440×900` | EN | `0px` | PASS (`0` violations) | `415.0` | `417.0` | `1771.7` | `71.5` | `577.0` | **PASS** |
| WebKit `26.0` | Desktop `1440×900` | EN | `0px` | PASS (`0` violations) | `49.0` | `96.0` | `1090.7` | `81.0` | `577.0` | **PASS** |
| Chromium `143.0.7499.4` | Tablet `768×1024` (emul.) | EN | `0px` | PASS (`0` violations) | `50.2` | `140.2` | `1049.1` | `102.5` | `577.0` | **PASS** |
| Firefox `144.0.2` | Tablet `768×1024` (emul.) | EN | `0px` | PASS (`0` violations) | `454.0` | `456.0` | `1759.7` | `64.9` | `577.0` | **PASS** |
| WebKit `26.0` | Tablet `768×1024` (emul.) | EN | `0px` | PASS (`0` violations) | `42.0` | `80.0` | `1010.6` | `66.6` | `577.0` | **PASS** |
| Chromium `143.0.7499.4` | Mobile `390×844` (emul.) | EN | `0px` | PASS (`0` violations) | `35.2` | `105.9` | `964.7` | `67.8` | `577.0` | **PASS** |
| Firefox `144.0.2` | Mobile `390×844` (emul.) | EN | `0px` | PASS (`0` violations) | `349.0` | `361.0` | `1568.8` | `74.5` | `577.0` | **PASS** |
| WebKit `26.0` | Mobile `390×844` (emul.) | EN | `0px` | PASS (`0` violations) | `54.0` | `91.0` | `997.1` | `87.6` | `577.0` | **PASS** |
| Chromium `143.0.7499.4` | Desktop `1440×900` | AR | `0px` | PASS (`0` violations) | `33.9` | `114.3` | `966.1` | `67.2` | `577.0` | **PASS** |
| Firefox `144.0.2` | Desktop `1440×900` | AR | `0px` | PASS (`0` violations) | `379.0` | `388.0` | `1654.7` | `76.6` | `577.0` | **PASS** |
| WebKit `26.0` | Desktop `1440×900` | AR | `0px` | PASS (`0` violations) | `81.0` | `103.0` | `1044.6` | `80.0` | `1019.0` | **PASS** |
| Chromium `143.0.7499.4` | Tablet `768×1024` (emul.) | AR | `0px` | PASS (`0` violations) | `35.8` | `104.3` | `1102.5` | `74.2` | `577.0` | **PASS** |
| Firefox `144.0.2` | Tablet `768×1024` (emul.) | AR | `0px` | PASS (`0` violations) | `416.0` | `435.0` | `1760.4` | `77.1` | `577.0` | **PASS** |
| WebKit `26.0` | Tablet `768×1024` (emul.) | AR | `0px` | PASS (`0` violations) | `44.0` | `82.0` | `984.2` | `72.1` | `1019.0` | **PASS** |
| Chromium `143.0.7499.4` | Mobile `390×844` (emul.) | AR | `0px` | PASS (`0` violations) | `37.0` | `126.8` | `1011.4` | `70.8` | `577.0` | **PASS** |
| Firefox `144.0.2` | Mobile `390×844` (emul.) | AR | `0px` | PASS (`0` violations) | `403.0` | `405.0` | `1756.2` | `73.4` | `577.0` | **PASS** |
| WebKit `26.0` | Mobile `390×844` (emul.) | AR | `0px` | PASS (`0` violations) | `41.0` | `58.0` | `990.0` | `66.9` | `1019.0` | **PASS** |

### B. Interactive Functional & HTTP 503 Error-Recovery Matrix (3/3 PASSED)
- **Chromium `143.0.7499.4`**, **Firefox `144.0.2`**, and **WebKit `26.0`** all passed:
  - Live API scenario recalculation (`Normal` `8,000 L/day` → `Excess` `12,000 L/day` → `Normal`).
  - Navigation across all 6 views (`Home`, `My Farm`, `Simulation`, `AI Assistant`, `Reports`, `Advanced Analytics`).
  - Live grounded AI Assistant response (`6,353 L/day` verified).
  - Transient HTTP `503` fault injection → visible error banner → **Retry** recovery (`0` unhandled errors).

### C. Captured Desktop, Tablet & Mobile Screenshots (`docs/screenshots/v08_qa_matrix/` — 18 PNGs)
- **Chromium** (EN & AR): `chromium_desktop_1440px_{en,ar}.png`, `chromium_tablet_emulated_768px_{en,ar}.png`, `chromium_mobile_emulated_390px_{en,ar}.png`
- **Firefox** (EN & AR): `firefox_desktop_1440px_{en,ar}.png`, `firefox_tablet_emulated_768px_{en,ar}.png`, `firefox_mobile_emulated_390px_{en,ar}.png`
- **WebKit** (EN & AR): `webkit_desktop_1440px_{en,ar}.png`, `webkit_tablet_emulated_768px_{en,ar}.png`, `webkit_mobile_emulated_390px_{en,ar}.png`

---

## 4. Failed Tests

- **Current Automated Failures**: **`0`** (`162/162` passing).
- **Documented Version-Sync Expectation Update**: `backend/tests/test_v071_cloud_security.py:85` updated from `version == "0.7.1"` to `version == "0.8.0"` per P2 #10 version synchronization across all health/meta/report/UI surfaces.

---

## 5. Defects Discovered & Fixed During TDD Red → Green Cycles

1. **`pytest.ini` Root `app.py` Shadowing (`17` collection errors)**: Configured `pythonpath = backend src` in `pytest.ini` so `backend/app` resolves ahead of root Streamlit `app.py`.
2. **Static Asset Payload Budget Violation (`2,082.4 KB` / WebKit AR `4,029.6 KB` > `1,500 KB`)**: Optimized `liwa_palms_hero.jpg` (`1,100.4 KB → 261.1 KB`) and `palm_drip_cutaway.jpg` (`853.6 KB → 187.5 KB`) to progressive `1280×720` JPEGs and added `Cache-Control: public, max-age=86400` middleware for `/static/assets/*`. Total measured payload dropped to **`577.0 KB`** (`1,019.0 KB` on WebKit AR switch).
3. **WebKit WinCairo Loopback Proxy & Service Worker Route Interception**: Stripped local `HTTP(S)_PROXY` inside the local loopback E2E fixture and used `service_workers="block"` strictly on the HTTP `503` fault-injection context while keeping Service Workers active in all 18 matrix tests.

---

## 6. Uncertainty-Aware Decision Engine Audit & Remaining Scientific Requirements

| Scientific Phase / Requirement | Current Implementation Status | Remaining Requirements / Limitations |
| :--- | :---: | :--- |
| **Phase A — Scientific Consistency & Usability** (`leaching.py`, `salinity_rules.py`, `frontier.py`, `scenarios.py`) | **Complete** (`9` tests passing) | Preserves FAO-29 formulas, `S2_target` numerical inversion, `ECw=6 -> 12.84 dS/m` benchmark, Maas-Hoffman `4.0/6.8/10.9` exploratory comparisons, localized drip limitation, actual timestamps, rainfall provenance, real-farm evidence gating, and U01/U02 EN/AR usability improvements. |
| **Phase B — Uncertainty-Aware Decision Engine** (`src/oasisguard/decision/uncertainty.py`) | **Implemented & Verified** (`4` tests passing) | Vectorized reproducible NumPy Monte Carlo (`np.random.default_rng(seed)`) with Common Random Numbers over `ECw`, `ET0`, `Kc`, and application efficiency; explicit `field_calibrated: False` assumptions; `p05/p50/p95` bands; `min_water_robust_alternative`; strict preservation of specialist-review gates. **Remaining nuances**: (1) `effective_rain_mm` is deterministic and parameter marginals are uncorrelated; (2) evaluation selects over discrete schedules/20-point frontier rather than continuous volume optimization; (3) per-parameter uncertainty spreads (`ecw_rel_std`, `et0_rel_std`, `kc_half_width`, `eff_minus/plus`) exist in FastAPI `UncertaintyInput` but are not yet exposed as advanced sliders in the PWA UI. |
| **Phase C — Measurement Intelligence** (`src/oasisguard/decision/measurement_intelligence.py`) | **Implemented & Verified** (`4` tests passing) | Dynamic CRN counterfactual decision-sensitivity ranking (non-hardcoded), blocking evidence gaps prioritized separately, explicit `formal_evpi_claimed: False` disclosure, and plain-language EN/AR farmer card. |
| **Phase D — Historical Al Dhafra Simulation & Policy Comparison** (`src/oasisguard/decision/historical_simulation.py`, `data/historical/al_dhafra_liwa_2025.json`) | **Implemented & Verified** (`5` tests passing) | Cached 365 complete consecutive days (`2025-01-01..2025-12-31`, `0` nulls) for Liwa Oasis, Al Dhafra (`23.1333° N, 53.7833° E`) from Open-Meteo ERA5 reanalysis with full coordinates, units, CC BY 4.0 / C3S attribution, missing-data policy, and SHA-256 checksum. Compares Fixed Baseline (`S0`), Crop-Only (`S1`), and Uncertainty-Aware (`Phase B`) policies on identical weather; handles infeasible days transparently (`withheld_infeasible`, `daily_liters = None`, never counted as `0 L/day` savings); preserves steady-state vs. transient disclaimers, drainage/salt-fate limitations, and structured `/api/v1/historical/*` API with visual-farm frames. |
| **Field, Hardware & Physical Device Validation** | **Pending** | Physical iOS Safari & Android Chrome device testing; site-specific Al Dhafra `Kc`/efficiency/lab-`ECe` calibration; transient salt-transport modeling; future ESP32 telemetry integration (`iot_connected: false`). |

---

## 7. Prior Milestone Reference

- **Responsive Redesign 9-Viewport Chromium Audit (`v0.8.0-dev`)**: Verified `320`, `375`, `390`, `430`, `768`, `1024`, `1366`, `1440`, `1920 px` in EN & AR (`0` overflow, `0` errors; `docs/screenshots/v08_redesign/`).
- **Milestone 3 Release (`v0.7.1` on `main` @ `e7db926`)**: Verified `102/102` tests, Streamlit `v0.7.1`, `/api/v1/forecast/status` `4.0ms`, live Open-Meteo `ET0` fetch (`3.77 mm/day`).
