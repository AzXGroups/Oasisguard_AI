# OasisGuard AI (`v0.8.0` / Phase 9.1)

**Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra**  
*Tatweer Hackathon 2026 (Edition 2) — Environment Track*

- **Live Deployed Demo**: [https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)

> **Advisory Decision-Support Only**: OasisGuard AI does not perform autonomous valve actuation, does not deploy trained ML forecasts (`predictions_served = false`), and does not claim verified field water savings.

---

## Project Overview

Date palm (*Phoenix dactylifera* L.) cultivation in Liwa and Al Dhafra relies on brackish-to-saline groundwater under hyper-arid evaporative demand. Cutting irrigation strictly to match weather-driven crop demand (`ETc`) without accounting for root-zone salt accumulation risks osmotic crop stress and secondary soil salinization, whereas fixed daily schedules often over-extract non-renewable groundwater.

**OasisGuard AI** is a **software-first, human-in-the-loop decision-support system** (not an autonomous irrigation controller) designed to help growers and agricultural specialists evaluate the **water–salinity trade-off** transparently:

> **Core Research Question**: *Can a transparent, low-cost application combine water-demand estimates and salinity observations to give growers more useful irrigation decisions than a fixed daily schedule, without increasing modeled salt risk?*

---

## Live Deployed Demo & Multi-Device Responsive Showcase

All screenshots below were captured directly from the live deployed application at **[https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)**.

### Mobile · Tablet · Laptop Responsive Viewports

![OasisGuard AI Multi-Device Showcase — Mobile, Tablet, and Laptop](badr/docs/demo_screenshots/device_trio_showcase.png)

| Form Factor | Tested Viewport | Adaptive Layout Behavior | Raw Capture |
| :--- | :--- | :--- | :--- |
| **Mobile Phone (Left)** | `390 × 844` | Compact top bar (`EN \| العربية`), single-column stacked KPI cards (`127 L/palm/day`, `8,000 L/day`), prominent safety banner, and thumb-friendly bottom navigation dock (`Home`, `My Farm`, `Sim`, `AI`, `Reports`, `Analytics`). | [`mobile_home_en.png`](badr/docs/demo_screenshots/mobile_home_en.png) |
| **Tablet (Center)** | `768 × 1024` | Balanced 2-column touch metric grid, full advisory & next-measurement guidance cards (`Drip Application Efficiency & Uniformity`), oasis visual card, and bottom navigation bar. | [`tablet_home_en.png`](badr/docs/demo_screenshots/tablet_home_en.png) |
| **Laptop / Desktop (Right)** | `1440 × 900` | Full left navigation rail (`FastAPI connected v0.8.0`) paired with a dual-pane workspace combining live farm KPIs on the left and interactive irrigation simulation + inline Copilot prompt on the right. | [`laptop_home_en.png`](badr/docs/demo_screenshots/laptop_home_en.png) |

### Verified Live Feature Demo Walkthrough

| Demo Test 1 — High-Salinity Safety Lockout | Demo Test 2 — FAO-29 Water–Salinity Frontier |
| :---: | :---: |
| [![High Salinity Demo Test](badr/docs/demo_screenshots/demo_high_salinity.png)](badr/docs/demo_screenshots/demo_high_salinity.png) | [![FAO-29 Frontier Analytics Demo Test](badr/docs/demo_screenshots/demo_analytics_frontier.png)](badr/docs/demo_screenshots/demo_analytics_frontier.png) |
| Switching to **`Demo farm · High salinity`** elevates the status badge to **`High modeled risk`** and triggers the non-overridable safety lockout (*"High modeled salt risk — do not reduce irrigation"*), withholding water-reduction advice until lab soil `ECe` and specialist review are completed. | **`Advanced Analytics`** renders the FAO-29 `40-30-20-10` root-zone salinity frontier against `ECe_t = 4.0 dS/m` and `ECe_90 = 6.8 dS/m`, comparing `S0` (`8,000 L/day`, `ECe_ss = 3.27 dS/m`), `S1` (`6,352.9 L/day`, `0%` LF), `S2` (`6,611.2 L/day`, `9.67 dS/m`), and `S2_target` (`7,461.7 L/day`, `14.9%` LF, `4.0 dS/m`). |
| **Demo Test 3 — Grounded AI Assistant (`OasisGuard Copilot`)** | **Demo Test 4 — Full Arabic RTL Localization (`العربية`)** |
| [![AI Assistant Demo Test](badr/docs/demo_screenshots/demo_ai_assistant.png)](badr/docs/demo_screenshots/demo_ai_assistant.png) | [![Arabic RTL Demo Test](badr/docs/demo_screenshots/demo_arabic_rtl.png)](badr/docs/demo_screenshots/demo_arabic_rtl.png) |
| Querying *"What is the current farm water demand and salinity risk?"* in **`Practical Guidance`** mode (`AI Online`) returns deterministic engine-grounded figures (`8,000 L/day` baseline, `6,352.9 L/day` / `127.1 L/palm` crop-only demand, `ECw = 2.5 dS/m`, `ECe_ss = 3.3 dS/m`) while preserving laboratory verification caveats. | Toggling **`العربية`** switches the entire application into native `dir="rtl"` layout with a right-anchored navigation rail (`الرئيسية`, `مزرعتي`, `المحاكاة`, `المساعد الذكي`, `التقارير`, `التحليلات المتقدمة`), localized safety warnings (`7,462 لتر/يوم`), and Arabic audio briefing support. |

---

## Implemented Platform — OasisGuard AI (`v0.8.0` / Phase 9.1)

Built on a **FastAPI + SQLite** unified responsive PWA (`v0.8.0`) and bilingual (**English / Arabic RTL**) decision-support architecture sharing one deterministic scientific engine and safety guardrail layer:

1. **Responsive Multi-Device PWA & Dual Workspaces**:
   - **Farm Dashboard** (`لوحة المزرعة`, default): Streamlined, mobile-first pages (**Home**, **My Farm**, **Simulation**, **AI Assistant**, **Reports**) with guided demo scenarios (**Normal conditions**, **High salinity**, **Excess irrigation**) and voice-summary playback.
   - **Advanced Analytics** (`التحليلات المتقدمة`): Full FAO-29 `40-30-20-10` trade-off frontier, localized drip-limitation comparison, Maas–Hoffman relative yield-potential screening, Monte Carlo uncertainty bands, and 365-day Liwa historical policy simulation.
2. **Verified FAO-56 / FAO-29 Screening & Target-Inversion Engine**:
   - Computes `ETc = Kc × ET0` (per farm & per palm) using Open-Meteo `ET0` (CC BY 4.0) with bundled disk cache and offline Hargreaves–Samani fallback.
   - Enforces strict separation of `ECw`, saturated-paste `ECe`, and raw `EC_bulk`, with 25°C temperature correction (`EC25`).
   - Evaluates the full `LF = 0.05..0.45` water–salinity trade-off frontier alongside `S0` (baseline modeled salinity), `S1`, `S2`, and `S2_target` (monotone bisection target inversion), strictly withholding unsafe reductions and respecting `expert_review_required`.
3. **OasisGuard Copilot (Bilingual EN/AR)**:
   - Grounded Google Gemini assistant (`gemini-2.5-flash`) with deterministic offline fallback when no API key is configured or the network is unavailable.
   - Enforces rate limiting, hallucination guardrails, and audience-tailored explanations (`Practical Guidance` / `Technical Detail`).
4. **Traceable Reports & Cloud Demo Readiness**:
   - Exports SHA-256 hash-stamped and version-stamped HTML, Markdown, JSON, and CSV reports.
   - Includes Linux Docker / Docker Compose / Render Blueprint (`render.yaml`) deployment configs with per-session farm isolation (`OASISGUARD_PUBLIC_DEMO_MODE=true`).
5. **Phase 9 / 9.1 — Virtual Field Station (Simulated Integration Prototype)**:
   - Interactive deterministic ESP32-style telemetry simulator integrated inside the **Simulation** page (`backend/app/domain/virtual_station.py`, `/api/v1/iot/virtual-station/*`), supporting **Normal Conditions**, **Excess Irrigation**, **High Salinity**, and **Sensor Failure** scenarios with Start, Pause, Step, and Reset controls.
   - Connects ONLY valid, non-stale simulated irrigation-water `ECw` (`EC25`) and delivered irrigation volume (`L/day`) to the FastAPI analysis pipeline (`SIMULATED TELEMETRY`), while strictly preventing raw bulk soil EC from being treated as laboratory `ECe` and blocking invalid/stale/faulted telemetry.
   - **Honesty Disclosure**: The Virtual Field Station is a **simulated hardware integration prototype**, NOT a physically constructed or field-validated device, and implements **no pump or valve actuation**. See [`docs/iot_hardware_architecture.md`](docs/iot_hardware_architecture.md).

### Quick Start (Local Windows PowerShell)
1. Optional: copy [.env.example](.env.example) to `.env` or `backend/.env` (both gitignored) and add `OASISGUARD_GEMINI_API_KEY` for live Gemini Copilot. Without a key, Copilot runs cleanly in deterministic offline mode.
2. Launch services:
```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\launch.ps1 -StopExisting
```
- **Unified FastAPI Web App & API Docs**: `http://127.0.0.1:8000` (`/docs`)

### Cloud Demonstration Deployment (Linux / Render / Docker)
See [DEPLOYMENT.md](DEPLOYMENT.md) for exact free/low-cost cloud deployment steps using [Dockerfile](Dockerfile), [render.yaml](render.yaml), or [docker-compose.yml](docker-compose.yml).

### Automated Tests (**219 / 219 passing on `v0.8.0` / Phase 9.1**)
```powershell
python scripts/run_qa_audit.py
```
All **219 automated tests** (`185` Pytest unit/scientific/API/Virtual Field Station tests + `34` cross-browser Playwright E2E/WCAG/performance tests across Chromium, Firefox, and WebKit) pass with `0` failures, alongside `19 / 19` live HTTPS staging checks. See [TEST_REPORT.md](TEST_REPORT.md).

### Software Documentation & Verification Evidence
- [SCIENTIFIC_VALIDATION.md](SCIENTIFIC_VALIDATION.md) — FAO-56 / FAO-29 verification, hand-calculated benchmarks, assumptions, and limitations
- [TEST_REPORT.md](TEST_REPORT.md) — Automated QA gate (219 tests), cross-browser Playwright verification, and live staging audit
- [DEPLOYMENT.md](DEPLOYMENT.md) — Secure Linux cloud demonstration deployment guide (Render, Docker, Docker Compose)
- [DEMO_GUIDE.md](DEMO_GUIDE.md) — Reproducible Farm Dashboard & Advanced Analytics demonstration workflow
- [CHANGELOG.md](CHANGELOG.md) — Full version history through `v0.8.0`
- [docs/milestone_readiness_report.md](docs/milestone_readiness_report.md) — Milestone readiness checklist
- [docs/usability_test_script.md](docs/usability_test_script.md), [docs/usability_feedback_form.md](docs/usability_feedback_form.md), [docs/usability_results_template.md](docs/usability_results_template.md) — External usability testing protocol and recorded `U01`/`U02` evaluation results

---

## Badr — Scientific Research, Agricultural Models & Empirical Verification (`v0.8.0`)

All peer-reviewed scientific verification (26 academic & institutional sources with verified DOIs/ISBNs), equation specifications (`EQ-01`–`EQ-12`), reproducible 300-DPI figures, typeset 13-page final research PDF, live multi-device demo showcase, and the multi-agent execution plan are organized under [`badr/`](badr/):

| Deliverable | Path | Description |
| :--- | :--- | :--- |
| **Section Overview & Key Points** | [`badr/README.md`](badr/README.md) | Validated summary of scientific findings, model equations, live demo gallery, and reproduction commands |
| **Scientific Research Dossier (Final PDF)** | [`badr/docs/OasisGuard_AI_Scientific_Research_Dossier.pdf`](badr/docs/OasisGuard_AI_Scientific_Research_Dossier.pdf) | Typeset 13-page final scientific & verification report with 4 embedded 300-DPI figures and 26 citations |
| **Scientific Research Dossier (MD)** | [`badr/docs/scientific_research.md`](badr/docs/scientific_research.md) | Full Markdown source (`EQ-01`–`EQ-12`, Phases A–D, Virtual Field Station, ML `NO-GO` gate, 219-test matrix, `U01`/`U02` usability) |
| **Multi-Device Live Demo Showcase** | [`badr/docs/demo_screenshots/`](badr/docs/demo_screenshots/) | Live `v0.8.0` Mobile · Tablet · Laptop hardware composite (`device_trio_showcase.png`) + 7 verified viewport & feature captures |
| **Figure 1 — Salinity Physics** | [`badr/docs/figures/fig1_salinity_physics.png`](badr/docs/figures/fig1_salinity_physics.png) | Exact FAO-29 5-point concentration factor, Maas–Hoffman date palm tolerance curve, and USDA HB-60 vs. Sheets–Hendrickx `EC25` |
| **Figure 2 — Trade-Off Frontier** | [`badr/docs/figures/fig2_tradeoff_frontier.png`](badr/docs/figures/fig2_tradeoff_frontier.png) | Phase A monotone bisection target inversion (`S2_target`) and steady-state feasibility curves across `2.5–15.0 dS/m` groundwater |
| **Figure 3 — Uncertainty & Sensitivity** | [`badr/docs/figures/fig3_mc_uncertainty_and_sensitivity.png`](badr/docs/figures/fig3_mc_uncertainty_and_sensitivity.png) | Live Phase B Common-Random-Numbers Monte Carlo `p05–p95` `ECe_ss` envelope and Phase C counterfactual sensitivity ranking |
| **Figure 4 — 2025 Liwa Simulation** | [`badr/docs/figures/fig4_liwa_2025_historical_simulation.png`](badr/docs/figures/fig4_liwa_2025_historical_simulation.png) | Live Phase D 365-day historical simulation on 2025 Liwa ERA5 reanalysis (`2,540.6 mm` annual `ET0`) across 4 policies |
| **Multi-Agent Master Plan (v3.0.1)** | [`badr/spec/agent/plan.md`](badr/spec/agent/plan.md) | Foundational architecture, guardrails (`G1`–`G7`), Pydantic contracts, and TDD golden benchmarks |
| **Reproducible Build Scripts** | [`badr/scripts/generate_research_figures.py`](badr/scripts/generate_research_figures.py) · [`badr/scripts/build_research_pdf.py`](badr/scripts/build_research_pdf.py) · [`badr/scripts/build_device_showcase.py`](badr/scripts/build_device_showcase.py) | Deterministic Matplotlib figure generator, offline WeasyPrint PDF compiler, and Pillow multi-device mockup builder |

### Scientific & Simulation Preview

![2025 Liwa ERA5 Multi-Policy Historical Simulation](badr/docs/figures/fig4_liwa_2025_historical_simulation.png)

---

## Repository Structure

```text
Oasisguard_AI/
├── README.md                                               # Unified project overview, live demo showcase & team index
├── app.py                                                  # Legacy Streamlit frontend compatibility entrypoint
├── backend/                                                # FastAPI + SQLite responsive PWA, Copilot, Virtual Station & API tests
├── src/oasisguard/                                         # Core deterministic FAO-56/29 science, frontier, MC, simulation & reports
├── config/thresholds.yaml                                  # Cited agronomic parameter & threshold registry
├── data/cache/al_dhafra_snapshot.json                      # Bundled offline weather fallback cache (no private data)
├── tests/                                                  # Core scientific, frontier, uncertainty, simulation & Playwright E2E tests
├── scripts/                                                # QA audit & Linux cloud startup scripts
├── Dockerfile · Dockerfile.backend · Dockerfile.frontend   # Linux container definitions
├── docker-compose.yml · render.yaml · .env.example         # Cloud deployment blueprints & credential-free env template
├── DEPLOYMENT.md · DEMO_GUIDE.md · TEST_REPORT.md          # Deployment, demo & verification documentation
├── SCIENTIFIC_VALIDATION.md · CHANGELOG.md                 # Scientific validation report & release history
├── docs/                                                   # Milestone readiness, IoT architecture & usability evaluation records
└── badr/                                                   # Badr: Final scientific report, figures, live demo gallery & plan
    ├── README.md                                           # Validated key-points summary, demo showcase & reproduction guide
    ├── docs/
    │   ├── OasisGuard_AI_Scientific_Research_Dossier.pdf   # 13-page typeset final scientific & verification PDF
    │   ├── scientific_research.md                          # 26-source peer-reviewed literature & system verification dossier
    │   ├── demo_screenshots/                               # Live Render deployment Mobile/Tablet/Laptop & feature captures
    │   │   ├── device_trio_showcase.png
    │   │   ├── mobile_home_en.png · tablet_home_en.png · laptop_home_en.png
    │   │   └── demo_high_salinity.png · demo_analytics_frontier.png · demo_ai_assistant.png · demo_arabic_rtl.png
    │   └── figures/
    │       ├── fig1_salinity_physics.png
    │       ├── fig2_tradeoff_frontier.png
    │       ├── fig3_mc_uncertainty_and_sensitivity.png
    │       └── fig4_liwa_2025_historical_simulation.png
    ├── scripts/
    │   ├── generate_research_figures.py
    │   ├── build_research_pdf.py
    │   └── build_device_showcase.py
    └── spec/
        └── agent/
            └── plan.md                                     # Multi-Agent Master Execution Plan (v3.0.1)
```

---

## Scientific Integrity & Attribution Notes

- **Decision Aid, Not Prescription**: Example parameters and screening equations (`FAO-29` / `FAO-56`) are decision-support estimates, never autonomous agronomic prescriptions or claims of achieved field water savings.
- **Data Licensing**: Weather integration specifications follow Open-Meteo Historical Forecast / Forecast API (`et0_fao_evapotranspiration`, **CC BY 4.0** attribution required); ICBA Open Data Portal resources are subject to per-dataset non-commercial attribution audits prior to any ML training.
