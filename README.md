# OasisGuard AI (`v0.8.1`)

**Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra**  
*Tatweer Hackathon 2026 (Edition 2) — Environment Track*

> **Advisory Decision-Support Only**: OasisGuard AI does not perform autonomous pump or valve actuation, does not deploy trained ML forecasts (`predictions_served = false`), does not connect to physical farm hardware (`iot_connected = false`), and does not claim empirically verified field water savings. All irrigation and salinity outputs are modeled screening estimates requiring specialist confirmation before field changes.

---

## Quick Submission Links

| Resource | Link | Details |
| :--- | :--- | :--- |
| **Live Production MVP** | **[https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)** | Deployed FastAPI Responsive PWA (English LTR & Arabic RTL, Desktop & Mobile, Cloud Voice) |
| **Final Demonstration Video (`1080p`)** | **[Watch on YouTube](https://youtu.be/G0EWEUMcWp0)** · [GitHub Release `v0.8.1`](https://github.com/AzXGroups/Oasisguard_AI/releases/tag/v0.8.1) | `3m 46s` genuine live production footage (Desktop + Mobile AR RTL, Charon narration, synced subtitles) |
| **Demo Transcript, Subtitles & Verification** | [`docs/demo/OasisGuard_Final_Narration_Transcript.md`](docs/demo/OasisGuard_Final_Narration_Transcript.md) · [`OasisGuard_Final_Subtitles.srt`](docs/demo/OasisGuard_Final_Subtitles.srt) · [`VERIFICATION_SUMMARY.md`](docs/demo/VERIFICATION_SUMMARY.md) | Timestamped narration, 36-cue SRT, and `ffprobe` / listening verification summary |
| **Scientific Methodology & Dossier (PDF)** | [`SCIENTIFIC_VALIDATION.md`](SCIENTIFIC_VALIDATION.md) · [`OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) | FAO-56 / FAO-29 equations, Monte Carlo assumptions, 26 peer-reviewed references, and limitations |
| **Numerical Verification Report (PDF)** | [`OasisGuard_AI_Numerical_Verification_Report.pdf`](researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf) | Independent equation-by-equation numerical verification against `FAO-56`, `FAO-29`, and golden cases |
| **Automated QA & Test Evidence** | [`TEST_REPORT.md`](TEST_REPORT.md) | **222 / 222 automated tests passing** (`184` Pytest + `38` 3-browser Playwright E2E/WCAG/PWA/VFS) |
| **Usability Testing Evidence & Template** | [`docs/usability_results_template.md`](docs/usability_results_template.md) · [`docs/USABILITY_TESTING_TEMPLATE.md`](docs/USABILITY_TESTING_TEMPLATE.md) | 3 genuine qualitative external reviews (`U01`, `U02` engineering backgrounds; `U03` practical farming experience — recorded for future roadmap) + blank template |
| **Virtual Hardware Integration Concept** | [`docs/iot_hardware_architecture.md`](docs/iot_hardware_architecture.md) | Deterministic ESP32 simulation prototype architecture (not physically constructed; no valve actuation) |
| **Release History** | [`CHANGELOG.md`](CHANGELOG.md) | Full changelog from `v0.1` through `v0.8.0` (`992079a`, preserved rollback tag) and `v0.8.1` |

### Demonstration Preview

[![OasisGuard AI Final Demonstration Video Thumbnail](docs/demo/OasisGuard_Final_Demo_Thumbnail.png)](https://youtu.be/G0EWEUMcWp0)

---

## Project Overview

Date palm (*Phoenix dactylifera* L.) cultivation in Liwa and Al Dhafra relies on brackish-to-saline groundwater under hyper-arid evaporative demand. Cutting irrigation strictly to match weather-driven crop demand (`ETc`) without accounting for root-zone salt accumulation risks osmotic crop stress and secondary soil salinization, whereas fixed daily schedules can over-extract scarce groundwater.

**OasisGuard AI** is a **software-first, human-in-the-loop decision-support platform** designed to help growers and agricultural specialists evaluate the **water–salinity trade-off** transparently:

> **Core Research Question**: *Can a transparent, low-cost application combine water-demand estimates, salinity physics, and uncertainty analysis to give growers more useful irrigation decisions than a fixed daily schedule, without increasing modeled salt risk?*

---

## Live Multi-Device Responsive Showcase & Feature Walkthrough

All screenshots below were captured directly from the live deployed **OasisGuard AI** application ([https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)).

### Mobile · Tablet · Laptop Responsive Viewports

![OasisGuard AI Multi-Device Showcase — Mobile, Tablet, and Laptop](researches/docs/demo_screenshots/device_trio_showcase.png)

| Form Factor | Tested Viewport | Adaptive Layout Behavior | Raw Capture |
| :--- | :--- | :--- | :--- |
| **Mobile Phone (Left)** | `390 × 844` | Compact top bar (`EN \| العربية`), single-column stacked KPI cards (`127 L/palm/day`, `8,000 L/day`), prominent safety banner, and thumb-friendly bottom navigation dock (`Home`, `My Farm`, `Sim`, `AI`, `Reports`, `Analytics`). | [`mobile_home_en.png`](researches/docs/demo_screenshots/mobile_home_en.png) |
| **Tablet (Center)** | `768 × 1024` | Balanced 2-column touch metric grid, full advisory & next-measurement guidance cards (`Drip Application Efficiency & Uniformity`), oasis visual card, and bottom navigation bar. | [`tablet_home_en.png`](researches/docs/demo_screenshots/tablet_home_en.png) |
| **Laptop / Desktop (Right)** | `1440 × 900` | Full left navigation rail (`FastAPI connected`) paired with a dual-pane workspace combining live farm KPIs on the left and interactive irrigation simulation + inline Copilot prompt on the right. | [`laptop_home_en.png`](researches/docs/demo_screenshots/laptop_home_en.png) |

### Verified Live Feature Demo Walkthrough

| Demo Test 1 — High-Salinity Safety Lockout | Demo Test 2 — FAO-29 Water–Salinity Frontier |
| :---: | :---: |
| [![High Salinity Demo Test](researches/docs/demo_screenshots/demo_high_salinity.png)](researches/docs/demo_screenshots/demo_high_salinity.png) | [![FAO-29 Frontier Analytics Demo Test](researches/docs/demo_screenshots/demo_analytics_frontier.png)](researches/docs/demo_screenshots/demo_analytics_frontier.png) |
| Switching to **`Demo farm · High salinity`** elevates the status badge to **`High modeled risk`** and triggers the non-overridable safety lockout (*"High modeled salt risk — do not reduce irrigation"*), withholding water-reduction advice until lab soil `ECe` and specialist review are completed. | **`Advanced Analytics`** renders the FAO-29 `40-30-20-10` root-zone salinity frontier against `ECe_t = 4.0 dS/m` and `ECe_90 = 6.8 dS/m`, comparing `S0` (`8,000 L/day`, `ECe_ss = 3.27 dS/m`), `S1` (`6,352.9 L/day`, `0%` LF), `S2` (`6,611.2 L/day`, `9.67 dS/m`), and `S2_target` (`7,461.7 L/day`, `14.9%` LF, `4.0 dS/m`). |
| **Demo Test 3 — Interactive Farm Simulation & Root-Zone Profile** | **Demo Test 4 — ESP32 Virtual Field Station (`SIMULATED TELEMETRY`)** |
| [![Interactive Farm Simulation Demo](researches/docs/demo_screenshots/demo_farm_simulation.png)](researches/docs/demo_screenshots/demo_farm_simulation.png) | [![ESP32 Virtual Field Station Demo](researches/docs/demo_screenshots/demo_virtual_field_station.png)](researches/docs/demo_screenshots/demo_virtual_field_station.png) |
| **`Simulation`** compares `Current Watering (Baseline S0)` against the `Robust Modeled Alternative (Frontier LF=28%, 8,842.9 L/day, 86.8% assumed satisfaction)` across 4 conceptual `40-30-20-10` root-zone depth quarters with explicit non-transient steady-state disclosure. | **`Virtual Field Station`** steps deterministic ESP32-S3 telemetry into FastAPI (`ECw → Engine: 2.45 dS/m`, `Applied → Engine: 7,845 L/day`, `Bulk EC as Lab ECe: No (Blocked)`, `Status: feasible_requires_review`) while preserving stale-telemetry snapshots across `EN ↔ AR` switches. |
| **Demo Test 5 — Grounded AI Assistant (`Gemini 2.5 Flash`)** | **Demo Test 6 — Full Arabic RTL Localization (`العربية`)** |
| [![AI Assistant Demo Test](researches/docs/demo_screenshots/demo_ai_assistant.png)](researches/docs/demo_screenshots/demo_ai_assistant.png) | [![Arabic RTL Demo Test](researches/docs/demo_screenshots/demo_arabic_rtl.png)](researches/docs/demo_screenshots/demo_arabic_rtl.png) |
| Querying *"What is the current farm water demand and salinity risk?"* in **`Practical Guidance`** mode (`AI Online`) returns deterministic engine-grounded figures (`8,000 L/day` baseline, `6,352.9 L/day` / `127.1 L/palm` crop-only demand, `ECw = 2.5 dS/m`, `ECe_ss = 3.3 dS/m`) with laboratory verification caveats. | Toggling **`العربية`** switches the entire application into native `dir="rtl"` layout with a right-anchored navigation rail (`الرئيسية`, `مزرعتي`, `المحاكاة`, `المساعد الذكي`, `التقارير`, `التحليلات المتقدمة`), localized safety warnings (`7,462 لتر/يوم`), and `Charon` Arabic cloud voice support. |

---

## Implemented Platform (`v0.8.0` / `v0.8.1`)

Built on a **FastAPI + SQLite** backend serving a responsive **Progressive Web App (PWA)** in **English (LTR)** and **Arabic (RTL)** across mobile (`390×844`), tablet, desktop, 4K, and 5K displays (legacy Streamlit interface retained in `app.py`):

1. **Farmer-Friendly & Scientific Views (6 Synchronized Pages)**:
   - **Home**, **My Farm**, **Simulation**, **AI Assistant**, **Reports**, and **Advanced Analytics**, backed by one authoritative active analysis snapshot (`state.activeSnapshot`) so every screen, assistant reply, spoken summary, and exported report stays strictly consistent.
2. **Deterministic FAO-56 / FAO-29 Engine & Monte Carlo Uncertainty (`src/oasisguard/decision/`)**:
   - Computes `ETc = Kc × ET₀` (per farm & per palm) using live Open-Meteo `ET₀` (CC BY 4.0) with bundled disk cache and offline Hargreaves–Samani fallback.
   - Enforces strict separation between irrigation-water `ECw`, laboratory saturated-paste `ECe`, and raw bulk soil sensor `EC_bulk`, with 25 °C temperature correction (`EC25`).
   - Evaluates the full `LF = 0.05..0.45` water–salinity frontier alongside `S0` (baseline), `S1` (crop-only), `S2` (reference leaching), and `S2_target` (exact numerical inversion), plus reproducible vectorized Monte Carlo uncertainty (`p05–p95` bands, explicitly disclosed `field_calibrated: False`), Phase C counterfactual measurement-sensitivity ranking, and strict specialist-review gating.
3. **365-Day Historical Al Dhafra Simulation (`2025` Liwa ERA5 Weather)**:
   - Compares Fixed Baseline (`S0`), Crop-Only (`S1`), and Uncertainty-Aware (`Phase B`) policies across 365 consecutive days (`2025-01-01` to `2025-12-31`) of Liwa Oasis ERA5 weather (`CC BY 4.0`).
   - In the synthetic **Excess Irrigation** scenario, modeled annual irrigation decreases from **`4,380` to `3,441.8 m³/year`** (Uncertainty-Aware `Phase B` vs. Fixed Baseline `S0`), representing a **`21.42%` modeled reduction** with `0` nominal water or salinity constraint failures in simulation *(modeled screening potential under synthetic 2025 weather — **not** empirically measured field water savings)*.
4. **Virtual Field Station — Simulated ESP32 Integration Prototype**:
   - Interactive deterministic ESP32-style telemetry simulator inside **Simulation** (`backend/app/domain/virtual_station.py`, `/api/v1/iot/virtual-station/*`) covering **Normal Conditions**, **Excess Irrigation**, **High Salinity**, and **Sensor Failure** with Start, Pause, Step, and Reset controls.
   - Feeds ONLY valid, non-stale simulated irrigation-water `ECw` (`EC25`) and delivered volume (`L/day`) into the existing FastAPI analysis pipeline tagged **`SIMULATED TELEMETRY`**, never treats bulk soil EC as laboratory `ECe`, preserves the last valid analysis labeled **`Last valid analysis — outdated telemetry`** on sensor failure, and withholds current irrigation recommendations across Home, AI Assistant, voice summaries, and exported reports until valid measurements are restored.
   - **Honesty Disclosure**: Simulated hardware integration prototype only — not a physically constructed or field-validated device, with zero pump/valve actuation.
5. **Bilingual AI Assistant & Cloud Voice Accessibility (`Charon`)**:
   - Grounded Google Gemini assistant (`gemini-2.5-flash` with bounded failover to `gemini-3.1-flash-lite` and deterministic offline fallback) supporting **Practical Guidance** and **Scientific Analysis** modes in English and Arabic.
   - Verified Gemini Cloud TTS (`Charon`, `gemini-3.8-flash-lite-tts` with `gemini-3.1-flash-tts-preview` failover and strict Arabic browser-fallback guard) sending minimal text-only transcripts with zero prompt bleed and context-aware mathematical symbol expansion (preventing ordinary `"In"` prepositions from expanding while preserving formulas such as `Ig = In / Ea`).
6. **Traceable Reports & Cloud Security**:
   - Exports SHA-256 hash-stamped HTML, Markdown, JSON, and CSV reports embedding provenance and stale-telemetry warnings when applicable.
   - Hardened Linux Docker / Render deployment (`render.yaml`, `render.staging.yaml`) with `HttpOnly; Secure` session cookies, CSRF tokens, cross-session farm isolation, per-client rate limiting, and `Cache-Control: no-store` on `/api/*`.

---

## Quick Start (Local Development)

1. Optional: copy [`.env.example`](.env.example) to `.env` or `backend/.env` (gitignored) and add `OASISGUARD_GEMINI_API_KEY` for live Gemini Copilot/TTS. Without a key, the platform runs cleanly in deterministic offline mode.
2. Run the FastAPI PWA locally:
```powershell
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
- **Responsive PWA**: `http://127.0.0.1:8000/`
- **FastAPI OpenAPI Docs**: `http://127.0.0.1:8000/docs`

### Cloud Deployment (Linux / Render / Docker)
See [`DEPLOYMENT.md`](DEPLOYMENT.md) for deployment instructions using [`Dockerfile`](Dockerfile), [`render.yaml`](render.yaml), [`render.staging.yaml`](render.staging.yaml), or [`docker-compose.yml`](docker-compose.yml).

### Automated Quality Assurance Gate (**`222 / 222` Passing**)
```powershell
python scripts/run_qa_audit.py
```
Runs **`184` Pytest unit/scientific/API/security/voice/VFS tests** plus **`38` cross-browser Playwright E2E/WCAG/performance/PWA/VFS tests** across Chromium, Firefox, and WebKit (`0` failures). See [`TEST_REPORT.md`](TEST_REPORT.md) for the full checkpoint history and measured matrices.

---

## Changes Since Milestone 3 (`v0.7.1` → `v0.8.1`)

Milestone 3 (`v0.7.1`, preserved at tag `rollback/v0.7.1-e7db926`) delivered the initial Streamlit decision-support prototype and `102`-test suite. Since Milestone 3, the platform underwent full production hardening and consolidation into `v0.8.1`:

- **FastAPI + Responsive PWA Architecture**: Replaced the single-page Streamlit interface as the primary entrypoint with a decoupled FastAPI + SQLite backend serving a mobile/tablet/desktop/4K/5K Progressive Web App in English (LTR) and Arabic (RTL), plus versioned asset caching (`?release=`) and session/CSRF/rate-limit security hardening.
- **Authoritative Analysis Snapshot & Numeric Validation**: Unified all 6 views, AI Assistant replies, voice briefings, and SHA-256-stamped report exports under one authoritative `state.activeSnapshot` and fixed UI numeric `step` validation against backend Pydantic schemas (`area=1000`, `ET0=3.77`, custom irrigation inputs).
- **ESP32 Virtual Field Station (`SIMULATED TELEMETRY`)**: Added an interactive deterministic hardware-integration prototype inside **Simulation** with Normal, Excess Irrigation, High Salinity, and Sensor Failure scenarios, strict bulk-EC vs. lab-`ECe` isolation, stale-telemetry labeling (`"Last valid analysis — outdated telemetry"`), recommendation withholding, and `EN ↔ AR` snapshot preservation.
- **Bilingual Grounded AI & `Charon` Cloud Voice Hardening**: Added bounded `gemini-2.5-flash` → `gemini-3.1-flash-lite` failover, deterministic offline fallback, clean transcript-only Gemini Cloud TTS (`Charon`/`Aoede`/`Sulafat`) eliminating prompt-bleed, context-aware mathematical symbol expansion (preventing ordinary `"In"` prepositions from expanding), and strict Arabic non-English voice blocking.
- **Expanded Verification & Usability Consolidation**: Grew the automated QA release gate from `102` tests to **`222 / 222` passing tests** (`184` Pytest + `38` 3-browser Playwright E2E/WCAG/PWA/VFS) and incorporated qualitative external usability feedback (`U01`–`U03`).

---

## Comparison with Existing Irrigation & Salinity Tools

Rather than claiming uniqueness over established agronomic software or commercial IoT platforms, OasisGuard AI occupies a distinct **lightweight, bilingual screening and uncertainty-disclosure niche**:

| System | Primary Scope & Official Basis | Key Strengths | How OasisGuard AI Differs (Complementary Niche) |
| :--- | :--- | :--- | :--- |
| **[FAO CROPWAT 8.0](https://www.fao.org/land-water/databases-and-software/cropwat/en/)** | Desktop Windows program using `FAO-56` crop water & irrigation scheduling | Globally established reference tool; pairs with `CLIMWAT` (>5,000 stations) for multi-crop scheme scheduling | CROPWAT is a desktop technical tool without Arabic RTL mobile PWA UX, Monte Carlo uncertainty bands, or explicit bulk-EC vs. lab-`ECe` sensor guards. |
| **[FAO AquaCrop](https://www.fao.org/aquacrop/en/)** | Dynamic daily canopy-cover & crop-water productivity model | Simulates biomass/yield response under water-limiting deficit irrigation | AquaCrop requires detailed crop/soil parameterization for dynamic simulation; OasisGuard uses steady-state `FAO-29`/`FAO-56` screening for rapid grower/specialist trade-off exploration (while disclosing steady-state limits). |
| **[CropX](https://cropx.com/)** | Commercial digital agronomy platform + proprietary multi-depth soil sensors | Real-time wireless VWC/temp/EC telemetry, satellite imagery, ML-driven `ETa` & farm management | CropX is a paid proprietary hardware/SaaS ecosystem; OasisGuard is open, software-first, vendor-neutral, and enforces explicit specialist-review lockouts when uncalibrated `EC_bulk` or high salinity is present. |
| **[ICBA Palm Smart Management](https://www.biosaline.org/)** | Research-backed date palm IoT, drone/GIS/AI & salinity program (UAE) | Empirically validated UAE date palm trials (e.g., 35–50% safe reduction potential in UAE studies, 5–15 dS/m genotype trials, pest surveillance) | ICBA operates institutional field research and multi-module farm deployments; OasisGuard translates published `FAO`/`ICBA`-cited equations into a zero-install bilingual PWA prototype with an explicit simulated ESP32 bridge for small-to-medium farms. |

---

## External Usability Reviews (`U01`–`U03`)

Three qualitative external usability reviews are documented in [`docs/usability_results_template.md`](docs/usability_results_template.md) (qualitative usability evidence only — not scientific field validation or measured water savings):

- **`U01` & `U02` (15 Dec 2026 — Environmental Engineer & Engineering Student)**: Highlighted initial terminology density and unit ambiguity (`mm/day` vs. `L/palm/day` vs. `L/day`). **Implemented in `v0.8.0`/`v0.8.1`**: plain-language labels, explicit per-palm + whole-farm figures, prominent safety banners, and interactive explanation tooltips in English and Arabic.
- **`U03` (18 Dec 2026 — Reviewer with Practical Farming Experience)**: Found the bilingual UI visually clear, appreciated per-palm explanations, drip/soil check recommendations before reducing water, and `Charon` voice support for older farmers, while questioning whether synthetic demo volumes reflect summer/saline groundwater reality (reinforcing field calibration). **Recorded for future roadmap (no implementation claimed)**: simplified seasonal controls, water/electricity cost estimates, SMS alerts, multi-plot management, easier simulation onboarding, and affordable physical sensors.

---

## Feasibility, Operations & Cost Plan

- **Intended Operators & Beneficiaries**: Designed for **Al Dhafra / Liwa date palm growers** (mobile-first Arabic/English PWA with voice briefings) and **agricultural extension officers / agronomists** (Advanced Analytics frontier, Monte Carlo `p05–p95` bands, and SHA-256-stamped reports).
- **Free-Tier Hosting Limitations (Current Demo)**: Running on Render's free Hobby web service (`$0/mo`, `0.1 CPU`, `512 MB RAM`, `5 GB` outbound bandwidth) introduces **15-minute inactivity spin-downs (~30–60s cold starts)** and ephemeral local storage, while Google AI Studio Free Tier enforces strict per-minute/daily Gemini Copilot & TTS quotas.
- **Proposed Paid Hosting Option (Small Production Pilot)**: Moving to Render **Starter (`$7/mo`, always-on `0.5 CPU / 512 MB RAM`)** or **Standard (`$25/mo`, always-on `1 CPU / 2 GB RAM`)** eliminates cold starts; adding a managed PostgreSQL instance (`~$6+/mo`) or persistent disk supports multi-farm history at scale.
- **Sensor Pilot & Calibration Requirements**: Transitioning from the Virtual Field Station (`iot_connected = false`) to a physical single-plot pilot requires an **ESP32-S3 node, solar/LiFePO4 power, IP65 enclosure, inline pipe `ECw`/flow sensors, and multi-depth soil moisture/temperature/`EC_bulk` probes**, paired with **site-specific laboratory saturated-paste `ECe` calibration** (required by Guardrail `G1` before any `EC_bulk` mapping) and controlled field trials.
- **Ongoing Maintenance**: Indicative recurring items include cloud hosting (`$7–$25/mo`), metered Gemini API usage beyond free quotas if scaled, periodic probe cleaning/recalibration under saline/sandy conditions, and annual agronomic parameter review.

---

## Scientific Research & Master Execution Plan (`researches/`)

All peer-reviewed scientific verification (23 academic & institutional sources with verified DOIs/ISBNs), equation specifications (`EQ-01`–`EQ-10`), reproducible figures, typeset research PDFs, and the v3.0.1 multi-agent execution plan are organized under [`researches/`](researches/):

| Deliverable | Path | Description |
| :--- | :--- | :--- |
| **Section Overview & Key Points** | [`researches/README.md`](researches/README.md) | Validated summary of scientific findings, model equations, safety guards, and build instructions |
| **Multi-Agent Master Plan (v3.0.1)** | [`researches/spec/agent/plan.md`](researches/spec/agent/plan.md) | Architecture, guardrails (`G1`–`G7`), Pydantic contracts, `thresholds.yaml` seed table, and TDD golden cases |
| **Scientific Research Dossier (Final PDF)** | [`researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) | Finalized 15-page `v0.8.1` scientific & empirical verification dossier with embedded figures and scenario reconciliation |
| **Numerical Verification Report (PDF)** | [`researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf) | Independent equation-by-equation numerical verification report (`FAO-56`, `FAO-29`, golden cases) |
| **Multi-Device Live Demo Showcase** | [`researches/docs/demo_screenshots/`](researches/docs/demo_screenshots/) | Mobile · Tablet · Laptop hardware composite (`device_trio_showcase.png`) + live feature captures |
| **Scientific Research Dossier (MD)** | [`researches/docs/scientific_research.md`](researches/docs/scientific_research.md) | Full Markdown source with 23 verified citations (FAO-29/56/57/61, IWMI, ICBA, *Agric. Water Manage.*, *WRR*, *SSSAJ*) |
| **Figure 1 — Salinity Physics** | [`researches/docs/figures/fig1_salinity_physics.png`](researches/docs/figures/fig1_salinity_physics.png) | Exact FAO-29 5-point concentration factor, Maas–Hoffman date palm tolerance curve, and `EC25` temperature factor |
| **Figure 2 — Trade-Off Frontier** | [`researches/docs/figures/fig2_tradeoff_frontier.png`](researches/docs/figures/fig2_tradeoff_frontier.png) | Water–salinity frontier (`6 dS/m` golden case) and steady-state feasibility curves across `2.7–15.0 dS/m` groundwater |

![Water-Salinity Trade-Off Frontier](researches/docs/figures/fig2_tradeoff_frontier.png)

---

## Repository Structure

```text
Oasisguard_AI/
├── README.md                                               # Unified submission overview, links & architecture
├── backend/                                                # FastAPI + SQLite backend, Responsive PWA, Copilot, TTS, Virtual Field Station & API tests
├── src/oasisguard/                                         # Deterministic FAO-56/29 engine, Monte Carlo, historical sim, voice expansion, i18n & reports
├── config/thresholds.yaml                                  # Cited agronomic parameter & threshold registry
├── data/                                                   # Bundled offline weather cache & 2025 Liwa ERA5 historical weather archive
├── tests/                                                  # Core scientific, frontier, voice/TTS, Virtual Field Station & 3-browser Playwright E2E suites
├── scripts/                                                # QA audit runner, staging smoke suite, cloud startup & TTS verification scripts
├── Dockerfile · docker-compose.yml · render.yaml           # Production & isolated staging container/Render blueprints
├── SCIENTIFIC_VALIDATION.md · TEST_REPORT.md               # Scientific validation report & versioned QA checkpoint report
├── DEPLOYMENT.md · DEMO_GUIDE.md · CHANGELOG.md            # Deployment, demo workflow & full release history
├── docs/                                                   # Demo transcript/SRT/thumbnail/verification, usability evidence & template, hardware architecture, screenshots
└── researches/                                             # Scientific research dossiers (PDF/MD), verification report, figures & master plan
```

---

## Scientific Integrity & Attribution Notes

- **Decision Aid, Not Prescription**: Example parameters and screening equations (`FAO-29` / `FAO-56`) are decision-support estimates, never autonomous agronomic prescriptions or claims of verified field water savings.
- **Usability vs. Field Validation**: Qualitative feedback from three external reviewers ([`docs/usability_results_template.md`](docs/usability_results_template.md): `U01` and `U02` from engineering backgrounds whose UI clarity improvements were implemented, plus `U03` with practical farming experience whose suggestions are recorded for future development with no implementation claimed) informs usability and roadmap priorities; empirical field agronomic calibration and physical sensor deployment remain planned future work.
- **Data Licensing**: Weather integration uses Open-Meteo Forecast / ERA5 Reanalysis APIs (`et0_fao_evapotranspiration`, **CC BY 4.0** attribution).
