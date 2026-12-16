# Changelog - OasisGuard AI

## [v0.8.0-phase-8.1 (dev)] - 2026-12-16 — High-Resolution Responsive Scaling (Up to 5K UHD)
### Improved & Added
- **Fluid High-Resolution Scaling (`backend/app/static/styles.css`, `app.js`)**: Eliminated the rigid `max-width: 1440px` bottleneck, fixed `232px` sidebar, and fixed `16px` root typography on high-resolution monitors (`>= 1600px`). Implemented fluid root scaling (`16px` → `27.6px` at 5K), adaptive sidebar rail (`248px` → `500px`), adaptive workspace width (`min(94%, 4320px)` lifting 5K horizontal utilization from `32.7%` to `94.1%` and QHD/Ultrawide/4K to `100.0%`), `78ch` readable prose measure, responsive SVG chart bounds, and dynamic HiDPI (`devicePixelRatio`) height/width backing buffers on the dual root-zone simulation canvases while preserving mobile, tablet, laptop, and Arabic RTL layouts.
- **Automated 8-Resolution, Zoom/DPR & 3-Engine QA Suite (`tests/e2e/test_phase81_hires_responsive.py`, `scripts/capture_hires_matrix.py`)**: Verified all 8 target resolutions (`390×844` .. `5120×2880`), `100%/125%/150%/200%` display scaling & browser zoom, and Chromium/Firefox/WebKit across EN & AR RTL and all 6 pages (`176 / 176` automated tests passing), with before-and-after screenshots captured under `docs/screenshots/v08_hires_scaling/`.

## [v0.8.0-phase-8 (dev)] - 2026-12-16 — Live Staging Validation, 35× Historical Speedup & UI Hardening
### Fixed & Added
- **35.6× Faster Exact 365-Day Historical Simulation (`uncertainty.py`, `historical_simulation.py`, `backend/app/main.py`)**: Diagnosed live Render Free-tier (`0.1 vCPU`) historical simulation timeout (`27.68s–31.28s` vs `15s` client timeout). Added exact vectorized `evaluate_historical_day_mc_fast()`, annual precomputation of constant `ECw`/LR/frontier factors, bounded `@lru_cache(maxsize=64)` with deep-copy isolation, and `anyio.to_thread.run_sync` non-blocking offload on `POST /api/v1/historical/simulate`. Reduced local cold 365-day (`mc_samples=400`) runtime from `13.268s` to `0.372s` (`1.17 ms` cached) with bit-for-bit identical scientific benchmarks (`4,380`, `2,690.036`, `3,744.373 m³/year`, `14.51%`).
- **Race-Safe UI & Zero Mixed-Language Flicker (`backend/app/static/app.js`)**: Added monotonic request sequence tracking (`analysisSeq`, `histSimSeq`) + `AbortController` cancellation so slow out-of-order responses never overwrite active dashboard KPIs; made `EN ↔ AR` language switching re-render client-side immediately on the same frame without redundant backend refetches or mixed-language flicker; increased `/historical/simulate` client timeout to `45s`.
- **XSS-Safe Copilot Markdown (`backend/app/static/app.js`, `styles.css`)**: Added `renderSafeMarkdown()` which escapes all HTML entities before rendering bold, inline code, lists, headings, and blockquotes so raw `**` tokens are formatted cleanly while blocking `<script>`/`<img onerror>` injection.
- **Render Proxy Forwarding, External HTTPS Smoke Suite & Validation Docs (`scripts/start_cloud.sh`, `scripts/smoke_staging.py`, `docs/PHYSICAL_DEVICE_CHECKLIST.md`, `docs/STAGING_VALIDATION_REPORT.md`)**: Added `--forwarded-allow-ips "*"` for Render TLS proxies, verified `12/12` live HTTPS API checks against `https://oasisguard-ai-staging.onrender.com` and `19/19` full smoke checks on the optimized build, and expanded the automated release gate to **172 / 172 passing tests** (`148` Pytest + `24` Playwright).

## [v0.8.0-phase-7 (dev)] - 2026-12-16 — Mobile Application Readiness (PWA, Voice, Resilience & Staging)
### Added
- **Installable Mobile PWA Assets & Manifest (`scripts/generate_pwa_assets.py`, `backend/app/static/icons/`, `manifest.json`, `index.html`, `styles.css`)**: Generated forest-green branded PNG icons (`icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon-180.png`) and iOS launch splash (`splash-1170x2532.png`); updated `manifest.json` (`standalone`, `display_override`, home-screen shortcuts), iOS Safari meta tags, `@media (display-mode: standalone)` styling, and `env(safe-area-inset-*)` mobile padding across top header, bottom bar, and `.main-area`.
- **Bilingual Mobile Installation Guide (`docs/MOBILE_INSTALL_GUIDE.md`, `backend/app/static/app.js`)**: Added complete English and Arabic Android Chrome and iOS Safari home-screen installation instructions in-app (Reports) and in documentation, clearly distinguishing automated mobile browser emulation from physical-device testing.
- **Offline Distinction, Network Resilience & Voice Accessibility (`backend/app/static/app.js`, `sw.js`)**: Hardened Service Worker (`oasisguard-shell-v080`) to cache only static shell and PNG icons while strictly skipping `/api/*`, `Set-Cookie`, and `Cache-Control: no-store` responses; added `#offline-banner` + `CACHED SNAPSHOT (OFFLINE)` badge with online recovery; added `AbortController` API timeouts with Retry; added spoken AI Assistant playback (`🔊 Listen`) and graceful text fallbacks for microphone denial, unsupported browsers, no-speech, and network errors.
- **HTTPS Security, `no-store` API Headers & Session-Mint Rate Limiting (`backend/app/main.py`, `config.py`)**: Enforced `Cache-Control: no-store, no-cache, must-revalidate, max-age=0` + `Pragma: no-cache` on all `/api/*` responses, verified `Secure` session cookies under HTTPS (`X-Forwarded-Proto: https`), and added per-IP sliding-window rate limiting (`OASISGUARD_PUBLIC_DEMO_SESSION_MINT_RPM`, HTTP `429`) on cookie-less `POST /api/v1/session/demo` calls.
- **Consecutive Calendar-Date Full-Year Validation (`src/oasisguard/decision/historical_simulation.py`)**: Replaced record-count-only full-year checks with `_validate_consecutive_full_year()`, verifying zero missing weather days, zero duplicates, strict daily consecutive spacing (`timedelta(days=1)`), all 12 calendar months, and leap-year completeness (`date_coverage_reason`).
- **Isolated Staging Deployment Configurations (`render.staging.yaml`, `docker-compose.staging.yml`, `DEPLOYMENT.md`)**: Added separate Render staging blueprint (`oasisguard-ai-staging`, `branch: dev/v0.8-phase-a`, `autoDeploy: false`) and local Docker Compose staging file (`127.0.0.1:8080`) so the real Linux container can be verified without touching the Milestone 3 production service (`oasisguard-ai-demo`).
- **Phase 7 Automated Verification (`tests/test_v080_phase7_mobile_pwa.py`, `tests/e2e/test_mobile_pwa_readiness.py`, `docs/screenshots/v08_mobile_pwa/`)**: Expanded the automated release gate to **168 / 168 passing tests** (`145` Pytest + `23` Playwright across Chromium, Firefox, WebKit, plus Android Chrome & iOS WebKit mobile emulation) with 5 captured mobile PWA screenshots.

## [v0.8.0 (dev — Independent Review Corrections)] - 2026-12-16 — P0/P1/P2 Audit Fixes
### Fixed & Added
- **P0 #1 — Cloud Container Serves Responsive PWA + Historical Archive (`Dockerfile`, `scripts/start_cloud.sh`, `render.yaml`, `DEPLOYMENT.md`)**: Bundled `data/historical` in the container, switched default `OASISGUARD_UI_MODE=pwa` serving FastAPI + PWA on `$PORT` (`8000`) with `/api/v1/health` health check, while preserving `OASISGUARD_UI_MODE=streamlit` as a legacy option.
- **P0 #2 — Secure Public-Demo Session Auth & Rate Limiting (`backend/app/main.py`, `config.py`, `static/app.js`)**: Added `POST /api/v1/session/demo` issuing an HMAC-SHA256 signed `HttpOnly; SameSite=Lax` cookie (`oasisguard_demo_session`) + bound `X-OasisGuard-CSRF-Token` + per-session write rate limiting (`429`) and session-isolated farm CRUD/Copilot/feedback, keeping `OASISGUARD_INTERNAL_API_TOKEN`, `OASISGUARD_SESSION_SECRET`, Gemini, and Supabase keys strictly server-side and admin feedback exports protected (`401`).
- **P0 #3 — Consistent Advisory-Only Historical Simulation (`historical_simulation.py`)**: Enforced `advisory_only = True`, `specialist_review_required = True`, and `actionable = False` consistently across all 365 daily records, visual farm frames, and aggregate governance.
- **P0 #4 — Removed Fabricated `previous_ece_ds_m` (`backend/app/static/app.js`)**: Stopped computing synthetic `value - 0.2`; `previous_ece_ds_m` stays `null` unless explicitly entered via the optional My Farm field.
- **P1 #5 — Honest Non-Finite `ECe` Quantiles (`uncertainty.py`)**: Replaced silent `+inf` dropping with full-sample order-statistic quantiles (`null` + `*_unbounded: true` for valid JSON), `non_finite_ece_fraction`, and explicitly labeled conditional `finite_only_*` percentiles.
- **P1 #6 — Complete-Year vs. Incomplete-Period Totals (`historical_simulation.py`)**: Withholds `annual_volume_*` and annual savings percentages whenever `evaluated_days < 365` or `missing_weather_days > 0`, reporting `period_*` totals explicitly instead.
- **P1 #7 — Isolated Historical Playback (`backend/app/static/app.js`)**: Stored playback state in `simPlaybackOverride` with `et0_origin = "weather_model"` so scrubbing historical dates never mutates or contaminates real-farm settings.
- **P1 #8 — Shared-MC Evaluation Across All Three Policies (`historical_simulation.py`)**: Extracted daily Monte Carlo satisfaction/failure metrics for `fixed_baseline`, `crop_only`, and `uncertainty_aware` from identical shared CRN samples, distinctly separated from nominal failure-day counts.
- **P1 #9 — Historical 2025 Comparison in Responsive Simulation UI (`backend/app/static/app.js`)**: Integrated live EN/AR annual & 4-season comparison tables wired to `POST /api/v1/historical/simulate` with provenance chips and scientific limitations.
- **P2 #10–12 — Release Polish (`0.8.0` sync, `os.pathsep`, mobile ordering, `"Low modeled risk"`)**: Synchronized `0.8.0` version strings across API/reports/UI/configs, replaced hardcoded `";"` `PYTHONPATH` separators with `os.pathsep`, reordered mobile Home layout so water KPIs and safety guidance appear above decorative imagery, and updated risk badges to `"Low modeled risk"` / `"مخاطر نموذجية منخفضة"`.

## [v0.8.0-phase-d (dev)] - 2026-12-15 — Phase D Historical Al Dhafra Simulation & Multi-Policy Comparison Engine
### Added
- **Verified Full-Year Al Dhafra Historical Weather Archive (`data/historical/al_dhafra_liwa_2025.json`, `scripts/fetch_al_dhafra_historical.py`)**: Retrieved and cached 365 complete consecutive days (`2025-01-01` .. `2025-12-31`, `0` nulls) for Liwa Oasis (Mezaira'a), Al Dhafra (`23.1333° N, 53.7833° E`) from Open-Meteo Historical Weather API (ERA5 / ERA5-Land reanalysis) with full coordinates, units, CC BY 4.0 / Copernicus C3S attribution, retrieval timestamp, explicit missing-data policy, and canonical SHA-256 checksum.
- **Historical Multi-Policy Simulation Engine (`src/oasisguard/decision/historical_simulation.py`)**: Compares Fixed Baseline (`S0`), Crop-Only (`S1`, zero leaching), and Uncertainty-Aware Robust (`Phase B` exact Monte Carlo model) policies on identical historical daily weather records; aggregates seasonal (`winter`, `spring`, `summer`, `autumn`) and annual volumes, water differences, and constraint-failure counts; handles missing weather and infeasible days transparently (`withheld_infeasible`, `daily_liters = None`, never counted as `0 L/day` savings); preserves specialist-review gates, provenance separation, steady-state vs. transient disclaimers, and drainage/salt-fate limitations.
- **Structured Backend API for Historical & Future Visual Farm Playback (`backend/app/main.py`, `backend/app/schemas.py`)**: Added `GET /api/v1/historical/weather` and `POST /api/v1/historical/simulate` (supporting optional `visual_farm_frames` with 4-layer conceptual steady-state root-zone snapshots).
- **Phase D Automated Test Suite (`tests/test_v080_phase_d_historical.py`)**: Added 5 scientific consistency, Phase B exact equivalence, infeasible-day transparency, missing-weather fallback, reproducibility, and API contract tests.

## [v0.8.0-tdd-qa (dev)] - 2026-12-15 — Strict TDD Workflow, Cross-Browser QA Matrix & Performance Optimization
### Added
- **Strict TDD & Release QA Standard (`docs/TDD_WORKFLOW.md`, `pytest.ini`, `scripts/run_qa_audit.py`)**: Codified mandatory baseline-first regression runs, Red → Green → Refactor workflow, zero-tampering test integrity policy, emulation-vs-physical-device provenance rules, and a one-command release audit runner.
- **Automated WCAG 2.1 AA Accessibility & Performance Evaluator (`src/oasisguard/qa_audit.py`, `tests/test_v080_tdd_harness.py`)**: Implemented unit-tested W3C WCAG 2.1 contrast ratio math, DOM accessibility snapshot evaluation, explicit performance budget verification, and `QAReportMetadata` guardrails forbidding emulation runs from claiming physical-device testing.
- **Cross-Browser Playwright Suite (`tests/e2e/test_cross_browser_qa.py`)**: Automated testing across **Chromium (`143.0.7499.4`)**, **Firefox (`144.0.2`)**, and **WebKit (`26.0`)** on Desktop (`1440×900`) and Mobile Emulated (`390×844`) viewports in English (LTR) and Arabic (RTL), capturing 9 cross-browser screenshots (`docs/screenshots/v08_qa_matrix/`) and raw measured JSON (`docs/qa_audit_latest.json`).
- **Versioned `TEST_REPORT.md`**: Restructured report with explicit `Passed`, `Failed`, and `Pending` sections, measured cross-browser performance/accessibility tables, defect-resolution log, and emulation-vs-physical-device disclosures.

### Fixed
- **Static Image Payload Bloat (`backend/app/static/assets/`, `backend/app/main.py`)**: Optimized `liwa_palms_hero.jpg` (`1,100.4 KB → 261.1 KB`) and `palm_drip_cutaway.jpg` (`853.6 KB → 187.5 KB`) to progressive `1280×720` JPEGs and added `Cache-Control: public, max-age=86400` middleware for `/static/assets/*`, reducing total measured page assets from `2,082.4 KB` (`4,029.6 KB` on WebKit AR switch) down to `577.0 KB` (`1,019.0 KB` on WebKit AR switch) and passing the `1,500 KB` release budget across all 3 engines.
- **Pytest Import Precedence (`pytest.ini`)**: Set `pythonpath = backend src` so `backend/app` resolves reliably ahead of root `app.py` without requiring manual `PYTHONPATH`.

## [v0.8.0-responsive-redesign (dev)] - 2026-12-15 — Responsive Product Redesign (FastAPI-Served Bilingual PWA)
### Added
- **Dedicated Responsive Agricultural Web Application (`backend/app/static/index.html`, `styles.css`, `app.js`, `sw.js`)**: Built a zero-build-chain, production-quality HTML5/CSS/ES6+ responsive PWA served directly by FastAPI at `/`, adopting the forest-green (`#12372A`), warm ivory (`#FAF8F3`), sage (`#D3E4CC` / `#EBF4E8`), water-blue (`#E7F2FB`), and warm amber (`#FCE9BC`) design system while keeping `app.py` (Streamlit) intact for backward compatibility.
- **Realistic Date Palm Visual Assets (`backend/app/static/assets/liwa_palms_hero.jpg`, `palm_drip_cutaway.jpg`)**: Integrated high-resolution Al Dhafra / Liwa date palm grove photography and a conceptual drip-irrigation cutaway illustration.
- **Additive Backend Endpoints (`backend/app/main.py`, `backend/app/schemas.py`)**: Mounted `/static`, served Service Worker `/sw.js`, and added `POST /api/v1/reports/export` (with `X-OasisGuard-Input-Hash` SHA-256 header) and `POST /api/v1/virtual-farm/state` connecting every rendered value live to the deterministic scientific, Phase B Monte Carlo, and Phase C Measurement Intelligence engine.
- **Responsive Navigation & Full Bilingual EN/AR RTL (`320px–1920px`)**: Implemented sticky desktop rail (`232px`), compact mobile header + sticky 6-tab bottom bar (`<= 900px`), `>= 48px` touch targets, logical RTL CSS mirroring, LTR-isolated numerals, browser-native Web Speech read-aloud/dictation with text fallback, and live loading + HTTP error-recovery banners with Retry.
- **Verification (`tests/test_v080_responsive_web.py`, `docs/screenshots/v08_redesign/`)**: Expanded automated test suite to **124 passing tests** and verified all 9 viewports (`320, 375, 390, 430, 768, 1024, 1366, 1440, 1920 px`) in both EN and AR RTL via Playwright (`0` overflow, `0` console/page errors, live API recalculation, live AI Assistant, and 503 Retry recovery).

## [v0.8.0-phase-c-mvp (dev)] - 2026-12-15 — Phase C Measurement Intelligence, Mobile-First Farmer MVP, Voice Accessibility & Future ESP32 Architecture
### Added
- **Phase C Measurement Intelligence (`src/oasisguard/decision/measurement_intelligence.py`)**: Implemented calculated Common-Random-Numbers decision-sensitivity ranking across `ECw`, `ET₀`, `Kc`, and application efficiency (never hardcoded), prioritized blocking field-evidence gaps separately, enforced explicit `formal_evpi_claimed: false` non-EVPI disclosures (API, Optimization Lab, reports, and Copilot guardrails), and surfaced a plain-language **"Most Helpful Next Field Check"** card on Farm Dashboard Home (EN & AR).
- **Mobile-First Farmer MVP Redesign (`app.py`, `en.json`, `ar.json`)**: Added 48px+ mobile touch-target buttons, accessible one-tap top Quick Navigation pills (`Home`, `My Farm`, `Water & Soil`, `AI Assistant`, `Reports`), clear color-coded **Live / Cached / Simulated / User Farm Data** badges, mobile viewport CSS breakpoints, guided onboarding with **Install on Phone** steps, and expandable technical details while preserving the full Advanced Analytics workspace.
- **Installable Web App Metadata (`backend/app/static/manifest.json`, `icon.svg`, `main.py`)**: Served PWA `/manifest.json` (`display: standalone`, forest-green theme) and `/icon.svg` from FastAPI.
- **Optional Voice Accessibility (`src/oasisguard/voice_accessibility.py`)**: Added zero-dependency browser-native Web Speech read-aloud (`SpeechSynthesis`) on Farm Dashboard Home and optional voice-to-text dictation helper (`SpeechRecognition`) on AI Assistant in EN & AR RTL with graceful fallback when unsupported.
- **Future ESP32 Hardware Integration Architecture (`docs/iot_hardware_architecture.md`)**: Reviewed `backend/app/domain/iot.py` and documented the reference future hardware architecture for ESP32-S3, inline water `ECw` probes, multi-depth soil moisture/`bulk_sensor` probes, `DS18B20` temperature sensors, and inline flow meters over MQTT/TLS — keeping `connected: false`, `readings_stored: false`, zero fabricated readings, and no autonomous valve actuation.
- **Phase C & MVP Test Suite (`tests/test_v080_phase_c_mvp.py`)**: Expanded automated test suite to **123 passing tests**.

## [v0.8.0-phase-b (dev)] - 2026-12-15 — Phase B Uncertainty-Aware Decision Engine, Virtual Farm Simulator & Phase A Usability Completion
### Added
- **Interactive Virtual Farm Simulation (`src/oasisguard/virtual_farm.py`, `app.py`, `en.json`, `ar.json`)**: Added a lightweight, responsive HTML5 Canvas 2D virtual farm visualization depicting date palms, drip irrigation infrastructure, FAO-29 `40-30-20-10` root-zone soil layers, and animated conceptual water and salt movement — connected live to `/api/v1/analyze` (deterministic + Monte Carlo uncertainty engine). Includes side-by-side Baseline vs. Modeled Alternative comparison, interactive controls (irrigation volume, `ECw`, `ET0`, palm count, efficiency), 1-click scenario presets, verified historical / multi-day Open-Meteo weather playback support, explicit conceptual-illustration disclaimers, dedicated **Advanced Analytics → Virtual farm simulator** page, and a simplified compact **Visual Farm Snapshot** in **Farm Dashboard → Home** (EN & AR RTL, desktop & mobile).
- **Vectorized Monte Carlo Uncertainty Engine (`src/oasisguard/decision/uncertainty.py`)**: Implemented reproducible (`np.random.default_rng(seed)`), vectorized NumPy evaluation of fixed irrigation candidates across shared sampled `ECw`, `ET0`, `Kc`, and application efficiency conditions (Common Random Numbers), reporting assumed constraint satisfaction fractions, water-demand failures, salinity threshold exceedances (`ECe >= 4.0` and `>= 6.8 dS/m`), `p05–p95` uncertainty bands, explicit uncalibrated distribution assumptions (`field_calibrated: false`), and minimum-water robust alternatives while preserving all deterministic specialist-review gates.
- **API, UI, Report & Copilot Phase B Integration**: Added optional `UncertaintyInput` to `AnalysisRequest`, surfaced `monte_carlo_uncertainty` in `/api/v1/analyze`, added interactive uncertainty-band chart & robust screening controls in **Advanced Analytics → Optimization Lab** (EN & AR), integrated Monte Carlo summary into reports, and added EN/AR Copilot guardrails blocking empirical-probability overclaims.
- **Real-Farm Evidence Gate & Demo Separation**: Updated `select_recommendations()` and `AnalysisRequest` (`drainage_evidence_confirmed: bool = False`) so real-farm runs (`scenario_origin != "synthetic_demonstration"`) can never be classified as `actionable` when recent laboratory soil `ECe` or field drainage evidence is missing, while clearly distinguishing synthetic demonstration screening statuses.
- **Genuine Usability Improvements (`U01`, `U02`) in English & Arabic**: Implemented bullet-point Farm Dashboard explanations, **"Why do the daily water numbers differ?"** guide, **"Why is specialist review still requested when salinity risk looks low?"** callout, **"Simple Terms Guide"** (defining baseline irrigation, crop water need, leaching, and ECw vs. ECe), and clean localized **Weather Snapshot** tables; documented both real testers' qualitative feedback accurately in `docs/usability_results_template.md` without fabricating numerical ratings.
- **Phase B Test Suite (`tests/test_v080_phase_b_uncertainty.py`) & Phase A Additions**: Expanded automated verification to **115 passing tests**.

## [v0.8.0-phase-a (dev)] - 2026-12-15 — Phase A Scientific Consistency Refinement
### Added
- **Target-Based Candidate (`S2_target`) via Numerical Inversion (`leaching.py`, `scenarios.py`, `services.py`)**: Added `invert_steady_state_ece()` using monotone bisection of the FAO-29 Table 3 steady-state `ECe` closure on `[max(min_operational_lf, LR), max_operational_lf]` (`0.01..0.45`), respecting `LR`, operational caps, and explicit infeasibility.
- **FAO Reference Leaching Comparison & Localized Drip Limitation**: Preserved both conventional (`ECw/(5×ECe_t − ECw)`) and high-frequency (`ECw/(2×ECe_max)`) formulas via `reference_leaching_comparison()` and surfaced the uniform `40-30-20-10` vs. localized drip emitter-bulb limitation across API, Optimization Lab (EN/AR), reports, and Copilot context.
- **Theoretical Maas-Hoffman Relative Yield-Potential Comparisons**: Added `maas_hoffman_relative_yield_potential()` and `build_yield_potential_comparisons()` at `4.0` (100%, conservative default), `6.8` (90%, exploratory review-only), and `10.9 dS/m` (75%, exploratory review-only), strictly never actionable for `6.8`/`10.9` and explicitly labeled as non-forecast screening context.
- **Phase A Scientific Test Suite (`tests/test_v080_phase_a_scientific.py`)**: Added 7 automated test suites validating the `ECw = 6.0 → 12.84 dS/m` drip `S2` benchmark, target inversion & infeasibility, Maas-Hoffman review-only gating, efficiency consistency, `insufficient_evidence` & actual timestamps, rainfall provenance, and Copilot yield-forecast guardrails (**109 passing tests**).

### Fixed
- **Application Efficiency Consistency**: Added `resolve_application_efficiency()` and synchronized `evaluate_tradeoff_frontier` so volume calculation and `assess_salt_risk` always use the same efficiency; aligned `app.py` saved-farm defaults with `config/thresholds.yaml` (`default_application_efficiency = 80.0`).
- **`insufficient_evidence` Classification**: Fixed `salinity_rules.py` so missing water-balance inputs (`applied_l`/`etc_l` missing) never fall through as `low` risk, and moderate measured soil `ECe` (`[4.0, 6.8)`) without `ECw` retains `moderate` visibility with `expert_review_required = True`.
- **Actual Measurement Timestamps**: Added `measured_at` to `SalinityInput`, allowed `SalinityReading.timestamp = None`, stopped `services.py` from fabricating `datetime.now()`, and updated `_is_recent()` to reject missing/future timestamps while flagging undated readings `>= ece_90` as high risk.
- **Rainfall Provenance**: Exposed structured `input_provenance["rainfall"]` and UI `rain_origin` controls so effective rainfall provenance is explicit and never conflated with Open-Meteo precipitation.

## [v0.7.1] - 2026-12-13 — Milestone 3 Release Preparation
### Fixed
- **First-Click "Ask Copilot" Navigation (`app.py`, `src/oasisguard/ui_helpers.py`)**: Wired the Farm Dashboard Home CTA (`btn_jump_assistant`) to `on_click=navigate_workspace_page` targeting stable radio keys (`nav_farmer` / `nav_expert`) so it navigates directly to **AI Assistant** on the first click while preserving farm, scenario, language, and analysis context across English, Arabic RTL, desktop, and mobile layouts.

### Changed
- **Workspace Terminology Refinement**: Renamed user-facing workspaces to **Farm Dashboard** (`لوحة المزرعة`) and **Advanced Analytics** (`التحليلات المتقدمة`) under the **Workspace** selector, removing wording implying farmers lack technical expertise while preserving all internal identifiers and scientific guardrails.
- **Version Synchronization**: Synchronized all FastAPI endpoints (`/api/v1/health`, `/api/v1/meta`, OpenAPI), Streamlit page title, report generator (`APP_VERSION`), bilingual i18n footers/badges, and documentation to `0.7.1`.
- **Repository Hygiene & Readiness**: Added `data/private/`, `*.sqlite`, `*.sqlite3`, and `secrets.toml` to `.gitignore`; restored credential-free `.env.example`; updated `docs/milestone_readiness_report.md` for official Tatweer December 15 Milestone 3 requirements.

### Added
- **Navigation Regression Test**: Added `test_ask_copilot_navigation_callback_updates_radio_state_and_preserves_context` in `tests/test_v070_farmer_mode.py` (total **85 passing tests**).

## [v0.7.0] - 2026-12-13 — Farmer Experience Update
### Added
- **Dual Workspaces (`app.py`, `src/oasisguard/ui_helpers.py`)**: Added **Workspace** selector with **Farm Dashboard** (default, 5 operational pages: Home, My Farm, Water & Soil, AI Assistant, Reports) alongside **Advanced Analytics** (all 7 scientific pages preserved), sharing identical FastAPI analysis and guardrails.
- **Guided Onboarding & Plain-Language Reports**: Added a 5-step Quick Guide on Farmer Home and `render_farmer_summary_report` (HTML/Markdown) in `src/oasisguard/decision/report.py`.
- **Farmer-Audience Copilot**: Extended `CopilotChatRequest` and `backend/app/copilot.py` with `audience: "farmer" | "expert"` for plain-language live Gemini and offline deterministic explanations in English and Arabic.
- **Usability Testing Kit**: Added `docs/usability_test_script.md`, `docs/usability_feedback_form.md`, and `docs/usability_results_template.md` for two genuine external sessions ahead of December 15.
- **v0.7.0 Regression Tests**: Added 6 tests in `tests/test_v070_farmer_mode.py` (total **84 passing tests**).

### Changed
- **Visual Design**: Updated `.streamlit/config.toml` and `app.py` with deep forest green (`#1B4332`), sage accents, responsive KPI cards, traffic-light salt badges, light/dark-compatible surfaces, and full EN/AR RTL styling.

## [v0.6.3] - 2026-12-13
### Fixed
- **Eliminated `/api/v1/forecast/status` Cold Timeout**: Replaced synchronous `import sklearn` (~6.7s warm, >8s cold on Windows Python 3.14) in `backend/app/domain/forecasting.py` with cached `importlib.util.find_spec("sklearn") is not None` (`8.2ms` cold HTTP response).
- **Resilient API Client & Graceful UI Degradation**: Extracted `src/oasisguard/api_client.py` with controlled timeouts, limited read-only retries on transient `Timeout`/`ConnectionError`/5xx (never retrying 4xx or mutating POSTs), and non-throwing `safe_api_get` wrappers across `Scientific evidence`, `Copilot`, and `Farm configuration` so backend hiccups never crash the dashboard.
- **Consistent Ports & Hardened `launch.ps1`**: Parameterized `-BackendPort` (default `8000`), `-FrontendPort` (default `8501`), and `-StopExisting`; enforced matching `OASISGUARD_API_URL`, port-conflict/stale-process detection, and startup `/health` + `/copilot/status` checks.
- **Live Gemini UI Latch & Diagnostics**: Synced Streamlit's `copilot_offline_toggle` when backend credential status transitions, surfaced sanitized `fallback_reason` and active model name, and loaded both root `.env` and `backend/.env`.

### Added
- **Stability Regression Suite**: Added 7 regression tests in `tests/test_v063_stability.py` (total **78 passing tests**).

## [v0.6.2] - 2026-12-12
### Added
- **OasisGuard Copilot (`backend/app/copilot.py`, `app.py`)**: Added provider-independent LLM service (`LLMProvider` + `GeminiProvider`) and a dedicated 7th Streamlit page (`OasisGuard Copilot` / `مساعد OasisGuard الذكي`) with bilingual EN/AR chat, quick-ask prompts, and grounded context inspection.
- **Graceful Offline Deterministic Fallback**: Added bilingual (`en`/`ar`) deterministic explanation templates covering crop demand, salinity/`S0` baseline/EC separation, trade-off frontier conservation analysis, and scientific assumptions/references whenever credentials are missing or the LLM fails/times out.
- **Security, Rate Limiting & Guardrails**: Loaded credentials exclusively from environment variables (`.env.example` added; `backend/.env` gitignored), enforced `x-goog-api-key` header auth, response guardrail filtering against unverified savings claims or review overrides, secret scrubbing, sliding-window rate limiting (`429`), request timeouts, and question/context bounds.
- **Copilot Test Suite (`backend/tests/test_v062_copilot.py`)**: Added 6 test cases covering missing credentials, mocked Gemini success/503/timeout, hallucination guardrails, grounded context provenance, bilingual EN/AR fallback, rate limiting, and length limits.

## [v0.6.1] - 2026-12-12
### Added
- **Full Frontier Alternative Evaluation**: Added `evaluate_tradeoff_frontier` and `select_recommendations` (`src/oasisguard/decision/frontier.py`, `scenarios.py`) to evaluate all `LF = 0.05..0.45` points alongside `S1`/`S2`.
- **Baseline (`S0`) Modeled Salinity**: Added `assess_baseline_schedule` calculating `S0`'s modeled `LF`, `ECe_ss`, and risk level when sufficient inputs exist, with explicit assumptions displayed in the UI and plotted on the frontier chart.
- **Frontier & Gating Tests**: Added 5 tests in `tests/test_v061_frontier_gating.py` verifying unsafe candidates (`S1`, `S2`) are never recommended, high-salinity/zero-demand/missing-`ECw` cases withhold recommendations, and feasible frontier options are properly distinguished from actionable recommendations requiring agronomic review.

### Changed
- **Recommendation Gating**: `recommended_candidate_id` now strictly respects `expert_review_required`, distinguishing `actionable` recommendations from `feasible_requires_review` frontier alternatives and `none_feasible`.

## [v0.6.0] - 2026-12-12
### Added
- **Live Open-Meteo & Offline Fallback**: Added `/api/v1/weather/resolve` with disk caching, committed Al Dhafra offline snapshot (`data/cache/al_dhafra_snapshot.json`), and offline Hargreaves-Samani (`1985`) `Tmax`/`Tmin` fallback.
- **SQLite Farm Persistence in UI**: Wired `GET`/`POST`/`PATCH`/`DELETE /api/v1/farms` into Streamlit's **Farm configuration** page and sidebar source selector; safely migrated SQLite `farms` table with `tree_count`, `irrigation_method`, and `baseline_daily_liters`.
- **Complete Bilingual Dictionaries**: Created `src/oasisguard/i18n/en.json` and `ar.json` with full key parity for navigation, inputs, 4-level risk rubric rules, charts, reports, and disclaimers.
- **Downloadable Scenario Reports**: Added `src/oasisguard/decision/report.py` generating SHA-256 hash-stamped **HTML** (RTL-aware), **Markdown**, **JSON**, and **CSV** comparison reports.
- **Validation & API Test Suites**: Added 11 tests (`tests/test_v06_validation.py`, `backend/tests/test_v06_api.py`) covering FAO-29 Table 3 & Table 4 verification, hand-calculated examples, insufficient-evidence gating, i18n parity, report hashing, farm CRUD, and resilient weather fallback.
- **Milestone Evidence Pack**: Added `docs/usability_testing_form.md`, `docs/milestone_readiness_report.md`, updated `DEMO_GUIDE.md`, and captured 10 Windows Playwright screenshots in `docs/screenshots/`.

### Changed
- **FAO-29 Table 3 Steady-State ECe**: Upgraded `steady_state_ece()` in `src/oasisguard/agronomy/leaching.py` from the two-point average `(1 + 1/LF)/4` to the FAO-29 Rev. 1 (1985) `40-30-20-10` root-zone extraction model (`fao29_concentration_factor`).
- **Threshold Citations**: Corrected `config/thresholds.yaml` date-palm tolerance citations from `"FAO-29 Table 19"` to `"FAO-29 Rev. 1 (Ayers & Westcot, 1985), Table 4"`, marking published FAO/Maas-Hoffman constants `verified: true` while keeping local operational defaults `verified: false`.
- **Dashboard Charts & Aesthetics**: Added shaded risk zones, threshold lines, candidate volume bar chart, `ET₀` sensitivity chart, EC25 temperature compensation toggle, and localized rule rendering.

### Fixed
- **Windows Loopback Proxy Block**: Bypassed system `HTTP_PROXY`/`HTTPS_PROXY` for loopback FastAPI calls (`127.0.0.1` / `localhost`) in `app.py` and `launch.ps1`.
- **Floating-Point & Zero-Drainage Edge Cases**: Fixed `1e-16` floating-point leakage in `salinity_rules.py` that produced `5.4e14` dS/m on `S1` and triggered false `lf < lr` moderate warnings on `S2`.
- **Origin Enum Mismatch**: Fixed `reported_irrigation_origin` in `app.py` to use valid `Origin` enum values (`measured` / `synthetic_demonstration`).

## [v0.5] — independent recovery
- API-backed Streamlit pages and synthetic presets.
- Effective rainfall no longer subjected to a second deduction.
- Drainage screening uses infiltrated volume; zero-leaching estimates are undefined.
- Removed arbitrary legacy 20% leaching fallback and unconditional recommendation wording.
- Added Windows launcher and regression tests; 49 tests passed.

## [v0.4] - 2026-12-12
- Water-Salinity Optimization Engine (`S0`, `S1`, `S2`), Pareto trade-off frontier, and API `/analyze` integration.
