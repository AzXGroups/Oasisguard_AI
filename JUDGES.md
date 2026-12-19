# OasisGuard AI (`v0.8.3`) — Official Judges' Guide & Evidence Hub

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
| **Public GitHub Repository** | **[https://github.com/AzXGroups/Oasisguard_AI](https://github.com/AzXGroups/Oasisguard_AI)** | Full source code, CI workflow, `233`-test suite, commit history, and release tags (`v0.8.0`–`v0.8.3`) |
| **Scientific Research Dossier (15-Page PDF)** | [`researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) | `FAO-56` / `FAO-29` equations (`EQ-01`–`EQ-12`), scenario reconciliation, 300-DPI figures, 26 verified references |
| **Numerical Verification Report (11-Page PDF)** | [`researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf) | Independent equation-by-equation numerical verification against `FAO-56`, `FAO-29`, and golden cases |
| **Automated QA & Usability Records** | [`TEST_REPORT.md`](TEST_REPORT.md) · [`docs/usability_results_template.md`](docs/usability_results_template.md) | `233 / 233` automated release gate + genuine qualitative external usability evidence (`U01`–`U05`) |

---

## 2. 60-Second Judge Walkthrough

*(Note: On Render's free tier, the first request after 15 minutes of inactivity may take ~20–40 seconds to wake the container.)*

1. **Normal Conditions (`Home` on `/app`)**:
   - Open **[https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)** and click **`Try OasisGuard`** (or open **`/app`** directly).
   - Confirm **`Demo farm · Normal conditions`** is selected: crop water need is `6,352.9 L/day` (`127.1 L/palm/day`), current baseline is `8,000 L/day`, and `ECw = 2.5 dS/m` yields modeled steady-state `ECe_ss = 3.27 dS/m`.
   - Click **`🔊 Listen to today's summary`** to test the single state-aware `Charon` audio button (`Idle` → `Preparing audio…` → `Stop audio` → `Idle`).
2. **Excess Irrigation & 365-Day Simulation (`Simulation`)**:
   - Switch the top farm selector to **`Demo farm · Excess irrigation`** (`12,000 L/day`, `ECw = 1.2 dS/m`).
   - Open **`Simulation`**, test the 1-click **Al Dhafra seasonal `ET₀` presets** (`Winter 4.05` → `Summer 9.35 mm/day`), and click **`Run full 2025 comparison`**.
   - Verify the 365-day Liwa ERA5 result: **`4,380 m³/year`** (Fixed Baseline `S0`) → **`3,441.8 m³/year`** (Uncertainty-Aware `Phase B`), a **`21.42%` modeled reduction** (`938.2 m³/year` modeled difference, `0` nominal water/salinity failures in simulation — *modeled potential, not measured field savings*).
3. **High Salinity Lockout (`Home` / `Advanced Analytics`)**:
   - Switch the top selector to **`Demo farm · High salinity`** (`ECw = 10.0 dS/m`).
   - Observe the red non-overridable safety banner (**"High modeled salt risk — do not reduce irrigation"**) withholding water-reduction advice pending lab `ECe` and specialist review.
4. **AI Assistant & Guardrails (`AI Assistant`)**:
   - Open **`AI Assistant`**, ask *"Can I reduce irrigation today?"* (in **Practical Guidance** or **Scientific Analysis** mode), and verify the reply cites the active deterministic engine snapshot and preserves safety caveats. Toggle **`العربية`** in the top bar to verify full native Arabic RTL layout.
5. **Virtual Field Station Sensor Failure & Recovery (`Simulation` → `AI Assistant`)**:
   - In **`Simulation`**, scroll to **Virtual Field Station (`SIMULATED TELEMETRY`)**, select **`Normal Conditions`**, and click **`Analyze Simulated Telemetry`** (`8,256 L/day`, `ECw ≈ 2.48 dS/m`; `Bulk EC as Lab ECe: No (Blocked)`).
   - Switch the Virtual Field Station scenario to **`Sensor Failure`** and click **`Step`**.
   - Verify the retained analysis is labeled **`Last valid analysis — outdated telemetry`** (Arabic: **`آخر تحليل صالح — بيانات استشعار قديمة`**) across **Simulation**, **Home**, **AI Assistant** (which withholds current irrigation guidance), and exported **Reports**. Switching back to **`Normal Conditions`** and clicking **`Analyze Simulated Telemetry`** restores current status.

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
  - **Excess Irrigation Scenario (`ECw = 1.2 dS/m`, `50` palms, `1,000 m²`, `12,000 L/day` fixed baseline)**: Fixed Baseline `S0` = **`4,380 m³/year`** vs. Uncertainty-Aware `Phase B` = **`3,441.8 m³/year`** → **`21.42%` modeled annual reduction** (`938.2 m³/year` modeled difference, `0` nominal water or salinity constraint failures in simulation).
  - **Brackish Reference Scenario (`ECw = 2.5 dS/m`)**: `3,744.4 m³/year` (`14.51%` modeled reduction vs. `4,380 m³/year` excess baseline), while crop-only (`S1`, `LF = 0`) fails **`365 / 365`** nominal salinity days.
  - **Seasonal Al Dhafra Presets**: Winter `4.05`, Spring `8.26`, Summer `9.35`, Autumn `6.10 mm/day` (derived from the verified 2025 Liwa archive).
- **Salinity & Evidence Guardrails**: Automatic water reductions are withheld whenever modeled salinity risk is high, subsurface drainage is unconfirmed, or laboratory `ECe` is missing/outdated. Bulk soil sensor `EC_bulk` is never treated as laboratory `ECe` (`Guardrail G1`).

---

## 6. Novelty (Grounded Technical Distinctions)

OasisGuard AI does **not** claim global uniqueness over established agronomic tools (FAO CROPWAT, FAO AquaCrop, CropX, or ICBA Palm Smart Management). Instead, it combines five specific decision-support safeguards in one open, zero-install bilingual PWA:

1. **Exact Monotone-Bisection Target-Salinity Inversion (`S2_target`) + `40-30-20-10` Frontier**: [`invert_steady_state_ece()`](src/oasisguard/agronomy/leaching.py#L123) and [`build_target_inversion_candidate()`](src/oasisguard/decision/scenarios.py#L12) solve for the exact leaching fraction meeting `ECe_t = 4.0 dS/m` across the full [`evaluate_tradeoff_frontier()`](src/oasisguard/decision/frontier.py#L39) curve, rather than relying only on coarse fixed-step tables or `LF = 0` schedules.
2. **Common-Random-Numbers (CRN) Monte Carlo Uncertainty + Counterfactual Measurement Intelligence**: [`run_monte_carlo_uncertainty()`](src/oasisguard/decision/uncertainty.py#L258) exposes both deterministic `Nominal ECe_ss` and `MC p05–p95` bands, while [`run_measurement_intelligence()`](src/oasisguard/decision/measurement_intelligence.py#L186) ranks which single missing field check (e.g., drip efficiency, well `ECw`, or lab `ECe`) most reduces decision uncertainty.
3. **Strict Sensor Physics Isolation (`ECw` ≠ Lab `ECe` ≠ `EC_bulk`) & Fault-Tolerant Stale-Telemetry Withholding**: Enforced in [`backend/app/domain/virtual_station.py`](backend/app/domain/virtual_station.py) and `state.activeSnapshot` in [`backend/app/static/app.js`](backend/app/static/app.js), ensuring sensor failures preserve `"Last valid analysis — outdated telemetry"` and withhold current recommendations across all 6 views, Copilot, voice, and exported reports.
4. **Deterministic-Engine-Grounded Bilingual AI & Clean `Charon` Cloud Voice**: [`backend/app/copilot.py`](backend/app/copilot.py) and [`backend/app/tts.py`](backend/app/tts.py) constrain LLM explanations to the active deterministic snapshot, strip prompt-bleed, expand mathematical `"In"` symbols only in genuine formula contexts, and provide a single state-aware playback button in English LTR and Arabic RTL.
5. **Zero-Hardware-Barrier Onboarding with Exploratory 4-Layer Transient Salt Preview**: [`simulate_transient_root_zone_salt_balance()`](src/oasisguard/decision/historical_simulation.py#L140) and [`fao56_date_palm_stage_kc()`](src/oasisguard/agronomy/crop_coefficients.py#L31) let growers and advisors start at `$0` hardware cost while transparently preparing for future calibrated ESP32-S3 telemetry.

---

## 7. Real-User Evidence (`U01`–`U05`)

Five genuine qualitative external usability reviews are documented in [`docs/usability_results_template.md`](docs/usability_results_template.md) *(numerical SUS/task-timing scores were not collected and are marked **Not collected**; these reviews provide qualitative usability evidence only, **not** scientific field validation)*:

| ID | Date & Reviewer Profile | Key Learning | Implemented in `v0.8.3` | Remaining Roadmap (Not Claimed) |
| :---: | :--- | :--- | :--- | :--- |
| **`U01`** | 15 Dec 2026 · Environmental engineer | Dense paragraphs slowed first-view comprehension. | Scannable bilingual bullet points on Home & salinity cards. | — |
| **`U02`** | 15 Dec 2026 · Engineering student | Daily water figures, low-risk specialist review, technical terms, and weather provenance needed plain explanations. | Added *"Why do the daily water numbers differ?"*, *"Why specialist review when risk is low?"*, Simple Terms Guide, and clear weather provenance. | — |
| **`U03`** | 18 Dec 2026 · Practical farming experience | Bilingual UI & voice praised (especially for older farmers); questioned synthetic summer/saline demo volumes (reinforcing field calibration); suggested seasonal presets, cost screening, SMS sharing, multi-plot & affordable sensors. | Added 1-click Al Dhafra seasonal `ET₀` presets, user-entered pumping energy/cost screening estimator, and 1-tap WhatsApp/SMS summary copy. | Multi-plot GIS management, automated carrier SMS push alerts, and physical sensor hardware remain future work. |
| **`U04`** | 19 Dec 2026 · External tester (anonymous) | Generic loading text hid active stage; form validation needed inline highlights, impossible vs. unusual-valid distinction, and input retention. | Added sequential actual-stage loading (`Connecting…` → `Validating…` → `Calculating…` → `Preparing…`), two-tier inline validation, and `EN ↔ AR` unsaved draft preservation. | — |
| **`U05`** | 19 Dec 2026 · External tester (anonymous) | Separate Listen / Pause / Stop buttons felt redundant and unclear. | Consolidated into one state-aware playback button (`Idle` → `Preparing audio…` → `Stop audio` → `Idle`) across Home, AI Assistant, and previews (EN & AR). | — |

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

- **Automated QA Release Gate (`python scripts/run_qa_audit.py`)**: **`233 / 233 passed`** (`191` Pytest unit/scientific/numerical/SQLite WAL/security/voice/VFS tests + `42` Chromium/Firefox/WebKit Playwright E2E/WCAG/performance/PWA/landing/usability tests; `0` failures, `0px` horizontal overflow across all 18 desktop/tablet/mobile EN & AR matrix cells).
- **Independent Live Staging Acceptance**: Live staging commit `d208bdd` was independently verified across core workflows with zero release-blocking defects prior to `main` promotion.
- **Release Tag & Commits**: Release tag **`v0.8.3`** (`db8b1f8` + this judges' guide commit on `main`; rollback checkpoints preserved at `rollback/v0.8.2-4f0b5c2`, `rollback/v0.8.1-ae5c826`, `v0.8.0`, and `rollback/v0.7.1-e7db926`).
- **Disclosed Limitations**: All automated browser checks ran under headless browser emulation (`physical_device_tested = false`); physical Android/iOS hardware testing and empirical farm-block validation remain next-phase work.
- **External Material & AI Assistance Attribution**: Weather data uses Open-Meteo / ERA5 (`CC BY 4.0`). The animated landing page (`backend/app/static/landing/`) was built with ChatGPT assistance using HTML, CSS, JavaScript Canvas, and generated illustrative assets (`palms.jpg`, `drip.jpg`), reviewed and integrated by Team AzX with preserved commit history.

---

## 11. Tatweer Judging Rubric Evidence Map

| Official Judging Category | Direct Supporting Evidence in Repository & Live MVP |
| :--- | :--- |
| **1. Problem Clarity & Local Environment Fit** | Al Dhafra water–salinity dilemma framed in [`README.md`](README.md), [`researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf), and 2025 Liwa ERA5 archive (`data/historical/`). |
| **2. Scientific Rigor & Validation** | Deterministic `FAO-56` / `FAO-29` engine ([`src/oasisguard/`](src/oasisguard/)), [`SCIENTIFIC_VALIDATION.md`](SCIENTIFIC_VALIDATION.md), 11-page [`OasisGuard_AI_Numerical_Verification_Report.pdf`](researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf), CRN Monte Carlo uncertainty, and strict `EC_bulk ≠ lab ECe` guardrails. |
| **3. Working MVP & Engineering Quality** | Live HTTPS FastAPI PWA ([`https://oasisguard-ai-demo.onrender.com/`](https://oasisguard-ai-demo.onrender.com/)), animated `/` landing + 6-view `/app`, SQLite WAL, `Charon` single-button audio, Virtual Field Station, CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)), and **`233 / 233`** QA gate ([`TEST_REPORT.md`](TEST_REPORT.md)). |
| **4. Usability, Accessibility & Real-User Learning** | Native English LTR & Arabic RTL (`العربية`), mobile/tablet/desktop/5K responsive layouts, Android PWA scroll fix, `Charon` voice, and documented `U01`–`U05` iterations ([`docs/usability_results_template.md`](docs/usability_results_template.md)). |
| **5. Novelty, Feasibility & Honest Impact** | Grounded comparison vs. CROPWAT / AquaCrop / CropX / ICBA (Section 6), `$0` demo → `$7–$25/mo` pilot → `~$130–$220` ESP32 BOM plan (Section 9), `21.42%` modeled reduction honestly distinguished from field savings (Sections 5 & 8), and 1080p demo film ([`https://youtu.be/G0EWEUMcWp0`](https://youtu.be/G0EWEUMcWp0)). |
