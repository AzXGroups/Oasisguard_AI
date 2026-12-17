# OasisGuard AI (v0.7.1)

**Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra**  
*Tatweer Hackathon 2026 (Edition 2) — Environment Track*

> **Advisory Decision-Support Only**: OasisGuard AI does not perform autonomous valve actuation, does not deploy trained ML forecasts (`predictions_served = false`), and does not claim verified field water savings.

---

## Project Overview

Date palm (*Phoenix dactylifera* L.) cultivation in Liwa and Al Dhafra relies on brackish-to-saline groundwater under hyper-arid evaporative demand. Cutting irrigation strictly to match weather-driven crop demand (`ETc`) without accounting for root-zone salt accumulation risks osmotic crop stress and secondary soil salinization, whereas fixed daily schedules often over-extract non-renewable groundwater.

**OasisGuard AI** is a **software-first, human-in-the-loop decision-support system** (not an autonomous irrigation controller) designed to help growers and agricultural specialists evaluate the **water–salinity trade-off** transparently:

> **Core Research Question**: *Can a transparent, low-cost application combine water-demand estimates and salinity observations to give growers more useful irrigation decisions than a fixed daily schedule, without increasing modeled salt risk?*

---

## Implemented Platform — OasisGuard AI v0.7.1

Built on a **FastAPI + SQLite** backend and a bilingual (**English / Arabic RTL**) **Streamlit** frontend with two synchronized workspaces sharing the exact same deterministic scientific engine and guardrails:

1. **Dual Workspaces (`Workspace` selector)**:
   - **Farm Dashboard** (`لوحة المزرعة`, default): 5 streamlined, mobile-friendly pages (**Home**, **My Farm**, **Water & Soil**, **AI Assistant**, **Reports**) with a 5-step guided onboarding flow, clearly labeled Demo Farm, and 3 synthetic scenarios.
   - **Advanced Analytics** (`التحليلات المتقدمة`): 7 scientific pages (**Overview**, **Farm configuration**, **Water intelligence**, **Salinity intelligence**, **Optimization lab**, **Scientific evidence**, **OasisGuard Copilot**).
2. **Verified FAO-56 / FAO-29 Screening Engine**:
   - Computes `ETc = Kc × ET0` (per farm & per palm) using live Open-Meteo `ET0` (CC BY 4.0) with bundled disk cache and offline Hargreaves–Samani fallback.
   - Enforces strict separation of `ECw`, saturated-paste `ECe`, and raw `EC_bulk`, with 25°C temperature correction (`EC25`).
   - Evaluates the full `LF = 0.05..0.45` water–salinity trade-off frontier alongside `S0` (baseline modeled salinity), `S1`, and `S2`, strictly withholding unsafe recommendations and respecting `expert_review_required`.
3. **OasisGuard Copilot (Bilingual EN/AR)**:
   - Grounded Google Gemini assistant (`gemini-2.5-flash`) with deterministic offline fallback when no API key is configured or the network is unavailable.
   - Enforces rate limiting, hallucination guardrails, and audience-tailored explanations (`farmer` / `expert`).
4. **Traceable Reports & Cloud Demo Readiness**:
   - Exports SHA-256 hash-stamped and `v0.7.1` version-stamped HTML, Markdown, JSON, and CSV reports.
   - Includes Linux Docker / Docker Compose / Render Blueprint (`render.yaml`) deployment configs with private backend networking, server-to-server token auth (`OASISGUARD_INTERNAL_API_TOKEN`), and per-session farm isolation (`OASISGUARD_PUBLIC_DEMO_MODE=true`).
5. **Phase 9 — Virtual Field Station (`dev/v0.8-phase-a`, Simulated Integration Prototype)**:
   - Interactive deterministic ESP32-style telemetry simulator integrated inside the **Simulation** page (`backend/app/domain/virtual_station.py`, `/api/v1/iot/virtual-station/*`), supporting **Normal Conditions**, **Excess Irrigation**, **High Salinity**, and **Sensor Failure** scenarios with Start, Pause, Step, and Reset controls.
   - Connects ONLY valid, non-stale simulated irrigation-water `ECw` (`EC25`) and delivered irrigation volume (`L/day`) to the existing FastAPI analysis pipeline (`SIMULATED TELEMETRY`), while strictly preventing raw bulk soil EC from being treated as laboratory `ECe` and blocking invalid/stale/faulted telemetry.
   - **Honesty Disclosure**: The Virtual Field Station is a **simulated hardware integration prototype**, NOT a physically constructed or field-validated device, and implements **no pump or valve actuation**. See [`docs/iot_hardware_architecture.md`](docs/iot_hardware_architecture.md).

### Quick Start (Local Windows PowerShell)
1. Optional: copy [.env.example](.env.example) to `.env` or `backend/.env` (both gitignored) and add `OASISGUARD_GEMINI_API_KEY` for live Gemini Copilot. Without a key, Copilot runs cleanly in deterministic offline mode.
2. Launch both services:
```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\launch.ps1 -StopExisting
```
- **Streamlit Dashboard**: `http://127.0.0.1:8501`
- **FastAPI Backend & Docs**: `http://127.0.0.1:8000/docs`

### Cloud Demonstration Deployment (Linux / Render / Docker)
See [DEPLOYMENT.md](DEPLOYMENT.md) for exact free/low-cost cloud deployment steps using [Dockerfile](Dockerfile), [render.yaml](render.yaml), or [docker-compose.yml](docker-compose.yml).

### Automated Tests (**214 / 214 passing on `dev/v0.8-phase-a`**)
```powershell
python scripts/run_qa_audit.py
```
All **214 automated tests** (`180` Pytest unit/scientific/API/Virtual Field Station tests + `34` cross-browser Playwright E2E/WCAG/performance tests across Chromium, Firefox, and WebKit) pass with `0` failures. See [TEST_REPORT.md](TEST_REPORT.md).

### Software Documentation & Milestone 3 Evidence
- [SCIENTIFIC_VALIDATION.md](SCIENTIFIC_VALIDATION.md) — FAO-56 / FAO-29 verification, hand-calculated benchmarks, assumptions, and limitations
- [TEST_REPORT.md](TEST_REPORT.md) — Automated pytest suite (89 tests) and Windows Playwright UI verification results
- [DEPLOYMENT.md](DEPLOYMENT.md) — Secure Linux cloud demonstration deployment guide (Render, Docker, Docker Compose)
- [DEMO_GUIDE.md](DEMO_GUIDE.md) — Reproducible Farm Dashboard & Advanced Analytics demonstration workflow
- [CHANGELOG.md](CHANGELOG.md) — Full version history through `v0.7.1`
- [docs/milestone_readiness_report.md](docs/milestone_readiness_report.md) — December 15 Milestone 3 readiness checklist
- [docs/usability_test_script.md](docs/usability_test_script.md), [docs/usability_feedback_form.md](docs/usability_feedback_form.md), [docs/usability_results_template.md](docs/usability_results_template.md) — Blank usability testing kit for external sessions

---

## Badr — Scientific Research, Agricultural Models & Master Execution Plan

All peer-reviewed scientific verification (23 academic & institutional sources with verified DOIs/ISBNs), equation specifications (`EQ-01`–`EQ-10`), reproducible figures, typeset research PDF, and the v3.0.1 multi-agent execution plan are organized under [`badr/`](badr/):

| Deliverable | Path | Description |
| :--- | :--- | :--- |
| **Section Overview & Key Points** | [`badr/README.md`](badr/README.md) | Validated summary of scientific findings, model equations, safety guards, and build instructions |
| **Multi-Agent Master Plan (v3.0.1)** | [`badr/spec/agent/plan.md`](badr/spec/agent/plan.md) | Architecture, guardrails (`G1`–`G7`), Pydantic contracts, pre-verified `thresholds.yaml` seed table, TDD golden cases (`6` & `15 dS/m`), and 12–19 Dec schedule |
| **Scientific Research Dossier (PDF)** | [`badr/docs/OasisGuard_AI_Scientific_Research_Dossier.pdf`](badr/docs/OasisGuard_AI_Scientific_Research_Dossier.pdf) | Typeset 9-page academic reference dossier with embedded figures and traceability matrix |
| **Scientific Research Dossier (MD)** | [`badr/docs/scientific_research.md`](badr/docs/scientific_research.md) | Full Markdown source with 23 verified citations (FAO-29/56/57/61, IWMI, ICBA, *Agric. Water Manage.*, *WRR*, *SSSAJ*, *Ecography*, *GMD*) |
| **Figure 1 — Salinity Physics** | [`badr/docs/figures/fig1_salinity_physics.png`](badr/docs/figures/fig1_salinity_physics.png) | Exact FAO-29 5-point concentration factor, Maas–Hoffman date palm tolerance curve, and Sheets–Hendrickx `EC25` temperature factor |
| **Figure 2 — Trade-Off Frontier** | [`badr/docs/figures/fig2_tradeoff_frontier.png`](badr/docs/figures/fig2_tradeoff_frontier.png) | Water–salinity frontier (`6 dS/m` golden case) and steady-state feasibility curves across `2.7–15.0 dS/m` groundwater |
| **Reproducible Build Scripts** | [`badr/scripts/generate_research_figures.py`](badr/scripts/generate_research_figures.py) · [`badr/scripts/build_research_pdf.py`](badr/scripts/build_research_pdf.py) | Deterministic Matplotlib figure generator and offline WeasyPrint PDF compiler |

### Scientific Preview

![Water-Salinity Trade-Off Frontier](badr/docs/figures/fig2_tradeoff_frontier.png)

---

## Repository Structure

```text
Oasisguard_AI/
├── README.md                                               # Unified project overview, software guide & team index
├── app.py                                                  # Bilingual Streamlit frontend (Farm Dashboard & Advanced Analytics)
├── backend/                                                # FastAPI + SQLite backend, Copilot service, weather & API tests
├── src/oasisguard/                                         # Core deterministic FAO-56/29 science, frontier, i18n & reports
├── config/thresholds.yaml                                  # Cited agronomic parameter & threshold registry
├── data/cache/al_dhafra_snapshot.json                      # Bundled offline weather fallback cache (no private data)
├── tests/                                                  # Core scientific, frontier, stability & Farm Dashboard tests
├── scripts/                                                # Linux cloud startup scripts (start_cloud.sh, start_backend.sh, start_frontend.sh)
├── Dockerfile · Dockerfile.backend · Dockerfile.frontend   # Linux container definitions
├── docker-compose.yml · render.yaml · .env.example         # Cloud deployment blueprints & credential-free env template
├── DEPLOYMENT.md · DEMO_GUIDE.md · TEST_REPORT.md          # Deployment, demo & verification documentation
├── SCIENTIFIC_VALIDATION.md · CHANGELOG.md                 # Scientific validation report & release history
├── docs/                                                   # Milestone 3 readiness report, usability kit & UI screenshots
└── badr/                                                   # Badr: Scientific research, models & v3.0.1 agent plan
    ├── README.md                                           # Validated key-points summary & reproduction guide
    ├── docs/
    │   ├── OasisGuard_AI_Scientific_Research_Dossier.pdf   # 9-page typeset research & validation PDF
    │   ├── scientific_research.md                          # 23-source peer-reviewed literature dossier
    │   └── figures/
    │       ├── fig1_salinity_physics.png
    │       └── fig2_tradeoff_frontier.png
    ├── scripts/
    │   ├── generate_research_figures.py
    │   └── build_research_pdf.py
    └── spec/
        └── agent/
            └── plan.md                                     # Multi-Agent Master Execution Plan (v3.0.1)
```

---

## Scientific Integrity & Attribution Notes

- **Decision Aid, Not Prescription**: Example parameters and screening equations (`FAO-29` / `FAO-56`) are decision-support estimates, never autonomous agronomic prescriptions or claims of achieved field water savings.
- **Data Licensing**: Weather integration specifications follow Open-Meteo Historical Forecast / Forecast API (`et0_fao_evapotranspiration`, **CC BY 4.0** attribution required); ICBA Open Data Portal resources are subject to per-dataset non-commercial attribution audits prior to any ML training.
