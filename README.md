# OasisGuard AI (`v0.8.1`)

**Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra**  
*Tatweer Hackathon 2026 (Edition 2) — Environment Track*

> **Advisory Decision-Support Only**: OasisGuard AI does not perform autonomous pump or valve actuation, does not deploy trained ML forecasts (`predictions_served = false`), does not connect to physical farm hardware (`iot_connected = false`), and does not claim empirically verified field water savings. All irrigation and salinity outputs are modeled screening estimates requiring specialist confirmation before field changes.

---

## Quick Submission Links

| Resource | Link | Details |
| :--- | :--- | :--- |
| **Live Production MVP** | **[https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)** | Deployed FastAPI Responsive PWA (English LTR & Arabic RTL, Desktop, Tablet & Mobile, Cloud Voice; Staging: [oasisguard-ai-staging.onrender.com](https://oasisguard-ai-staging.onrender.com/)) |
| **Final Demonstration Video (`1080p`)** | **[YouTube — Watch Live (`3m 46s`)](https://www.youtube.com/watch?v=G0EWEUMcWp0)** · **[GitHub Release `v0.8.1` MP4](https://github.com/AzXGroups/Oasisguard_AI/releases/tag/v0.8.1)** | Genuine `1080p` live production footage (Desktop + Mobile AR RTL, `Charon` cloud narration, synced subtitles) |
| **Demo Transcript, Subtitles & Verification** | [`docs/demo/OasisGuard_Final_Narration_Transcript.md`](docs/demo/OasisGuard_Final_Narration_Transcript.md) · [`OasisGuard_Final_Subtitles.srt`](docs/demo/OasisGuard_Final_Subtitles.srt) · [`VERIFICATION_SUMMARY.md`](docs/demo/VERIFICATION_SUMMARY.md) | Timestamped 9-scene narration, 36-cue SRT, and `ffprobe` / listening verification summary |
| **Scientific Methodology & Research PDF** | [`SCIENTIFIC_VALIDATION.md`](SCIENTIFIC_VALIDATION.md) · [`badr/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](badr/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) | 15-page typeset `v0.8.1` scientific & verification dossier (`EQ-01`–`EQ-12`, 26 verified references, 4 300-DPI figures, `14.51%` vs. `21.42%` scenario reconciliation) |
| **Automated QA & Test Evidence** | [`TEST_REPORT.md`](TEST_REPORT.md) | **Full `222 / 222` automated test gate passed on `9505f8c`** (`184` Pytest + `38` 3-browser Playwright), **followed by `7` targeted tests for production hotfix `2414738`**, + `19 / 19` live HTTPS staging checks |
| **Usability Testing Evidence & Template** | [`docs/usability_results_template.md`](docs/usability_results_template.md) · [`docs/USABILITY_TESTING_TEMPLATE.md`](docs/USABILITY_TESTING_TEMPLATE.md) | 3 genuine qualitative external reviews (`U01`, `U02` engineering backgrounds; `U03` practical user feedback from farming experience — **not** formal agronomic validation; roadmap items not claimed as implemented) + blank template |
| **Virtual Hardware Integration Concept** | [`docs/iot_hardware_architecture.md`](docs/iot_hardware_architecture.md) | Deterministic ESP32-S3 simulation prototype architecture (not physically constructed; no valve actuation) |
| **Release History** | [`CHANGELOG.md`](CHANGELOG.md) | Full changelog from `v0.1` through `v0.8.0` (`992079a`), `v0.8.1` (`9505f8c` / `20840f9`), and production PWA hotfix `2414738` |

### Final Demonstration Video (`1080p` — Click to Watch on YouTube)

[![OasisGuard AI Final Demonstration Video — Watch on YouTube](docs/demo/OasisGuard_Final_Demo_Thumbnail.png)](https://www.youtube.com/watch?v=G0EWEUMcWp0)

---

## Project Overview

Date palm (*Phoenix dactylifera* L.) cultivation in Liwa and Al Dhafra relies on brackish-to-saline groundwater under hyper-arid evaporative demand. Cutting irrigation strictly to match weather-driven crop demand (`ETc`) without accounting for root-zone salt accumulation risks osmotic crop stress and secondary soil salinization, whereas fixed daily schedules can over-extract scarce groundwater.

**OasisGuard AI** is a **software-first, human-in-the-loop decision-support platform** designed to help growers and agricultural specialists evaluate the **water–salinity trade-off** transparently:

> **Core Research Question**: *Can a transparent, low-cost application combine water-demand estimates, salinity physics, and uncertainty analysis to give growers more useful irrigation decisions than a fixed daily schedule, without increasing modeled salt risk?*

---

## Live Multi-Device Responsive Showcase & Feature Walkthrough

All screenshots below were captured directly from the live deployed **OasisGuard AI** application ([production](https://oasisguard-ai-demo.onrender.com/) & [staging](https://oasisguard-ai-staging.onrender.com/)).

### Mobile · Tablet · Laptop Responsive Viewports

![OasisGuard AI Multi-Device Showcase — Mobile, Tablet, and Laptop](badr/docs/demo_screenshots/device_trio_showcase.png)

| Form Factor | Tested Viewport | Adaptive Layout Behavior | Raw Capture |
| :--- | :--- | :--- | :--- |
| **Mobile Phone (Left)** | `390 × 844` | Compact top bar (`EN \| العربية`), single-column stacked KPI cards (`127 L/palm/day`, `8,000 L/day`), prominent safety banner, and thumb-friendly bottom navigation dock (`Home`, `My Farm`, `Sim`, `AI`, `Reports`, `Analytics`). | [`mobile_home_en.png`](badr/docs/demo_screenshots/mobile_home_en.png) |
| **Tablet (Center)** | `768 × 1024` | Balanced 2-column touch metric grid, full advisory & next-measurement guidance cards (`Drip Application Efficiency & Uniformity`), oasis visual card, and bottom navigation bar. | [`tablet_home_en.png`](badr/docs/demo_screenshots/tablet_home_en.png) |
| **Laptop / Desktop (Right)** | `1440 × 900` | Full left navigation rail (`FastAPI connected`) paired with a dual-pane workspace combining live farm KPIs on the left and interactive irrigation simulation + inline Copilot prompt on the right. | [`laptop_home_en.png`](badr/docs/demo_screenshots/laptop_home_en.png) |

### Verified Live Feature Demo Walkthrough

| Demo Test 1 — High-Salinity Safety Lockout | Demo Test 2 — FAO-29 Water–Salinity Frontier |
| :---: | :---: |
| [![High Salinity Demo Test](badr/docs/demo_screenshots/demo_high_salinity.png)](badr/docs/demo_screenshots/demo_high_salinity.png) | [![FAO-29 Frontier Analytics Demo Test](badr/docs/demo_screenshots/demo_analytics_frontier.png)](badr/docs/demo_screenshots/demo_analytics_frontier.png) |
| Switching to **`Demo farm · High salinity`** elevates the status badge to **`High modeled risk`** and triggers the non-overridable safety lockout (*"High modeled salt risk — do not reduce irrigation"*), withholding water-reduction advice until lab soil `ECe` and specialist review are completed. | **`Advanced Analytics`** renders the FAO-29 `40-30-20-10` root-zone salinity frontier against `ECe_t = 4.0 dS/m` and `ECe_90 = 6.8 dS/m`, comparing `S0` (`8,000 L/day`, `ECe_ss = 3.27 dS/m`), `S1` (`6,352.9 L/day`, `0%` LF), `S2` (`6,611.2 L/day`, `9.67 dS/m`), and `S2_target` (`7,461.7 L/day`, `14.9%` LF, `4.0 dS/m`). |
| **Demo Test 3 — Interactive Farm Simulation & Root-Zone Profile** | **Demo Test 4 — ESP32 Virtual Field Station (`SIMULATED TELEMETRY`)** |
| [![Interactive Farm Simulation Demo](badr/docs/demo_screenshots/demo_farm_simulation.png)](badr/docs/demo_screenshots/demo_farm_simulation.png) | [![ESP32 Virtual Field Station Demo](badr/docs/demo_screenshots/demo_virtual_field_station.png)](badr/docs/demo_screenshots/demo_virtual_field_station.png) |
| **`Simulation`** compares `Current Watering (Baseline S0)` against the `Robust Modeled Alternative (Frontier LF=28%, 8,842.9 L/day, 86.8% assumed satisfaction)` across 4 conceptual `40-30-20-10` root-zone depth quarters with explicit non-transient steady-state disclosure. | **`Virtual Field Station`** steps deterministic ESP32-S3 telemetry into FastAPI (`ECw → Engine: 2.45 dS/m`, `Applied → Engine: 7,845 L/day`, `Bulk EC as Lab ECe: No (Blocked)`, `Status: feasible_requires_review`) while preserving stale-telemetry snapshots across `EN ↔ AR` switches. |
| **Demo Test 5 — Grounded AI Assistant (`Gemini 2.5 Flash`)** | **Demo Test 6 — Full Arabic RTL Localization (`العربية`)** |
| [![AI Assistant Demo Test](badr/docs/demo_screenshots/demo_ai_assistant.png)](badr/docs/demo_screenshots/demo_ai_assistant.png) | [![Arabic RTL Demo Test](badr/docs/demo_screenshots/demo_arabic_rtl.png)](badr/docs/demo_screenshots/demo_arabic_rtl.png) |
| Querying *"What is the current farm water demand and salinity risk?"* in **`Practical Guidance`** mode (`AI Online`) returns deterministic engine-grounded figures (`8,000 L/day` baseline, `6,352.9 L/day` / `127.1 L/palm` crop-only demand, `ECw = 2.5 dS/m`, `ECe_ss = 3.3 dS/m`) with laboratory verification caveats. | Toggling **`العربية`** switches the entire application into native `dir="rtl"` layout with a right-anchored navigation rail (`الرئيسية`, `مزرعتي`, `المحاكاة`, `المساعد الذكي`, `التقارير`, `التحليلات المتقدمة`), localized safety warnings (`7,462 لتر/يوم`), and `Charon` Arabic cloud voice support. |

---

## Implemented Platform (`v0.8.0` / `v0.8.1`)

Built on a **FastAPI + SQLite** backend serving a responsive **Progressive Web App (PWA)** in **English (LTR)** and **Arabic (RTL)** across mobile (`390×844`), tablet (`768×1024`), desktop (`1440×900`), 4K, and 5K displays (legacy Streamlit interface retained in `app.py`):

1. **Farmer-Friendly & Scientific Views (6 Synchronized Pages)**:
   - **Home**, **My Farm**, **Simulation**, **AI Assistant**, **Reports**, and **Advanced Analytics**, backed by one authoritative active analysis snapshot (`state.activeSnapshot`) so every screen, assistant reply, spoken summary, and exported report stays strictly consistent—including across `EN ↔ AR` localization toggles when retained stale telemetry is active.
2. **Deterministic FAO-56 / FAO-29 Engine & Monte Carlo Uncertainty (`src/oasisguard/decision/`)**:
   - Computes `ETc = Kc × ET₀` (per farm & per palm) using live Open-Meteo `ET₀` (CC BY 4.0) with bundled disk cache and offline Hargreaves–Samani fallback.
   - Enforces strict physicochemical separation of `ECw`, laboratory saturated-paste `ECe`, and raw `EC_bulk`, with 25°C USDA HB-60 temperature compensation (`EC25`).
   - Evaluates the full `LF = 0.05..0.45` water–salinity trade-off frontier, exact monotone bisection target inversion (`S2_target`), vectorized Common-Random-Numbers Monte Carlo screening (`p05–p95` `ECe_ss`), and counterfactual decision-sensitivity Measurement Intelligence (`formal_evpi_claimed = false`).
3. **365-Day Historical Al Dhafra Multi-Policy Simulation (`2025 Liwa ERA5`)**:
   - Compares Fixed Baseline (`S0`), Crop-Only (`S1`), and Uncertainty-Aware (`Phase B`) policies across 365 consecutive days (`2025-01-01` to `2025-12-31`) of Liwa Oasis ERA5 weather (`2,540.6 mm` annual `ET₀`, `CC BY 4.0`).
   - Against an over-irrigated **`4,380.0 m³/yr` (`12,000 L/day`)** fixed baseline, modeled annual application moves to **`3,441.8 m³/yr` (`-21.42%`)** in the `Demo farm · Excess irrigation` preset (`ECw = 1.2 dS/m`, shown in the Final Demo Video) and **`3,744.4 m³/yr` (`-14.51%`)** under moderately brackish groundwater (`ECw = 2.5 dS/m`) with `0` nominal water or salinity constraint failures *(modeled steady-state screening outcomes, not verified field savings)*.
4. **Virtual Field Station — Simulated ESP32 Integration Prototype**:
   - Interactive deterministic ESP32-style telemetry simulator inside **Simulation** (`backend/app/domain/virtual_station.py`, `/api/v1/iot/virtual-station/*`) covering **Normal Conditions**, **Excess Irrigation**, **High Salinity**, and **Sensor Failure** with Start, Pause, Step, and Reset controls.
   - Feeds ONLY valid, non-stale simulated irrigation-water `ECw` (`EC25`) and delivered volume (`L/day`) into the FastAPI analysis pipeline tagged **`SIMULATED TELEMETRY`**, never treats bulk soil EC as laboratory `ECe`, preserves the last valid analysis labeled **`Last valid analysis — outdated telemetry`** on sensor failure across language and view changes, and withholds current irrigation recommendations until valid measurements are restored.
   - **Honesty Disclosure**: Simulated hardware integration prototype only — not a physically constructed or field-validated device, with zero pump/valve actuation.
5. **Bilingual AI Assistant & Cloud Voice Accessibility (`Charon`)**:
   - Grounded Google Gemini assistant (`gemini-2.5-flash` with bounded failover to `gemini-3.1-flash-lite` and deterministic offline fallback) supporting **Practical Guidance** and **Scientific Analysis** modes in English and Arabic.
   - Verified Gemini Cloud TTS (`Charon`, `Aoede`, `Sulafat` via `gemini-3.8-flash-lite-tts` with `gemini-3.1-flash-tts-preview` failover) sending minimal text-only transcripts with zero prompt bleed and context-aware mathematical symbol expansion (preventing ordinary `"In"` prepositions from expanding while preserving formulas such as `Ig = In / Ea`).
6. **Traceable Reports, Versioned PWA Shell & Cloud Security**:
   - Exports SHA-256 hash-stamped HTML, Markdown, JSON, and CSV reports embedding provenance and stale-telemetry warnings when applicable.
   - Hardened Linux Docker / Render deployment (`render.yaml`, `render.staging.yaml`) with `HttpOnly; Secure` session cookies, CSRF tokens, cross-session farm isolation, per-client rate limiting, `Cache-Control: no-store` on `/api/*`, and versioned `/static/app.js?v=...` / `/static/styles.css?v=...` shell revalidation (`no-cache, must-revalidate`).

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

### Automated Quality Assurance Gate (**`222 / 222` on `9505f8c` + `7` Targeted Hotfix Tests on `2414738`**)
```powershell
python scripts/run_qa_audit.py
```
The full **`222 / 222` automated release gate** passed on commit `9505f8c` (**`184` Pytest unit/scientific/API/security/voice/VFS tests** plus **`38` cross-browser Playwright E2E/WCAG/performance/PWA/VFS tests** across Chromium, Firefox, and WebKit with `0` failures), followed by **`7` targeted verification tests** for production PWA cache-versioning and revalidation hotfix `2414738`. See [`TEST_REPORT.md`](TEST_REPORT.md) for the full checkpoint history (`102 → 214 → 216 → 219 → 222`) and measured matrices.

---

## Badr — Scientific Research, System Modeling & Empirical Verification (`v0.8.1`)

All peer-reviewed scientific verification (26 academic & institutional sources with verified DOIs/ISBNs), equation specifications (`EQ-01`–`EQ-12`), reproducible 300-DPI figures, typeset 15-page final `v0.8.1` research PDF, live multi-device demo showcase, and the multi-agent execution plan are organized under [`badr/`](badr/):

| Deliverable | Path | Description |
| :--- | :--- | :--- |
| **Section Overview & Key Points** | [`badr/README.md`](badr/README.md) | Validated summary of `v0.8.1` scientific findings, video & live-demo links, feature gallery, and build commands |
| **Scientific Research Dossier (Final PDF)** | [`badr/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](badr/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) | Typeset 15-page `v0.8.1` scientific & verification report (`14.51%` vs. `21.42%` scenario reconciliation, FAO-29 Table 3 verification, `U01`–`U03` practical user feedback, `9505f8c` 222-test gate + `2414738` hotfix verification) |
| **Numerical Verification Report (PDF)** | [`badr/docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](badr/docs/OasisGuard_AI_Numerical_Verification_Report.pdf) | 11-page independent numerical verification & test-gap assessment of displayed staging calculations, FAO-29 `40-30-20-10` salinity, Monte Carlo median interpretation, and telemetry flow conversions |
| **Scientific Research Dossier (MD)** | [`badr/docs/scientific_research.md`](badr/docs/scientific_research.md) | Full Markdown source (`EQ-01`–`EQ-12`, 26 verified citations, Phases A–D, Virtual Field Station, Cloud TTS/PWA hardening) |
| **Multi-Device Live Demo Showcase** | [`badr/docs/demo_screenshots/`](badr/docs/demo_screenshots/) | Phone · Tablet · Laptop hardware composite (`device_trio_showcase.png`) + 9 verified responsive & feature captures |
| **Figure 1 — Salinity Physics** | [`badr/docs/figures/fig1_salinity_physics.png`](badr/docs/figures/fig1_salinity_physics.png) | Exact FAO-29 5-point concentration factor (`LF = 0.15 → 1.59 vs. 1.6`), Maas–Hoffman tolerance curve, and HB-60 vs. SH95 `EC25` |
| **Figure 2 — Trade-Off Frontier** | [`badr/docs/figures/fig2_tradeoff_frontier.png`](badr/docs/figures/fig2_tradeoff_frontier.png) | Phase A monotone bisection target inversion (`S2_target`) and steady-state feasibility curves across `2.5–15.0 dS/m` groundwater |
| **Figure 3 — Uncertainty & Sensitivity** | [`badr/docs/figures/fig3_mc_uncertainty_and_sensitivity.png`](badr/docs/figures/fig3_mc_uncertainty_and_sensitivity.png) | Live Phase B Common-Random-Numbers Monte Carlo `p05–p95` `ECe_ss` envelope and Phase C counterfactual sensitivity ranking |
| **Figure 4 — 2025 Liwa Simulation** | [`badr/docs/figures/fig4_liwa_2025_historical_simulation.png`](badr/docs/figures/fig4_liwa_2025_historical_simulation.png) | Live Phase D 365-day simulation on 2025 Liwa ERA5 weather comparing both `ECw = 2.5 dS/m` (`-14.51%`) and `ECw = 1.2 dS/m` (`-21.42%`) |
| **Multi-Agent Master Plan (v3.0.1)** | [`badr/spec/agent/plan.md`](badr/spec/agent/plan.md) | Foundational architecture, guardrails (`G1`–`G7`), Pydantic contracts, and TDD golden benchmarks |
| **Reproducible Build Scripts** | [`badr/scripts/generate_research_figures.py`](badr/scripts/generate_research_figures.py) · [`badr/scripts/build_research_pdf.py`](badr/scripts/build_research_pdf.py) · [`badr/scripts/build_device_showcase.py`](badr/scripts/build_device_showcase.py) | Deterministic Matplotlib figure generator, offline WeasyPrint PDF compiler, and Pillow multi-device mockup builder |

![2025 Liwa ERA5 Multi-Policy Historical Simulation](badr/docs/figures/fig4_liwa_2025_historical_simulation.png)

---

## Repository Structure

```text
Oasisguard_AI/
├── README.md                                               # Unified submission overview, video/live links, device showcase & architecture
├── backend/                                                # FastAPI + SQLite backend, Responsive PWA, Copilot, TTS, Virtual Field Station & API tests
├── src/oasisguard/                                         # Deterministic FAO-56/29 engine, Monte Carlo, historical sim, voice expansion, i18n & reports
├── config/thresholds.yaml                                  # Cited agronomic parameter & threshold registry
├── data/                                                   # Bundled offline weather cache & 2025 Liwa ERA5 historical weather archive
├── tests/                                                  # Core scientific, frontier, voice/TTS, Virtual Field Station & 3-browser Playwright E2E suites
├── scripts/                                                # QA audit runner, staging smoke suite, cloud startup & TTS verification scripts
├── Dockerfile · docker-compose.yml · render.yaml           # Production & isolated staging container/Render blueprints
├── SCIENTIFIC_VALIDATION.md · TEST_REPORT.md               # Scientific validation report & versioned QA checkpoint report (222/222)
├── DEPLOYMENT.md · DEMO_GUIDE.md · CHANGELOG.md            # Deployment, demo workflow & full release history through v0.8.1
├── docs/                                                   # Demo transcript/SRT/thumbnail/verification, usability evidence (U01–U03) & hardware architecture
└── badr/                                                   # Scientific research dossier (15-page PDF/MD), 4 figures, live demo gallery & multi-agent plan
```

---

## Scientific Integrity & Attribution Notes

- **Decision Aid, Not Prescription**: Example parameters and screening equations (`FAO-29` / `FAO-56`) are decision-support estimates, never autonomous agronomic prescriptions or claims of verified field water savings.
- **Usability & Practical User Feedback vs. Formal Agronomic Validation**: Qualitative feedback from three external reviewers ([`docs/usability_results_template.md`](docs/usability_results_template.md): `U01` and `U02` from engineering backgrounds whose UI clarity improvements were implemented, plus `U03` providing **practical user feedback** from farming experience—explicitly **not** formal agronomic validation, with future suggestions recorded for the roadmap and no implementation claimed) informs usability and roadmap priorities; formal empirical agronomic field validation and physical sensor deployment remain planned future work.
- **Data Licensing**: Weather integration uses Open-Meteo Forecast / ERA5 Reanalysis APIs (`et0_fao_evapotranspiration`, **CC BY 4.0** attribution).
