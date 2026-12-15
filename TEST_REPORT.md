# Test Report — OasisGuard AI (v0.8 Phases A, B, C & Farmer MVP Dev Branch)

**Date**: 2026-12-15  
**Branch**: `dev/v0.8-phase-a` (Milestone 3 `v0.7.1` preserved untouched on `main`)  
**OS**: Windows (Python 3.14.5)  
**Test Framework**: pytest 9.1.1 + Playwright 1.57.0 (Chromium)

## 1. Automated Pytest Suite Summary
Command:
```powershell
$env:PYTHONPATH = "src;backend"
python -m pytest -v tests backend/tests
```
- **Total Collected**: **124**
- **Passed**: **124** (102 preserved v0.7.1 tests — with 1 scientifically justified expectation update for `S2_target` — plus 9 Phase A tests, 4 Phase B Monte Carlo tests, 4 Virtual Farm Simulator tests, 4 Phase C Measurement Intelligence / Voice / PWA / IoT boundary tests, and 1 Responsive Product Redesign web/API test suite)
- **Failed**: **0**
- **Duration**: **16.15s**
- **Live `/api/v1/forecast/status` Latency**: **4.0ms** (restarted `v0.7.1` backend; down from ~6.7s warm / >8s cold `ReadTimeout`).

### Breakdown by Test File
| Test File | Scope | Count | Status |
| :--- | :--- | :---: | :--- |
| `tests/test_v03_science.py` | Hargreaves fallback, LR formulas, 4-level risk rubric | 4 | PASSED |
| `tests/test_v04_optimization.py` | S0/S1/S2 candidates, trade-off frontier, high salinity | 3 | PASSED |
| `tests/test_v05_regressions.py` | Rain deduction, drainage losses, zero-LF undefined, infeasible LR | 4 | PASSED |
| `tests/test_v06_validation.py` | FAO-29 Table 3 & 4 checks, golden hand-calc, EC25, gating, i18n parity, report hash | 8 | PASSED |
| `tests/test_v061_frontier_gating.py` | Frontier feasibility, `S2_target` exact inversion preference, unsafe exclusion, `expert_review_required` gating, `S0` salinity | 5 | PASSED |
| `tests/test_v063_stability.py` | Non-blocking `forecast_status`, loopback proxy bypass, GET retries, no 4xx/POST retry, `safe_api_get` | 7 | PASSED |
| `tests/test_v070_farmer_mode.py` | Mode parity, Farmer guardrails, missing sensors, EN/AR farmer reports, Farmer Copilot offline & mocked live, Ask Copilot first-click navigation, AST undefined-name check | 8 | PASSED |
| `tests/test_v080_phase_a_scientific.py` | `ECw=6 -> 12.84 dS/m` drip S2 benchmark, `S2_target` numerical inversion & infeasibility, Maas-Hoffman `4.0/6.8/10.9` review-only gating, efficiency consistency, `insufficient_evidence` & actual timestamps, rainfall provenance & unit checks, Copilot yield-forecast guardrails, real-farm evidence gating vs. demo status, U01/U02 bilingual usability helpers | 9 | PASSED |
| `tests/test_v080_phase_b_uncertainty.py` | Vectorized Monte Carlo reproducibility & scalar equivalence, Common Random Numbers monotonicity, configurable robust minimum-water selection, uncalibrated distribution disclosures, strict specialist-review preservation, Copilot probability guardrails & report integration | 4 | PASSED |
| `tests/test_v080_virtual_farm.py` | FAO-29 40-30-20-10 root-zone 4-layer profile & zero-drainage honesty, live engine/uncertainty tracking, EN/AR compact & side-by-side HTML5 renderer with XSS protection, verified historical weather archive loader | 4 | PASSED |
| `tests/test_v080_phase_c_mvp.py` | Dynamic (non-hardcoded) Phase C decision-sensitivity ranking, blocking evidence priority & non-EVPI Copilot/report guardrails, EN/AR voice accessibility widgets, PWA manifest/icon & IoT architecture boundary honesty | 4 | PASSED |
| `tests/test_v080_responsive_web.py` | FastAPI-served responsive PWA shell (`/`), CSS/JS/manifest/icon/Service Worker (`/sw.js`), realistic date palm imagery assets, `POST /api/v1/reports/export` (EN/AR + SHA-256 hash), `POST /api/v1/virtual-farm/state` | 1 | PASSED |
| `backend/tests/test_api.py` | FastAPI health/meta, farms validation, demo scenarios, ML/IoT boundaries | 13 | PASSED |
| `backend/tests/test_irrigation.py` | FAO-56 ETc, depth-to-volume, efficiency bounds, leaching, sensitivity | 12 | PASSED |
| `backend/tests/test_salinity.py` | Strict ECw/ECe/bulk separation, alert policies | 9 | PASSED |
| `backend/tests/test_weather.py` | Open-Meteo parser, HTTP mock, no-invention error handling | 4 | PASSED |
| `backend/tests/test_v06_api.py` | SQLite farm CRUD + demo protection, irrigation_method API, weather resolve/cache/Hargreaves | 3 | PASSED |
| `backend/tests/test_v062_copilot.py` | Copilot credentials/status, EN/AR offline fallback, mocked Gemini success/503/timeout, guardrails, rate limit | 6 | PASSED |
| `backend/tests/test_v071_cloud_security.py` | Internal API token (`401`), public demo session isolation (`403`), shared Demo Farm protection, read-only mode, offline fallbacks | 4 | PASSED |
| `backend/tests/test_v071_copilot_conversation.py` | EN/AR greetings, self-intro, thanks, farewells, context follow-ups, off-topic redirect, `"Why is this red?"`, workspace-adaptive styles, stale-context reset | 6 | PASSED |
| `backend/tests/test_v071_feedback.py` | Anonymous feedback validation, Supabase `sb_secret_` headers, webhook forwarding, admin-protected exports | 6 | PASSED |

## 2. Windows Startup & Live UI Verification (Playwright)
- **Services Verified**:
  - FastAPI (`uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 8000`)
  - Streamlit (`streamlit run app.py --server.address 127.0.0.1 --server.port 8502 --server.headless true`)
- **Startup Bug Resolved**: Detected active Windows `HTTP_PROXY`/`HTTPS_PROXY` returning `400 Direct IP access is not allowed` for loopback requests; resolved via `requests.Session.trust_env = False` in `app.py` and `NO_PROXY=127.0.0.1,localhost,::1` in `launch.ps1`.
- **Pages Verified (`0` page errors, `0` console errors)**:
  1. Overview (`01_overview_normal.png`)
  2. Farm configuration (`02_farm_configuration.png`)
  3. Water intelligence (`03_water_intelligence.png`)
  4. Salinity intelligence (`04_salinity_intelligence.png`)
  5. Optimization lab (`05_optimization_lab.png`)
  6. Scientific evidence (`06_scientific_evidence.png`)
  7. OasisGuard Copilot (`11_copilot_english.png`, `12_copilot_arabic_rtl.png`, `13_copilot_live_gemini.png`)
- **v0.7.1 Restarted Backend & Playwright Verification (`0` page errors)**:
  - Verified restarted FastAPI `v0.7.1` on `http://127.0.0.1:8000` (`GET /api/v1/health` -> `version: "0.7.1"`, `GET /api/v1/meta` -> `version: "0.7.1"`, `GET /api/v1/forecast/status` -> `4.0ms`, `model_trained: false`, `GET /api/v1/iot/contract` -> `connected: false`, `POST /api/v1/copilot/chat` with `audience: "farmer"` -> grounded offline deterministic reply).
  - Verified Streamlit `v0.7.1` on `http://127.0.0.1:8501`: page title `OasisGuard AI v0.7.1`, `v0.7.1` sidebar badge, default **Farm Dashboard** workspace, first-click **Ask OasisGuard AI Assistant about these results** navigation to **AI Assistant**, `oasisguard_farmer_summary_en.html` download stamped with `v0.7.1`, **Advanced Analytics** (`Overview`, `Scientific evidence`), and **Arabic RTL** (`لوحة المزرعة • v0.7.1`) with `0` page errors.
  - Note: Local shell verification ran with no `.env` file present (`copilot_configured: false`), exercising deterministic offline Copilot fallback cleanly; live Gemini `gemini-2.5-flash` remains supported when `OASISGUARD_GEMINI_API_KEY` is provided via environment or gitignored `.env`.
- **Scenarios & Features Verified**:
  - All 3 synthetic presets (`Normal conditions`, `Excess irrigation`, `High salinity`).
  - Live Open-Meteo weather fetch (`09_water_live_open_meteo.png`) returning live Al Dhafra `ET₀` (`3.77 mm/day` for `2026-12-12`).
  - Downloadable report export (`oasisguard_report_en.html`).
  - Full Arabic RTL switch (`10_overview_arabic_rtl.png`).

## 3. Responsive Product Redesign Verification (Playwright Across 9 Viewports, EN & AR RTL)
- **Architecture**: Dedicated responsive HTML5/CSS/ES6+ PWA served directly by FastAPI at `/` (`backend/app/static/`), preserving all FastAPI `/api/v1/*` endpoints and keeping Streamlit `app.py` intact for backward compatibility.
- **Viewports Tested (`0` horizontal overflow, `0` broken images, `0` console/page errors)**:
  - **English LTR**: `320px`, `375px`, `390px`, `430px`, `768px`, `1024px`, `1366px`, `1440px`, `1920px` — **9/9 PASSED**
  - **Arabic RTL**: `320px`, `375px`, `390px`, `430px`, `768px`, `1024px`, `1366px`, `1440px`, `1920px` — **9/9 PASSED**
- **Functional & Accessibility Checks Verified**:
  - Accessibility landmarks (`<main>`, `<h1>`, `.skip-link`), `>= 48px` mobile touch targets, single visible language toggle on mobile (`<= 900px`), LTR-isolated numeric formatting in RTL tables/KPIs.
  - Dynamic live API recalculation (`Normal` `8,000 L/day` -> `Excess` `12,000 L/day` via `POST /api/v1/analyze`).
  - All 6 responsive views: **Home**, **My Farm** (SQLite CRUD + Open-Meteo/Hargreaves weather), **Simulation** (dual animated HTML5 canvases), **AI Assistant** (live grounded response verifying `6,353 L/day` + voice dictation/read-aloud with text fallback), **Reports** (SHA-256 report export), and **Advanced Analytics** (SVG Trade-Off Frontier, FAO reference leaching, Maas-Hoffman table, Phase B Monte Carlo controls, Phase C Measurement Intelligence table, honest ML/IoT boundary cards).
  - Loading state & HTTP `503` error recovery: simulated transient `503` on `/api/v1/analyze` -> error banner surfaced -> **Retry** button clicked -> recovered cleanly (`0` unhandled errors).
- **Captured Screenshots (`docs/screenshots/v08_redesign/`)**:
  - `01_desktop_1440_home_en.png` (1440px Desktop Home — EN)
  - `02_mobile_390_home_en.png` (390px Mobile Home — EN)
  - `03_desktop_1440_home_ar_rtl.png` (1440px Desktop Home — AR RTL)
  - `04_mobile_390_home_ar_rtl.png` (390px Mobile Home — AR RTL)
  - `05_desktop_1440_simulation_en.png` (1440px Dual Virtual Farm Simulation — EN)
  - `06_desktop_1440_analytics_en.png` (1440px Advanced Analytics — EN)
