# Versioned Test Report — OasisGuard AI

## Release Record: `v0.8.4` — Final Judge Experience Optimization & Release (`234 / 234` Automated Release Gate)

- **Date**: 2026-12-19
- **Release Tag**: `v0.8.4` (preserving rollback checkpoints `rollback/v0.8.3-297e79e`, `rollback/v0.8.2-4f0b5c2`, `rollback/v0.8.1-ae5c826`, `v0.8.0` @ `992079a`, and `rollback/v0.7.1-e7db926` @ `e7db926`)
- **Hardening Scope (`v0.8.0` → `v0.8.1`)**:
  1. Fixed the TTS abbreviation expansion defect (`src/oasisguard/voice_accessibility.py`, `backend/app/static/app.js`) so the ordinary English preposition `"In"` (`"In Al Dhafra"`, `"In this scenario"`, `"In 2025"`) is never expanded into `"net irrigation requirement"`, while preserving mathematical contexts (`In = ...`, `Ig = In / Ea`, `In (mm/day)`, `ETc − Pe = In`, `(In)`) in both English and Arabic; bumped `TTS_CACHE_SCHEMA_VERSION` to `"v3-clean-in-math"` and PWA shell cache to `oasisguard-shell-v092`.
  2. Added 2 targeted EN/AR regression tests (`test_in_preposition_not_expanded_while_math_context_preserved_en_and_ar` in `tests/test_v080_voice_natural.py` and `test_tts_synthesize_preserves_in_preposition_and_expands_math_in_en_ar` in `tests/test_v080_gemini_tts.py`).
  3. Fixed the staging `d6cea70` stale-telemetry localization snapshot regression (`backend/app/static/app.js`, `sw.js`): added dedicated `refreshVirtualFarmLocalization()` using `getEffectiveAnalysisPayload()` and guarded `refreshAnalysis()` so EN → AR → EN language switches or Simulation navigation never overwrite a retained stale-telemetry snapshot (`8,256 L/day`, `ECw 2.48 dS/m`) with manual preset values (`12,000 L/day`, `ECw 1.20 dS/m`), verified by new E2E regression `test_phase91_language_switch_en_ar_en_preserves_retained_stale_snapshot_across_all_views`.
  4. Consolidated submission documentation (`README.md`, `CHANGELOG.md`, `TEST_REPORT.md`, `SCIENTIFIC_VALIDATION.md`), recorded genuine qualitative external usability review `U03` (practical farming experience; suggestions logged for future roadmap without claiming implementation) alongside `U01`/`U02` in `docs/usability_results_template.md`, added a blank future-session usability template (`docs/USABILITY_TESTING_TEMPLATE.md`), and prepared the verified 1080p demonstration assets (`docs/demo/` + GitHub Release `v0.8.1`).
- **Phase 9 Honesty Boundary**: The Virtual Field Station is a **deterministic simulated hardware integration prototype**, NOT a physically constructed or field-validated device. No physical ESP32 hardware is connected (`/api/v1/iot/contract` remains `connected: false`, `simulated_readings: false`), no pump/valve actuation exists, and bulk soil EC is never treated as laboratory `ECe`.
- **Production URL**: `https://oasisguard-ai-demo.onrender.com`
- **Isolated Staging URL**: `https://oasisguard-ai-staging.onrender.com`
- **Host Environment**: Windows (`win32`), Python `3.14.5`, Pytest `9.1.1`, Playwright `1.57.0`
- **Browser Engines Audited**: Chromium `143.0.7499.4`, Firefox `144.0.2`, WebKit `26.0`
- **Resolutions Audited**: Mobile (`390×844`), Tablet (`768×1024`), High-Res Android Tablet (`2560×1600 @ 2x → 1280×800 / 800×1280` + split-screen), iPad Air (`2360×1640 @ 2x → 1180×820 / 820×1180` + split/Slide Over), 11-inch iPad Pro (`2420×1668 @ 2x → 1210×834 / 834×1210` + split/Slide Over), 13-inch iPad Pro (`2752×2064 @ 2x → 1376×1032 / 1032×1376` + 2/3, 50/50, 1/3 split), Laptop (`1366×768`), Desktop (`1440×900`), Full HD (`1920×1080`), QHD (`2560×1440`), Ultrawide (`3440×1440`), 4K (`3840×2160`), and 5K (`5120×2880`), plus `100%`, `125%`, `150%`, and `200%` display scaling / browser zoom — in both **English (LTR)** and **Arabic (RTL)**
- **Execution Mode**: **Live HTTPS Staging & Production Verification + Headless Browser Viewport Emulation (`physical_device_tested = false`)** — NOT physical smartphone/tablet/5K-display hardware testing
- **Workflow Standard**: [`docs/TDD_WORKFLOW.md`](docs/TDD_WORKFLOW.md)
- **Staging Validation Report**: [`docs/STAGING_VALIDATION_REPORT.md`](docs/STAGING_VALIDATION_REPORT.md)
- **Usability Evidence & Blank Template**: [`docs/usability_results_template.md`](docs/usability_results_template.md) · [`docs/USABILITY_TESTING_TEMPLATE.md`](docs/USABILITY_TESTING_TEMPLATE.md)
- **Demo Video Verification Summary**: [`docs/demo/VERIFICATION_SUMMARY.md`](docs/demo/VERIFICATION_SUMMARY.md)
- **Raw Measured JSON Output**: [`docs/qa_audit_latest.json`](docs/qa_audit_latest.json)

### Release Checkpoint Progression

| Checkpoint | Tag / Commit | Date | Pytest | Playwright E2E | Total Automated Gate | Key Delta |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Milestone 3 (Legacy Streamlit)** | `rollback/v0.7.1-e7db926` (`e7db926`) | 2026-12-15 | `102` | — | **`102 / 102`** | Initial cloud-ready Streamlit + FastAPI release |
| **Phase 9 (Virtual Field Station)** | `7740d3a` | 2026-12-17 | `180` | `34` | **`214 / 214`** | ESP32 simulated telemetry prototype & 5 VFS screenshots |
| **Phase 9 Stale-Analysis Fix** | `043f70c` | 2026-12-17 | `181` | `35` | **`216 / 216`** | TTS prompt-bleed fix (`a2f8535`) + explicit EN/AR stale-telemetry labels |
| **`v0.8.0` Production Release (Phase 9.1)** | `v0.8.0` (`992079a`) | 2026-12-17 | `182` | `37` | **`219 / 219`** | P0 numeric input validation, authoritative active snapshot, stale-report/Copilot withholding, P1 Arabic Analytics polish |
| **`v0.8.1` Final Submission Hardening** | `v0.8.1` (`ae5c826`) | 2026-12-18 | `184` | `38` | **`222 / 222`** | Context-aware `"In"` TTS math expansion (EN/AR), cache bump `v3-clean-in-math`, EN→AR→EN stale-telemetry snapshot preservation (`app.js`), consolidated submission docs & demo release assets |
| **`v0.8.2` Landing Page & Android PWA Scroll Fix** | `v0.8.2` (`4f0b5c2`) | 2026-12-19 | `185` | `40` | **`225 / 225`** | Animated landing page at `/`, dashboard at `/app`, SW shell isolation, and Android standalone vertical touch-scroll fix (`overflow-x: clip`) |
| **`v0.8.3` Production Release** | `v0.8.3` (`db8b1f8` / `297e79e`) | 2026-12-19 | `191` | `42` | **`233 / 233`** | Integrated `badr/scientific-report-v2` (`350d690`) + `U04` sequential stage loading, two-tier validation & EN/AR draft preservation (`7bdaff2`) + `U05` single state-aware audio button (`fbfd77a`) + root `JUDGES.md` |
| **`v0.8.4` Final Judge UX & AR Disclosure Release** | **`v0.8.4`** *(latest)* | **2026-12-19** | **`191`** | **`43`** | **`234 / 234`** | Home 1-click 2025 comparison card, `#hist-sim-panel` above VFS, dynamic 365-day policy takeaway, EN/AR savings context notes, full Arabic historical limitation translation, official 100-pt rubric map in `JUDGES.md`, and independent staging acceptance (`5bcb75c`) |

---

## 1. Executive Status Summary (`Passed` / `Failed` / `Pending`)

| Category | Status | Count / Scope | Notes |
| :--- | :---: | :---: | :--- |
| **Pytest Unit, Scientific, API, Security, Voice & VFS Suite (Deterministic / Mocked)** | **PASSED** | **184 / 184** | `0` failed, `0` skipped guardrails (adds 2 `v0.8.1` EN/AR `"In"` TTS abbreviation & math-context regression tests on top of the `182` `v0.8.0` checkpoint tests) |
| **Cross-Browser Playwright + Mobile PWA + High-Resolution + Voice/TTS + Phase 9/9.1 Suite (Emulated)** | **PASSED** | **38 / 38** | All 38 Playwright tests verified across Chromium, Firefox, and WebKit (`18` 3-engine WCAG/perf with `0px` overflow + `3` interactive/503 + `2` Mobile PWA + `2` UI resilience + `4` 8-res/4K/5K + `1` 17-cell tablet + `2` voice/TTS + `6` Phase 9/9.1 VFS/numeric/snapshot/EN→AR→EN localization tests) |
| **Total Automated Release Gate (`v0.8.1`)** | **PASSED** | **222 / 222** | `184` Pytest + `38` Playwright; `0` failures (`physical_device_tested = false`, `physical_hardware_connected = false`) |
| **Live Cloud TTS Listening Audit (Production `Charon` EN & AR)** | **PASSED** | **10 / 10 clips** | Verified via audio listening across all 9 demonstration narration segments (`en`) + live Arabic cloud preview (`ar`) — zero audible prompt instructions; `v0.8.1` additionally eliminates `"In"` preposition expansion natively on server & client |
| **Live HTTPS Staging & Production Verification** | **PASSED** | **19 / 19 smoke + prod audit** | Live HTTPS API, security/CSRF/session isolation, 365-day simulation (`4,380` → `3,441.8 m³`, `-21.42%`), VFS scenarios, Arabic RTL, and deployed `git_commit` verification |
| **Release-Blocking Defects (Critical / High)** | **NONE** | **0 unresolved** | Zero unresolved Critical or High defects |
| **Outstanding Non-Blocking Limitations** | **DISCLOSED** | **4** | (1) Automated browser tests use headless emulation (`physical_device_tested = false`); (2) No physical field sensors, autonomous irrigation control, or empirical field validation yet (all screening outputs modeled/synthetic); (3) Render Free tier experiences ~15–30s cold-start wakeups and ephemeral `/tmp` SQLite demo storage; (4) Google AI Studio Free-Tier quotas can trigger automatic failover/deterministic fallback under heavy sustained load |

---

## 2. High-Resolution Scaling Before vs. After Matrix (Phase 8.1)

Measured via [`scripts/capture_hires_matrix.py`](scripts/capture_hires_matrix.py) and enforced by [`tests/e2e/test_phase81_hires_responsive.py`](tests/e2e/test_phase81_hires_responsive.py):

| Display Profile | Viewport | BEFORE Width Used | AFTER Width Used | BEFORE Root / KPI Font | AFTER Root / KPI Font | Overflow |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Mobile** | `390×844` | `100.0%` | **`100.0%`** (`0 + 390px`) | `16.0px / 17.9px` | **`16.0px / 17.9px`** | `0px` |
| **Tablet** | `768×1024` | `100.0%` | **`100.0%`** (`0 + 768px`) | `16.0px / 17.9px` | **`16.0px / 17.9px`** | `0px` |
| **Laptop** | `1366×768` | `100.0%` | **`100.0%`** (`232 + 1134px`) | `16.0px / 23.7px` | **`16.0px / 21.2px`** | `0px` |
| **Full HD** | `1920×1080` | `87.1%` | **`100.0%`** (`248 + 1672px`) | `16.0px / 23.7px` | **`18.0px / 29.6px`** | `0px` |
| **QHD** | `2560×1440` | `65.3%` | **`100.0%`** (`320 + 2240px`) | `16.0px / 23.7px` | **`19.9px / 32.8px`** | `0px` |
| **Ultrawide** | `3440×1440` | `48.6%` | **`100.0%`** (`430 + 3010px`) | `16.0px / 23.7px` | **`22.5px / 37.2px`** | `0px` |
| **4K UHD** | `3840×2160` | `43.5%` | **`100.0%`** (`480 + 3360px`) | `16.0px / 23.7px` | **`23.7px / 39.1px`** | `0px` |
| **5K UHD** | `5120×2880` | **`32.7%`** | **`94.1%`** (`500 + 4320px`) | `16.0px / 23.7px` | **`27.6px / 45.5px`** | `0px` |

- **Zoom & Display Scaling (`100%`, `125%`, `150%`, `200%`)**: Verified on both `5120×2880` (`dpr = 1.0, 1.25, 1.5, 2.0`) and `1920×1080` (`dpr = 1.0, 1.25, 1.5, 2.0`) with `0px` horizontal overflow and zero clipped headers.
- **Before & After Screenshots**: Saved under [`docs/screenshots/v08_hires_scaling/before/`](docs/screenshots/v08_hires_scaling/before/) (8 PNGs) and [`docs/screenshots/v08_hires_scaling/after/`](docs/screenshots/v08_hires_scaling/after/) (11 PNGs, including 5K EN Home, 5K AR RTL Home, 5K Simulation, and 5K Advanced Analytics).

### High-Resolution Tablet Orientation, Split-Screen, Touch & DPR Matrix (17/17 Cells PASSED)

Verified via [`tests/e2e/test_phase81_tablet_matrix.py`](tests/e2e/test_phase81_tablet_matrix.py) using actual OS CSS logical viewports (`device_scale_factor = 2.0`, `has_touch = True`, real `.tap()` navigation, `2x` Retina canvas buffer check, `env(safe-area-inset-*)` rules, and Arabic RTL):

| Tablet Device (Physical @ DPR) | Engine | Modes & Actual CSS Viewports Tested | Nav Mode / Min Touch Height | Overflow / Overlap / Clip |
| :--- | :---: | :--- | :---: | :---: |
| **Android Tablet** (`2560×1600` @ `2x`) | Chromium | Landscape `1280×800` (EN + AR), Portrait `800×1280`, 50/50 Split `640×800`, 1/3 Split `427×800` | Sidebar `48px` / Bottom `54px` | `0px` / None / None |
| **iPad Air** (`2360×1640` @ `2x`) | WebKit | Landscape `1180×820`, Portrait `820×1180`, 50/50 Split `590×820`, Slide Over `375×820` | Sidebar `48px` / Bottom `54px` | `0px` / None / None |
| **11-inch iPad Pro** (`2420×1668` @ `2x`) | WebKit | Landscape `1210×834`, Portrait `834×1210`, 50/50 Split `605×834`, Slide Over `375×834` | Sidebar `48px` / Bottom `54px` | `0px` / None / None |
| **13-inch iPad Pro** (`2752×2064` @ `2x`) | WebKit | Landscape `1376×1032` (EN + AR), Portrait `1032×1376`, 2/3 Split `917×1032`, 50/50 Split `688×1032`, 1/3 Split `458×1032` | Sidebar `48px` / Bottom `54px` | `0px` / None / None |

Tablet screenshots & measured metrics: [`docs/screenshots/v08_hires_scaling/tablets/`](docs/screenshots/v08_hires_scaling/tablets/).

---

## 2B. Passed Tests — Pytest Regression Breakdown (`184 passed`, `0 failed`)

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
| `tests/test_v080_phase7_mobile_pwa.py` | Phase 7 Mobile PWA Readiness: PNG icons (`192`/`512`/`maskable`/`apple-touch-icon-180`) + iOS splash (`1170×2532`) + manifest & iOS meta tags, HTTPS `Secure` cookies + `Cache-Control: no-store` on `/api/*` + session-minting `429` rate limit, consecutive calendar-date full-year historical validation (gap, duplicate, shifted-year rejection + leap-year handling), isolated staging configs (`render.staging.yaml`, `docker-compose.staging.yml`) | 4 | 0 |
| `tests/test_v080_phase8_staging_hardening.py` | Phase 8 Live Staging Hardening: exact parity between `evaluate_historical_day_mc_fast` and full Phase B `run_monte_carlo_uncertainty`, cold 365-day speed (`< 3s` local, `0.372s` measured) + all 5 independent benchmarks + LRU cache deep-copy isolation (`1.17ms`), async `/api/v1/historical/simulate` endpoint & Render proxy forwarding | 3 | 0 |
| `tests/test_v080_voice_natural.py` | Natural EN/AR Voice Synthesis Helper: scientific abbreviation expansion (`ECe_ss`, `ECe`, `ECw`, `ET0`/`ET₀`, `dS/m`, `L/palm/day`, `FAO-56`/`FAO-29`, `p05–p95`), context-aware `"In"` math-only expansion (`In = ...`, `Ig = In / Ea`, `(In)` without expanding ordinary `"In"` prepositions), duplicate-word cleanup, concise EN/AR spoken farm summaries preserving specialist-review/advisory limitations | 3 | 0 |
| `tests/test_v080_copilot_diagnostics.py` | Structured Sanitized Copilot Diagnostic Logging, Fallback Categorization & Direct Fallback Answers: JSON logs (`oasisguard.copilot`) classifying `quota_exceeded`, `timeout`, `authentication_error`, `provider_error`, `guardrail_rejection`, HTTP status, latency & `correlation_id` with zero API keys/private farm names/user queries; `X-OasisGuard-Correlation-Id` header; all 4 core questions directly answered in EN & AR across Practical Guidance & Scientific Analysis | 3 | 0 |
| `tests/test_v080_copilot_formatting_audience.py` | Copilot Practical Guidance vs. Scientific Analysis UX, Release-Blocker Grounding Guardrail & Conservation Fallback: LaTeX-to-Unicode sanitizer, EN/AR Practical Guidance vs. Scientific Analysis (equations, units, refs, Monte Carlo uncertainty), crop-only schedule-prescription blocker on routine water-demand questions, direct EN/AR Scientific Analysis conservation fallback, modeled low salinity risk ≠ confirmed field safety, and separate concise `spoken_summary` | 7 | 0 |
| `tests/test_v080_gemini_tts.py` | Optional Gemini Cloud TTS, Prompt-Bleed Isolation, Cache Invalidation (`v3-clean-in-math`), Context-Aware `"In"` Expansion & Sanitized Diagnostics: disabled-by-default & secret-free `/api/v1/tts/status`, PCM-to-WAV wrapping, minimal text-only synthesis payload, multi-voice (`Charon`, `Aoede`, `Sulafat`) & `/preview`, bounded retries, synthetic demo LRU caching, private-farm privacy consent gate, per-client rate limiting, scrubbed fallback, and structured sanitized `oasisguard.tts` JSON logs | 10 | 0 |
| `tests/test_v080_release_audit.py` | Judge-Readiness Regression & Security Audit: Copilot `503` failover (`gemini-3.1-flash-lite`) + guardrail preservation, invalid inputs (`422`), extreme salinity (`ECw=25 dS/m`), CSRF/session isolation, feedback validation, SHA-256 report exports (4 formats × EN/AR), and 100% EN/AR PWA i18n parity | 4 | 0 |
| `tests/test_v090_virtual_field_station.py` | Phase 9 & 9.1 Virtual Field Station, Authoritative Snapshot & Stale-Telemetry Enforcement: deterministic ESP32 telemetry across 4 scenarios, unit conversions (`EC25`, `µS/cm`, `m³/hr`), invalid/stale blocking, bulk-EC ≠ lab-`ECe` guardrail, session isolation, FastAPI pipeline bridge, Copilot EN/AR stale-telemetry withholding, and exported report stale warnings | 8 | 0 |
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

## 3. Passed Tests — Cross-Browser Playwright, Accessibility, Performance, Mobile PWA, High-Res, Voice/TTS & Phase 9/9.1 Matrix (`38 passed`, `0 failed`)

Command:
```powershell
python -m pytest -v -m e2e tests/e2e
```

> **Emulation Disclosure**: Every tablet (`768×1024`) and mobile (`390×844`) row below was executed in **headless browser viewport emulation** on Windows (`physical_device_tested = false`). It validates responsive layout, WCAG 2.1 AA DOM rules, API integration, PWA shell/SW isolation, offline/timeout/session recovery, and 3-engine rendering parity, and does **not** replace physical iOS Safari or Android Chrome device testing.

### A. Measured Accessibility & Performance Matrix (18/18 PASSED)
Budgets enforced strictly: `DCL <= 2500ms`, `Load <= 4000ms`, `Time to Live KPI <= 3500ms`, `/api/v1/health <= 250ms`, `/api/v1/analyze <= 1200ms`, `Assets <= 1500 KB`, `Overflow <= 1px`, `WCAG 2.1 AA Violations == 0`, `Browser Errors == 0`.

| Browser Engine | Viewport (Emulated) | Lang | Overflow | WCAG A11y (10 Contrast Checks) | DCL (ms) | Load (ms) | Time to KPI (ms) | `/analyze` API (ms) | Assets (KB) | Result |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Chromium `143.0.7499.4` | Desktop `1440×900` | EN | `0px` | PASS (`0` violations) | `181.4` | `191.6` | `1183.3` | `96.9` | `603.1` | **PASS** |
| Firefox `144.0.2` | Desktop `1440×900` | EN | `0px` | PASS (`0` violations) | `465.0` | `468.0` | `2245.2` | `88.5` | `603.1` | **PASS** |
| WebKit `26.0` | Desktop `1440×900` | EN | `0px` | PASS (`0` violations) | `55.0` | `78.0` | `1101.9` | `86.4` | `603.1` | **PASS** |
| Chromium `143.0.7499.4` | Tablet `768×1024` (emul.) | EN | `0px` | PASS (`0` violations) | `41.9` | `135.1` | `1045.5` | `93.0` | `603.1` | **PASS** |
| Firefox `144.0.2` | Tablet `768×1024` (emul.) | EN | `0px` | PASS (`0` violations) | `422.0` | `424.0` | `3176.2` | `74.5` | `603.1` | **PASS** |
| WebKit `26.0` | Tablet `768×1024` (emul.) | EN | `0px` | PASS (`0` violations) | `54.0` | `97.0` | `1143.5` | `93.1` | `603.1` | **PASS** |
| Chromium `143.0.7499.4` | Mobile `390×844` (emul.) | EN | `0px` | PASS (`0` violations) | `44.3` | `185.4` | `1152.9` | `92.9` | `603.1` | **PASS** |
| Firefox `144.0.2` | Mobile `390×844` (emul.) | EN | `0px` | PASS (`0` violations) | `462.0` | `465.0` | `2216.9` | `80.8` | `603.1` | **PASS** |
| WebKit `26.0` | Mobile `390×844` (emul.) | EN | `0px` | PASS (`0` violations) | `47.0` | `85.0` | `1056.6` | `77.2` | `603.1` | **PASS** |
| Chromium `143.0.7499.4` | Desktop `1440×900` | AR | `0px` | PASS (`0` violations) | `43.2` | `128.2` | `1069.3` | `89.9` | `603.1` | **PASS** |
| Firefox `144.0.2` | Desktop `1440×900` | AR | `0px` | PASS (`0` violations) | `478.0` | `481.0` | `2033.1` | `80.1` | `603.1` | **PASS** |
| WebKit `26.0` | Desktop `1440×900` | AR | `0px` | PASS (`0` violations) | `51.0` | `75.0` | `1126.0` | `91.6` | `1046.1` | **PASS** |
| Chromium `143.0.7499.4` | Tablet `768×1024` (emul.) | AR | `0px` | PASS (`0` violations) | `38.9` | `133.2` | `1047.8` | `89.1` | `603.1` | **PASS** |
| Firefox `144.0.2` | Tablet `768×1024` (emul.) | AR | `0px` | PASS (`0` violations) | `434.0` | `473.0` | `1824.7` | `91.3` | `603.1` | **PASS** |
| WebKit `26.0` | Tablet `768×1024` (emul.) | AR | `0px` | PASS (`0` violations) | `47.0` | `89.0` | `1082.6` | `82.5` | `1046.1` | **PASS** |
| Chromium `143.0.7499.4` | Mobile `390×844` (emul.) | AR | `0px` | PASS (`0` violations) | `42.2` | `130.0` | `1098.4` | `83.9` | `603.1` | **PASS** |
| Firefox `144.0.2` | Mobile `390×844` (emul.) | AR | `0px` | PASS (`0` violations) | `383.0` | `385.0` | `1759.0` | `80.4` | `603.1` | **PASS** |
| WebKit `26.0` | Mobile `390×844` (emul.) | AR | `0px` | PASS (`0` violations) | `51.0` | `95.0` | `1300.5` | `91.8` | `1046.1` | **PASS** |

### B. Interactive Functional, HTTP 503 Recovery & Mobile PWA Readiness Suite (5/5 PASSED)
- **Chromium `143.0.7499.4`**, **Firefox `144.0.2`**, and **WebKit `26.0`** (`test_cross_browser_interactive_flows_and_error_recovery` — 3/3 PASSED):
  - Live API scenario recalculation (`Normal` `8,000 L/day` → `Excess` `12,000 L/day` → `Normal`), all 6 views, live 2025 historical simulation, grounded AI Assistant (`6,353 L/day`), and HTTP `503` fault injection → Retry recovery (`0` unhandled errors).
- **Android Chrome Mobile Emulation (`390×844`, `is_mobile=True`, `has_touch=True`, `physical_device_tested=False`)** (`test_mobile_pwa_readiness.py` — PASSED):
  - Verified Service Worker Cache Storage contains ONLY static shell/icon assets (**zero** `/api/*` or credential entries).
  - Verified bilingual Android Chrome & iOS Safari installation instructions in Reports.
  - Verified microphone permission-denied graceful text fallback (`#chat-voice-status`) and spoken AI response trigger (`SpeechSynthesis`).
  - Verified HttpOnly cookie expiry (`401`) → automatic session re-handshake → successful Copilot reply.
  - Verified offline banner (`Offline mode` + `CACHED SNAPSHOT (OFFLINE)` pill) and automatic online recovery.
  - Verified poor connection / `AbortController` API timeout (`350ms` simulated stall) → timeout banner → **Retry** recovery.
- **iOS WebKit Safari Mobile Emulation (`390×844`, `is_mobile=True`, `has_touch=True`, `physical_device_tested=False`)** (`test_mobile_pwa_readiness.py` — PASSED):
  - Verified iOS `apple-touch-icon-180.png`, `apple-touch-startup-image` splash link, `apple-mobile-web-app-capable`, `env(safe-area-inset-*)` styling, Arabic RTL layout mirroring (`dir="rtl"`), Arabic installation guide, and `0px` horizontal overflow.
- **Natural EN/AR Desktop & Mobile Emulated Voice, Formatting & Optional Gemini TTS Suite** (`tests/e2e/test_phase8_voice_natural.py` — 2/2 PASSED):
  - Verified natural **female** English (`Aria` over male `Guy` and `eSpeak`) and Gulf/UAE Arabic (`Fatima ar-AE` over male `Hamdan`, `Majed`, and `eSpeak`) device voice prioritization, tuned speaking rates (`0.94` EN / `0.92` AR), zero raw LaTeX/unrendered Markdown in displayed chat bubbles (`ETc = Kc × ET₀`, `≤ 4.0 dS/m`, `<strong>`, `<hr>`), real-backend Arabic Farmer Plain Language vs. Technical Scientific Detail responses, separate concise `spoken_summary` playback preserving exact numbers and modeled-safety/specialist-review warnings, Stop controls, Arabic RTL mobile (`390×844`, `has_touch=True`), and graceful fallback when `window.speechSynthesis` is absent.
  - Verified optional Gemini 3.8 Flash-Lite TTS is strictly on-demand (`0` calls before Listen), plays WAV audio with Pause/Resume/Stop controls, caches synthetic demo clips client-side (`1` request across 2 plays), and automatically falls back to natural female browser `SpeechSynthesis` (`Aria`) with a clear notice on HTTP `429` rate limiting. (*Note: official `ai.google.dev` documentation states Gemini TTS models generally require a billing-enabled project rather than free-tier allowances, and no live Gemini API key is stored in this repository; therefore `OASISGUARD_TTS_ENABLED` defaults to `false`, paid billing was NOT enabled, and all Gemini TTS integration & fallback paths were verified via `httpx.MockTransport` and Playwright route mocks.*)

### C. Captured Desktop, Tablet & Mobile Screenshots (`docs/screenshots/`)
- **Cross-Browser Matrix (`docs/screenshots/v08_qa_matrix/` — 18 PNGs)**:
  - **Chromium**, **Firefox**, and **WebKit** (EN & AR): `*_desktop_1440px_{en,ar}.png`, `*_tablet_emulated_768px_{en,ar}.png`, `*_mobile_emulated_390px_{en,ar}.png`
- **Phase 7 Mobile PWA Readiness (`docs/screenshots/v08_mobile_pwa/` — 5 PNGs, automated mobile emulation)**:
  - `android_emul_home_en.png`, `android_emul_install_guide_en.png`, `android_emul_voice_fallback_en.png`, `android_emul_offline_banner_en.png`, `ios_webkit_emul_home_ar.png`

---

## 4. Failed Tests

- **Current Automated Failures**: **`0`** (`222 / 222` automated tests passing: `184` Pytest + `38` Playwright across Chromium, Firefox, and WebKit).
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
