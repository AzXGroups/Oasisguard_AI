# OasisGuard AI (`v0.8.4`) — Official Judges' Guide & Evidence Hub

**Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra**  
*Tatweer Hackathon 2026 (Edition 2) — Environment Track · Team AzX*

> **Scientific & Engineering Honesty Notice**: OasisGuard AI is a working **advisory decision-support prototype**, not an autonomous irrigation controller and not a physically deployed IoT hardware product. All irrigation and salinity outputs are **modeled screening estimates** requiring specialist confirmation before field changes. No physical farm trial savings, no physical ESP32 deployment (`iot_connected = false`), no ML yield forecasts (`predictions_served = false`), and no formal institutional partnerships are claimed.

---

## 1. Quick Access

| Artifact | Direct Link | What Judges Will See |
| :--- | :--- | :--- |
| **Live Production MVP (Landing `/`)** | **[https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)** | Bilingual (EN / AR RTL) animated water-refraction overview with 1-click launch to `/app` |
| **Live Production Dashboard (`/app`)** | **[https://oasisguard-ai-demo.onrender.com/app](https://oasisguard-ai-demo.onrender.com/app)** | Full 6-view FastAPI Progressive Web App (Home, My Farm, Simulation, AI Assistant, Reports, Advanced Analytics) |
| **Final Demonstration Video (`1080p`)** | **[https://youtu.be/G0EWEUMcWp0](https://youtu.be/G0EWEUMcWp0)** | `3m 46s` genuine live production footage (Desktop + Mobile AR RTL, `Charon` cloud narration, synced subtitles) |
| **Public GitHub Repository** | **[https://github.com/AzXGroups/Oasisguard_AI](https://github.com/AzXGroups/Oasisguard_AI)** | Full source code, CI workflow, `234`-test suite, commit history, and release tags (`v0.8.0`–`v0.8.4`) |
| **Scientific Research Dossier (15-Page PDF)** | [`researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) | `FAO-56` / `FAO-29` equations (`EQ-01`–`EQ-12`), scenario reconciliation, 300-DPI figures, 26 verified references |
| **Numerical Verification Report (11-Page PDF)** | [`researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf) | Independent equation-by-equation numerical verification against `FAO-56`, `FAO-29`, and golden cases |
| **Automated QA & Usability Records** | [`TEST_REPORT.md`](TEST_REPORT.md) · [`docs/usability_results_template.md`](docs/usability_results_template.md) | `234 / 234` automated release gate + genuine qualitative external usability evidence (`U01`–`U05`) |
| **External User Evidence & Independent Validation (19 Dec)** | **[`docs/external_user_evidence_and_independent_validation.md`](docs/external_user_evidence_and_independent_validation.md)** · [`docs/external_user_survey_results.md`](docs/external_user_survey_results.md) | Independent 19 Dec live production validation + anonymous Google Forms survey (`9` received, `1` excluded, `8` retained; mean `4.75/5` ease of use; controlled recalculation retest PASS; frozen `v0.8.4` @ `b275c26` preserved) |

---

## 2. 60-Second Judge Walkthrough

*(Note: On Render's free tier, the first request after 15 minutes of inactivity may take ~20–40 seconds to wake the container.)*

1. **Immediate 2025 Annual Benchmark Discovery (`Home` → `Simulation`)**:
   - Open **[https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)** and click **`Try OasisGuard`** (or open **`/app`** directly).
   - Under **`Demo farm · Normal conditions`**, confirm crop water need is `6,352.9 L/day` (`127.1 L/palm/day`), baseline is `8,000 L/day`, and `ECw = 2.5 dS/m` yields modeled `ECe_ss = 3.27 dS/m`. Click **`🔊 Listen to today's summary`** to hear the single state-aware `Charon` audio button (`Idle` → `Preparing audio…` → `Stop audio` → `Idle`).
   - Right on **Home**, locate the **2025 Full-Year Comparison (Liwa, 365 Days)** card and click **`Run 2025 Excess-Irrigation Comparison`**. This switches to `Demo farm · Excess irrigation`, opens **Simulation** directly at the 2025 comparison card (above Virtual Field Station), and runs the full 365-day Liwa ERA5 simulation.
2. **Core Scientific Contrast — Crop-Only Salt Trap vs. Uncertainty-Aware OasisGuard (`Simulation`)**:
   - Inspect the **365-Day Policy Takeaway** banner and table for the synthetic Excess Irrigation benchmark (`12,000 L/day`, `ECw = 1.2 dS/m`):
     - **Fixed Baseline (`S0`)**: **`4,380 m³/year`** (over-irrigates across cooler months; `13` nominal water-deficit / `22` nominal salt-exceedance days).
     - **Crop-Only (`S1, LF = 0`)**: **`2,690 m³/year`** — saves water naively, but suffers **`365 / 365` nominal modeled salt-failure days** because zero leaching lets root-zone salt accumulate.
     - **Uncertainty-Aware OasisGuard (`Phase B`)**: **`3,441.8 m³/year`** — **`21.42%` modeled reduction** vs. fixed baseline (`938.2 m³/year` modeled difference) with **`0` nominal water-demand or salt-failure days** *(synthetic demonstration screening, not field-measured savings; specialist review required)*.
   - Also test the 1-click **Al Dhafra seasonal `ET₀` presets** (`Winter 4.05` → `Summer 9.35 mm/day`).
3. **High Salinity Safety Lockout (`Home` / `Advanced Analytics`)**:
   - Switch the top selector to **`Demo farm · High salinity`** (`ECw = 10.0 dS/m`).
   - Observe the red non-overridable safety banner (**"High modeled salt risk — do not reduce irrigation"**) withholding water-reduction advice pending lab `ECe` and specialist review.
4. **AI Assistant & Arabic RTL (`AI Assistant`)**:
   - Open **`AI Assistant`**, ask *"Can I reduce irrigation today?"*, and verify the reply cites the active deterministic engine snapshot and preserves safety caveats. Toggle **`العربية`** in the top bar for native Arabic RTL layout.
5. **Virtual Field Station Sensor Failure & Recovery (`Simulation` → `AI Assistant`)**:
   - In **`Simulation`**, scroll to **Virtual Field Station (`SIMULATED TELEMETRY`)**, select **`Normal Conditions`**, and click **`Analyze Simulated Telemetry`** (`8,256 L/day`, `ECw ≈ 2.48 dS/m`; `Bulk EC as Lab ECe: No (Blocked)`).
   - Switch to **`Sensor Failure`** and click **`Step`**. Verify **`Last valid analysis — outdated telemetry`** (Arabic: **`آخر تحليل صالح — بيانات استشعار قديمة`**) persists across **Simulation**, **Home**, **AI Assistant** (withholding current irrigation guidance), and exported **Reports**. Returning to **`Normal Conditions`** and clicking **`Analyze Simulated Telemetry`** restores current status.

---

## 3. System Architecture

```mermaid
flowchart LR
    subgraph Inputs["Inputs & Data Sources"]
        M["Manual Farm Inputs\n(My Farm Form + Two-Tier Validation)"]
        W["Weather & Historical Archive\n(Open-Meteo CC BY 4.0 + 2025 Liwa ERA5 + Hargreaves Fallback)"]
        V["Virtual Field Station\n(Deterministic ESP32-S3 Simulator — SIMULATED TELEMETRY)"]
    end

    subgraph Backend["FastAPI Backend (backend/app/)"]
        VAL["Pydantic Schema & Guardrail Validation\n(Strict ECw / Lab ECe / EC_bulk Isolation)"]
        ENG["Deterministic Scientific Engine\n(FAO-56 ETc, FAO-29 40-30-20-10, S2_target Bisection)"]
        MC["Phase B CRN Monte Carlo & Phase C\nMeasurement Intelligence + 365d / 4-Layer Transient"]
        AI["Grounded Gemini Copilot & Charon TTS\n(gemini-2.5-flash -> 3.1-flash-lite -> Offline Fallback)"]
        DB["SQLite WAL Repository\n(Session-Isolated Farms, Longitudinal Measurements, Feedback)"]
    end

    subgraph Client["Responsive Bilingual PWA (EN LTR & AR RTL)"]
        LAND["Animated Landing Page (/)\n(Canvas Water Refraction, Zero API Calls)"]
        PWA["6-View Dashboard (/app)\n(Authoritative activeSnapshot, Single-Button Audio, Offline SW)"]
        REP["SHA-256 Reports & Field Utilities\n(HTML / MD / JSON / CSV + WhatsApp/SMS Copy)"]
    end

    M --> VAL
    W --> VAL
    V -->|"Valid ECw & Flow Only\n(EC_bulk Quarantined)"| VAL
    VAL --> ENG
    ENG --> MC
    MC --> AI
    MC --> DB
    MC --> PWA
    AI --> PWA
    DB --> PWA
    PWA --> REP
    LAND -->|"Same-Origin /app CTA"| PWA
```

---

## 4. Technical Instructions

### Dependencies & Local Setup
- **Runtime**: Python `3.12+` (tested locally on Python `3.14.5`; Docker production image uses `python:3.12-slim`).
- **Lean PWA Dependencies**: [`requirements-pwa.txt`](requirements-pwa.txt) (`fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `httpx`, `numpy`, `pandas`, `PyYAML`, `requests`). Full dev/legacy dependencies: [`requirements.txt`](requirements.txt).

```powershell
# 1. Install lean FastAPI PWA runtime dependencies
pip install -r requirements-pwa.txt

# 2. Optional: configure environment variables (never commit real secrets)
Copy-Item .env.example .env

# 3. Start the FastAPI Responsive PWA server
$env:PYTHONPATH = "src;backend"
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
- **Landing Page**: `http://127.0.0.1:8000/`
- **Dashboard (`/app`)**: `http://127.0.0.1:8000/app`
- **OpenAPI Docs**: `http://127.0.0.1:8000/docs`

### Key Environment Variables (No Secrets Included)
Full template in [`.env.example`](.env.example):
- `OASISGUARD_UI_MODE=pwa` — serves the FastAPI Responsive PWA directly on `$PORT`.
- `OASISGUARD_PUBLIC_DEMO_MODE=true` — enables `HttpOnly` HMAC-signed session cookies + CSRF + per-session farm isolation.
- `OASISGUARD_DATABASE_PATH=/tmp/oasisguard_demo.db` — SQLite WAL database path.
- `OASISGUARD_LLM_PROVIDER=gemini`, `OASISGUARD_GEMINI_MODEL=gemini-2.5-flash`, `OASISGUARD_GEMINI_FALLBACK_MODEL=gemini-3.1-flash-lite`, `OASISGUARD_GEMINI_API_KEY=` *(leave empty for deterministic offline Copilot fallback)*.
- `OASISGUARD_TTS_ENABLED=true`, `OASISGUARD_GEMINI_TTS_MODEL=gemini-3.8-flash-lite-tts`, `OASISGUARD_GEMINI_TTS_VOICE_EN=Charon`, `OASISGUARD_GEMINI_TTS_VOICE_AR=Charon`.
- `OASISGUARD_INTERNAL_API_TOKEN=`, `OASISGUARD_SESSION_SECRET=`, `OASISGUARD_FEEDBACK_ADMIN_TOKEN=` *(server-side secrets, never sent to browsers)*.

### Reproducible Test Commands
```powershell
# Fast unit, scientific, numerical, SQLite WAL, voice & API suite (191 tests)
$env:PYTHONPATH = "src;backend"
pytest -v tests backend/tests --ignore=tests/e2e

# Complete automated QA release gate (191 Pytest + 42 3-browser Playwright E2E = 233 tests)
python scripts/run_qa_audit.py
```

---

## 5. Scientific Evidence

- **Core Equations & Citations**: Grounded in **FAO Irrigation & Drainage Paper 56** (`ETc = Kc × ET₀`, Eq. 62 arid `Kc` adjustment, Hargreaves–Samani `0.408 × Ra` fallback) and **FAO Irrigation & Drainage Paper 29** (exact 5-point `40-30-20-10` root-zone concentration factor `X(LF)`, Maas–Hoffman date palm threshold `ECe_t = 4.0 dS/m`, slope `b = 3.6%/dS/m`, `EC25` temperature normalization). Full derivations and 26 verified citations in [`researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) and [`SCIENTIFIC_VALIDATION.md`](SCIENTIFIC_VALIDATION.md).
- **Independent Numerical Verification**: [`researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf) verifies golden cases (`6 dS/m`, `15 dS/m` infeasibility cap, `LF` inversion, and `EC25` correction).
- **365-Day Historical Al Dhafra Simulation (`2025` Liwa ERA5, `2,540.6 mm` annual `ET₀`)**:
  - **Excess Irrigation Scenario (`ECw = 1.2 dS/m`, `50` palms, `1,000 m²`, `12,000 L/day` fixed baseline)**:
    - **Fixed Baseline (`S0`)**: **`4,380 m³/year`** (`13` nominal water-deficit / `22` nominal salt-exceedance days).
    - **Crop-Only (`S1, LF = 0`)**: **`2,690 m³/year`** (`2,690.0 m³`), with **`365 / 365` nominal modeled salt-failure days**.
    - **Uncertainty-Aware OasisGuard (`Phase B`)**: **`3,441.8 m³/year`**, with **`0` nominal modeled water-demand or salt-failure days** → **`21.42%` modeled annual reduction** (`938.2 m³/year` modeled difference; *synthetic screening, not field-measured savings*).
  - **Brackish Reference Scenario (`ECw = 2.5 dS/m`)**: `3,744.4 m³/year` (`14.51%` modeled reduction vs. `4,380 m³/year` excess baseline), while crop-only (`S1`, `LF = 0`) fails **`365 / 365`** nominal salinity days.
  - **Seasonal Al Dhafra Presets**: Winter `4.05`, Spring `8.26`, Summer `9.35`, Autumn `6.10 mm/day` (derived from the verified 2025 Liwa archive).
- **Salinity & Evidence Guardrails**: Automatic water reductions are withheld whenever modeled salinity risk is high, subsurface drainage is unconfirmed, or laboratory `ECe` is missing/outdated. Bulk soil sensor `EC_bulk` is never treated as laboratory `ECe` (`Guardrail G1`).

### Why Modeled Savings & Alternative Figures Differ Across Views

OasisGuard intentionally displays four distinct modeled quantities without forcing them to match, because each answers a different agronomic question:

| Modeled Quantity | Where Shown | Calculation Basis | Why It Differs |
| :--- | :--- | :--- | :--- |
| **1. Daily Best-Feasible Alternative** | Simulation (`best_feasible`), Advanced Analytics | Deterministic single-day `FAO-29` evaluation at today's constant `ET₀` | Lowest single-day water meeting nominal `ECe_ss <= 4.0 dS/m` with **no** Monte Carlo uncertainty buffer. |
| **2. Daily Uncertainty-Aware Robust Alternative** | Home, Simulation (`robust_mc`), Advanced Analytics | Single-day `ET₀` buffered across Monte Carlo draws (`p05–p95`, assumed uncalibrated distributions) | Typically recommends slightly **more** `L/day` than deterministic Best-Feasible to meet the configured assumed satisfaction target (`>= 85%`) under parameter uncertainty. |
| **3. Annualized Daily Pumping Estimator (`365×day`)** | Reports (`#pumping-cost-estimator`) | `(baseline_L - alt_L) / 1000 × 365` using today's active single-day delta | Constant-weather extrapolation for quick pumping energy/cost screening — **not** a seasonal historical weather simulation. |
| **4. Full-Year 2025 Historical Weather Simulation** | Home 2025 card → Simulation (`#hist-sim-panel`) | Re-solves every day across all 365 varying 2025 Liwa ERA5 daily `ET₀` values (`2,540.6 mm/yr`) | Captures winter-to-summer weather variation (e.g., `4,380` → `3,441.8 m³/yr`, `21.42%` modeled reduction in synthetic Excess Irrigation). |

---

## 6. Novelty (Grounded Technical Distinctions)

OasisGuard AI's novelty is **not merely its AI chatbot**, and it does **not** claim global uniqueness over established agronomic software (FAO CROPWAT, FAO AquaCrop, CropX, or ICBA Palm Smart Management). Its contribution is integrating five mutually reinforcing engineering and scientific safeguards inside one open, zero-install bilingual PWA:

1. **Exact Monotone-Bisection Target-Salinity Inversion (`S2_target`) + `40-30-20-10` Frontier**: [`invert_steady_state_ece()`](src/oasisguard/agronomy/leaching.py#L123) and [`build_target_inversion_candidate()`](src/oasisguard/decision/scenarios.py#L12) solve for the exact leaching fraction meeting `ECe_t = 4.0 dS/m` across the full [`evaluate_tradeoff_frontier()`](src/oasisguard/decision/frontier.py#L39) curve, rather than relying only on coarse fixed-step tables or `LF = 0` schedules.
2. **Common-Random-Numbers (CRN) Monte Carlo Uncertainty + Counterfactual Measurement Intelligence**: [`run_monte_carlo_uncertainty()`](src/oasisguard/decision/uncertainty.py#L258) exposes both deterministic `Nominal ECe_ss` and `MC p05–p95` bands, while [`run_measurement_intelligence()`](src/oasisguard/decision/measurement_intelligence.py#L186) ranks which single missing field check (e.g., drip efficiency, well `ECw`, or lab `ECe`) most reduces decision uncertainty.
3. **Strict Sensor Physics Isolation (`ECw` ≠ Lab `ECe` ≠ `EC_bulk`) & Fault-Tolerant Stale-Telemetry Withholding**: Enforced in [`backend/app/domain/virtual_station.py`](backend/app/domain/virtual_station.py) and `state.activeSnapshot` in [`backend/app/static/app.js`](backend/app/static/app.js), ensuring sensor failures preserve `"Last valid analysis — outdated telemetry"` and withhold current recommendations across all 6 views, Copilot, voice, and exported reports.
4. **Deterministic-Engine-Grounded Bilingual AI & Clean `Charon` Cloud Voice**: [`backend/app/copilot.py`](backend/app/copilot.py) and [`backend/app/tts.py`](backend/app/tts.py) constrain LLM explanations to the active deterministic snapshot, strip prompt-bleed, expand mathematical `"In"` symbols only in genuine formula contexts, and provide a single state-aware playback button in English LTR and Arabic RTL.
5. **Zero-Hardware-Barrier Onboarding with Exploratory 4-Layer Transient Salt Preview**: [`simulate_transient_root_zone_salt_balance()`](src/oasisguard/decision/historical_simulation.py#L140) and [`fao56_date_palm_stage_kc()`](src/oasisguard/agronomy/crop_coefficients.py#L31) let growers and advisors start at `$0` hardware cost while transparently preparing for future calibrated ESP32-S3 telemetry.

---

## 7. Real-User Evidence (`U01`–`U05` & Anonymous External Survey)

Five genuine qualitative external usability reviews are documented in [`docs/usability_results_template.md`](docs/usability_results_template.md) *(numerical SUS/task-timing scores were not collected and are marked **Not collected**; these reviews provide qualitative usability evidence only, **not** scientific field validation)*:

| ID | Date & Reviewer Profile | Key Learning | Implemented in `v0.8.4` | Remaining Roadmap (Not Claimed) |
| :---: | :--- | :--- | :--- | :--- |
| **`U01`** | 15 Dec 2026 · Environmental engineer | Dense paragraphs slowed first-view comprehension. | Scannable bilingual bullet points on Home & salinity cards. | — |
| **`U02`** | 15 Dec 2026 · Engineering student | Daily water figures, low-risk specialist review, technical terms, and weather provenance needed plain explanations. | Added *"Why do the daily water numbers differ?"*, *"Why specialist review when risk is low?"*, Simple Terms Guide, and clear weather provenance. | — |
| **`U03`** | 18 Dec 2026 · Practical farming experience | Bilingual UI & voice praised (especially for older farmers); questioned synthetic summer/saline demo volumes (reinforcing field calibration); suggested seasonal presets, cost screening, SMS sharing, multi-plot & affordable sensors. | Added 1-click Al Dhafra seasonal `ET₀` presets, user-entered pumping energy/cost screening estimator, and 1-tap WhatsApp/SMS summary copy. | Multi-plot GIS management, automated carrier SMS push alerts, and physical sensor hardware remain future work. |
| **`U04`** | 19 Dec 2026 · External tester (anonymous) | Generic loading text hid active stage; form validation needed inline highlights, impossible vs. unusual-valid distinction, and input retention. | Added sequential actual-stage loading (`Connecting…` → `Validating…` → `Calculating…` → `Preparing…`), two-tier inline validation, and `EN ↔ AR` unsaved draft preservation. | — |
| **`U05`** | 19 Dec 2026 · External tester (anonymous) | Separate Listen / Pause / Stop buttons felt redundant and unclear. | Consolidated into one state-aware playback button (`Idle` → `Preparing audio…` → `Stop audio` → `Idle`) across Home, AI Assistant, and previews (EN & AR). | — |

### Anonymous External User Survey & Independent Live Validation (`19 December 2026`)

Full analyzed survey evidence and independent live production acceptance checks are documented in **[`docs/external_user_evidence_and_independent_validation.md`](docs/external_user_evidence_and_independent_validation.md)** (companion survey summary in [`docs/external_user_survey_results.md`](docs/external_user_survey_results.md)):
- **Sample & Screening**: `9` anonymous Google Forms submissions received (all self-declared adults outside Team AzX who personally used the prototype and consented to anonymized sharing). `1` submission was excluded (described unrelated AI photo editing), leaving **`8` retained relevant responses** (`7` self-reported first-time respondents and `1` returning respondent). Returning respondents are **not** double-counted with `U01`–`U05`, and `1` retained follow-up with vague task evidence is not treated as a verified detailed usability session.
- **Quantitative Summary (`n = 8`)**: Mean ease-of-use rating **`4.75 / 5`** (`7/8` or `87.5%` rated `5/5`; `1/8` rated `3/5`). Backgrounds: `5` adult students, `2` agriculture/environment/engineering professionals, and `1` person with practical farming experience.
- **Self-Reported Features Tested**: My Farm custom inputs (`7/8`), Simulation / Virtual Field Station (`7/8`), AI Assistant (`7/8`), Home dashboard (`6/8`), Analytics or report download (`4/8`), and Arabic language or voice playback (`3/8`).
- **Qualitative Feedback, Controlled Live Retest & Preserved Concern**: Respondents valued the visual irrigation comparison, consolidated farm dashboard, adjustable simulation inputs, drip-irrigation explanations, and water-saving recommendations; they requested real-time data, additional visual polish, better organization, and clearer feedback when applying changed farm inputs. One professional respondent specifically reported that irrigation calculations appeared unchanged after editing farm inputs. A targeted independent Chromium live retest on production `v0.8.4` (`ET₀` `6 → 3 mm/day`, baseline `8,000 → 6,000 L/day`, pressing **Update live calculations**) observed crop water demand updating `127 → 64 L/palm/day` and modeled alternative updating `7,462 → 3,731 L/day` across Home, Simulation, Advanced Analytics, and the clipboard report (`PASS` for tested workflow; reported defect not reproduced). This targeted independent live verification is distinct from the previously recorded `234 / 234` automated QA release gate (`b275c26`); no runtime fix was made in frozen `v0.8.4`, and the original user feedback is preserved as a **potential usability concern requiring further investigation** — not a confirmed bug and not a completed fix.
- **Limitations**: Small anonymous convenience sample of self-reported usability feedback; cannot independently verify identity or uniqueness, and does **not** constitute population research, scientific field validation, or proof of measured water savings.

---

## 8. Real vs. Simulated Transparency Matrix

| Component | Status | Honest Classification & Boundaries |
| :--- | :---: | :--- |
| **FastAPI + SQLite WAL Backend, PWA, Security, SHA-256 Reports** | **Real Working Software** | Live in production at `https://oasisguard-ai-demo.onrender.com/`; verified by `233 / 233` automated tests. |
| **2025 Liwa Weather Archive & Open-Meteo `ET₀`** | **Real Historical / Live Weather Data** | 365-day SHA-256-verified 2025 Liwa Oasis ERA5 archive + live Open-Meteo `et0_fao_evapotranspiration` (`CC BY 4.0`). |
| **Gemini Copilot & `Charon` Cloud TTS** | **Real External Cloud APIs** | Live `gemini-2.5-flash` (with `gemini-3.1-flash-lite` failover) and `gemini-3.8-flash-lite-tts` (`Charon`), plus deterministic offline fallback. |
| **Demo Farm Profiles (`Normal`, `Excess`, `High Salinity`)** | **Synthetic Demonstration Inputs** | Explicitly tagged `synthetic_demonstration` (`DEMO INPUT`) in UI, API, AI replies, and reports. |
| **Virtual Field Station (ESP32-S3)** | **Simulated Telemetry Prototype** | Deterministic simulator tagged `SIMULATED TELEMETRY`; **not** a physically constructed device (`iot_connected = false`, no pump/valve actuation). |
| **Field Water Savings & Agronomic Calibration** | **Not Yet Performed** | The `21.42%` reduction is a **modeled simulation result**, not field-measured water savings. Physical field trials and lab `ECe` calibration remain future work. |
| **Local Institutional Partnerships** | **Not Claimed** | No formal MOU or partnership with ADAFSA, ICBA, or local farms is claimed at this stage. |

---

## 9. Feasibility, Operations & Impact Plan

- **Intended Operators & Beneficiaries**: Al Dhafra / Liwa date palm farm owners, Arabic/English farm supervisors (including older growers via `Charon` spoken summaries), and agricultural extension engineers.
- **Current Demo Hosting (`$0 / month`)**: Render Hobby free tier (`0.1 CPU / 512 MB RAM`, 15-minute inactivity spin-down with ~30–60s cold start, ephemeral `/tmp` SQLite) + Google AI Studio free quota.
- **Proposed Production Software Pilot (`$7–$25 USD / month`, `~26–92 AED / month`)**: Render **Starter (`$7/mo`, always-on `0.5 CPU / 512 MB RAM`)** or **Standard (`$25/mo`, always-on `1 CPU / 2 GB RAM`)**, plus persistent disk or managed PostgreSQL (`~$6+/mo`) and low metered Gemini API usage (with free deterministic offline fallback).
- **Proposed Phase 2 Single-Block Field Pilot (`~$130–$220 USD` / `~480–810 AED` estimated BOM)**: Read-only solar ESP32-S3 enclosure + inline pipe `ECw`/flow sensors + multi-depth soil probes ([`docs/iot_hardware_architecture.md`](docs/iot_hardware_architecture.md)), paired with **mandatory site-specific laboratory saturated-paste `ECe` calibration** and a controlled 1-season agronomic comparison against a fixed-schedule control block.
- **Ongoing Maintenance**: Cloud hosting (`$7–$25/mo`), periodic sensor cleaning/recalibration in saline desert soils, and annual agronomic parameter review.

---

## 10. Verification & Attribution

- **Automated QA Release Gate (Previously Recorded on `b275c26`, `python scripts/run_qa_audit.py`)**: **`234 / 234 passed`** (`191` Pytest unit/scientific/numerical/SQLite WAL/security/voice/VFS tests + `43` Chromium/Firefox/WebKit Playwright E2E/WCAG/performance/PWA/landing/usability/judge-UX tests; `0` failures, `0px` horizontal overflow across all 18 desktop/tablet/mobile EN & AR matrix cells). *Not re-executed during the 19 December independent live acceptance check below.*
- **Independent Live Staging Acceptance (Prior to Promotion)**: Live staging commit `5bcb75c` (`dev/v0.8.4-judge-ux`) passed independent verification against the live staging deployment (confirming `/api/v1/health`, landing & `/app`, Home 1-click 2025 comparison above Virtual Field Station, `4,380` / `2,690` / `3,441.8 m³` with `21.42%` modeled reduction and `13/22`, `0/365`, `0/0` nominal water/salt failure days, Arabic RTL `0px` overflow, savings context notes, high-salinity warnings, and simulated sensor failure/recovery).
- **Independent Live Production Acceptance (`19 Dec 2026`, Distinct from `234 / 234` Automated Suite)**: Targeted remote Chromium checks on live production `v0.8.4` ([`docs/external_user_evidence_and_independent_validation.md`](docs/external_user_evidence_and_independent_validation.md)) passed controlled input-recalculation propagation (`ET₀` `6 → 3 mm/day`, baseline `8,000 → 6,000 L/day`, crop demand `127 → 64 L/palm/day`, modeled alternative `7,462 → 3,731 L/day` across Home, Simulation, Advanced Analytics, and clipboard report), 2025 historical benchmark (`4,380` / `2,690` / `3,441.8 m³/yr`, `21.42%` modeled reduction), Virtual Field Station sensor failure/stale-data withholding (`5,400 s > 3,600 s`) & recovery, high-salinity AI guidance withholding, Arabic RTL `0 px` desktop overflow, and clipboard briefing verification, recommending keeping `v0.8.4` frozen.
- **Release Tag & Commits**: Software runtime release tag **`v0.8.4`** remains frozen at commit **`b275c26`** on `main` (rollback checkpoints preserved at `rollback/v0.8.3-297e79e`, `rollback/v0.8.2-4f0b5c2`, `rollback/v0.8.1-ae5c826`, `v0.8.0`, and `rollback/v0.7.1-e7db926`).
- **Disclosed Limitations**: All automated browser checks ran under headless browser emulation (`physical_device_tested = false`); physical Android/iOS hardware testing and empirical farm-block validation remain next-phase work. One professional respondent in the 19 December 2026 anonymous survey reported that irrigation calculations appeared unchanged after editing farm inputs; while the controlled live retest after explicitly clicking **Update live calculations** did not reproduce a calculation defect, the original feedback is preserved and classified as a **potential usability concern requiring further investigation** — not a confirmed bug and not a completed fix ([`docs/external_user_evidence_and_independent_validation.md`](docs/external_user_evidence_and_independent_validation.md)).
- **External Material & AI Assistance Attribution**: Weather data uses Open-Meteo / ERA5 (`CC BY 4.0`). The animated landing page (`backend/app/static/landing/`) was built with ChatGPT assistance using HTML, CSS, JavaScript Canvas, and generated illustrative assets (`palms.jpg`, `drip.jpg`), reviewed and integrated by Team AzX with preserved commit history.

---

## 11. Tatweer Judging Rubric Evidence Map (100 Points Total)

| Official Tatweer Criterion & Weight | Direct Supporting Evidence in Repository & Live MVP |
| :--- | :--- |
| **1. Working MVP — `30` points** | Live HTTPS FastAPI Responsive PWA ([`https://oasisguard-ai-demo.onrender.com/`](https://oasisguard-ai-demo.onrender.com/)), animated `/` landing page + 6-view `/app` dashboard, 1-click Home → 2025 comparison, deterministic `FAO-56`/`FAO-29` engine ([`src/oasisguard/`](src/oasisguard/)), SQLite WAL persistence, `Charon` single-button bilingual audio, ESP32 Virtual Field Station fault-tolerance, CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)), and **`234 / 234` passing automated tests** ([`TEST_REPORT.md`](TEST_REPORT.md)). |
| **2. Problem and Fit — `20` points** | Directly targets Al Dhafra / Liwa date palm water–salinity risk (`4,380` fixed vs. `2,690 m³/yr` crop-only failing `365/365` salt days vs. `3,441.8 m³/yr` uncertainty-aware with `0` nominal failures on 2025 Liwa ERA5 weather), backed by the 15-page [`OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf), 11-page [`OasisGuard_AI_Numerical_Verification_Report.pdf`](researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf), and native Arabic RTL (`العربية`) accessibility. |
| **3. Evidence from Real Users — `20` points** | Five documented qualitative external sessions (`U01`–`U05` in [`docs/usability_results_template.md`](docs/usability_results_template.md)) driving shipped improvements (`U01`–`U02` plain-language/water-breakdown fixes, `U03` seasonal `ET₀` presets + cost screening + WhatsApp/SMS copy, `U04` sequential stage loading + two-tier validation with `EN ↔ AR` draft retention, `U05` single state-aware audio button), plus the separate 19 Dec 2026 anonymous external survey & independent live validation report ([`docs/external_user_evidence_and_independent_validation.md`](docs/external_user_evidence_and_independent_validation.md) · [`docs/external_user_survey_results.md`](docs/external_user_survey_results.md): `9` received, `1` excluded, `8` retained — not double-counted with `U01`–`U05`, `4.75/5` mean ease of use, controlled live retest PASS on reported input-update concern while preserving discoverability feedback and convenience-sample limitations). |
| **4. Novelty — `15` points** | Grounded technical combination (not merely an AI chatbot) uniting monotone-bisection target salinity inversion ([`invert_steady_state_ece()`](src/oasisguard/agronomy/leaching.py#L123)), CRN Monte Carlo screening ([`run_monte_carlo_uncertainty()`](src/oasisguard/decision/uncertainty.py#L258)), counterfactual Measurement Intelligence ([`run_measurement_intelligence()`](src/oasisguard/decision/measurement_intelligence.py#L186)), strict `EC_bulk ≠ lab ECe` isolation, and fail-safe stale-telemetry withholding — compared honestly against CROPWAT, AquaCrop, CropX, and ICBA (Section 6). |
| **5. Feasibility and Impact — `15` points** | Clear operator/beneficiary model (growers, older Arabic-speaking supervisors, extension engineers), zero-hardware-cost `$0` demo entry → `$7–$25/mo` always-on Render pilot → `~$130–$220` Phase 2 read-only solar ESP32-S3 BOM with mandatory lab `ECe` calibration (Section 9), `21.42%` modeled reduction clearly distinguished from measured field savings (Sections 5 & 8), and 1080p walkthrough film ([`https://youtu.be/G0EWEUMcWp0`](https://youtu.be/G0EWEUMcWp0)). |
