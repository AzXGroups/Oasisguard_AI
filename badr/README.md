# Badr — Final Scientific Research, System Modeling & Rubric Evidence Index (`v0.8.1`)

This directory contains the finalized `v0.8.1` scientific report, independent numerical verification report, live empirical/simulation figures, 26-source verified bibliography, typeset 15-page PDF dossier, and live multi-device responsive demo showcase aligned with the completed **OasisGuard AI `v0.8.1`** release (**full `222 / 222` automated test gate passed on `9505f8c`, followed by `7` targeted tests for production hotfix `2414738`**, + `19 / 19` live HTTPS staging checks + `3` genuine external qualitative user reviews `U01`–`U03`, with `U03` framed strictly as **practical user feedback rather than formal agronomic validation**).

- **Live Production App**: [https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/) (Staging: [https://oasisguard-ai-staging.onrender.com/](https://oasisguard-ai-staging.onrender.com/))
- **Final Demonstration Video (`1080p`, `3m 46s`)**: [Watch on YouTube (`G0EWEUMcWp0`)](https://www.youtube.com/watch?v=G0EWEUMcWp0) · [GitHub Release `v0.8.1` Asset](https://github.com/AzXGroups/Oasisguard_AI/releases/tag/v0.8.1) · [Narration Transcript](../docs/demo/OasisGuard_Final_Narration_Transcript.md)

[![OasisGuard AI Final Demonstration Video — Watch on YouTube](../docs/demo/OasisGuard_Final_Demo_Thumbnail.png)](https://www.youtube.com/watch?v=G0EWEUMcWp0)

---

## Tatweer Final Judging Rubric Traceability (`100 Points`)

| Judging Criterion | Weight | Where Verified in Repository & `badr/` |
| :--- | :---: | :--- |
| **1. Working MVP** | **30 pts** | Live PWA (`oasisguard-ai-demo.onrender.com`), YouTube `1080p` demo (`G0EWEUMcWp0`), [`TEST_REPORT.md`](../TEST_REPORT.md) (`222/222` on `9505f8c` + `7` hotfix tests on `2414738`), [`docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](docs/OasisGuard_AI_Numerical_Verification_Report.pdf), and live screenshots below. |
| **2. Problem & Fit** | **20 pts** | Section 1 of [`docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) (Liwa hydrogeology via IWMI Report 15, UAE date palm salinity trials via Al-Muaini et al. 2019a,b, and clear Al Dhafra grower/supervisor/specialist personas in root [`README.md`](../README.md)). |
| **3. Evidence from Real Users** | **20 pts** | Section 6.2 of [`docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) and [`docs/usability_results_template.md`](../docs/usability_results_template.md) documenting `U01` & `U02` (5 shipped EN/AR clarity changes) and `U03` (practical farming user feedback & roadmap). |
| **4. Novelty** | **15 pts** | Coupling FAO-56 water demand + exact FAO-29 `40-30-20-10` monotone target inversion (`S2_target`) + shared-draw CRN Monte Carlo `p05–p95` bands + counterfactual next-measurement ranking + strict `EC_bulk ≠ lab ECe` quarantine in a zero-install Arabic RTL / `Charon` voice PWA (see differentiation matrix in root [`README.md`](../README.md)). |
| **5. Feasibility & Impact** | **15 pts** | Zero-hardware Phase 1 deployment (`~$0–$7/mo` single Docker container using routine water/soil checks) + documented Phase 2 read-only solar ESP32-S3 pilot architecture (`~$130–$220` estimated off-the-shelf BOM in [`docs/iot_hardware_architecture.md`](../docs/iot_hardware_architecture.md)) + 365-day 2025 Liwa ERA5 impact simulation (Section 4 of [`docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf)). |

---

## Live Multi-Device Responsive Showcase (Mobile · Tablet · Laptop)

![OasisGuard AI Multi-Device Showcase — Mobile, Tablet, and Laptop](docs/demo_screenshots/device_trio_showcase.png)

### Live Feature Demo Captures

| High-Salinity Safety Lockout | FAO-29 Water–Salinity Frontier |
| :---: | :---: |
| ![High Salinity Demo](docs/demo_screenshots/demo_high_salinity.png) | ![FAO-29 Analytics Frontier](docs/demo_screenshots/demo_analytics_frontier.png) |
| **Interactive Farm Simulation & Dual Root-Zone Profile** | **ESP32 Virtual Field Station (`SIMULATED TELEMETRY`)** |
| ![Farm Simulation Demo](docs/demo_screenshots/demo_farm_simulation.png) | ![Virtual Field Station Demo](docs/demo_screenshots/demo_virtual_field_station.png) |
| **Grounded AI Assistant (`Gemini 2.5 Flash`)** | **Full Arabic RTL Interface (`العربية`)** |
| ![AI Assistant Demo](docs/demo_screenshots/demo_ai_assistant.png) | ![Arabic RTL Demo](docs/demo_screenshots/demo_arabic_rtl.png) |

---

## Deliverables

- **[`docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf)** — **Final Typeset 15-Page `v0.8.1` Scientific Report & Verification PDF** (compiled offline via WeasyPrint with 4 embedded 300-DPI figures, full `14.51%` vs. `21.42%` scenario reconciliation table referencing Scene 4 of the Final Demo Video, `9505f8c` 222-test gate + `2414738` hotfix verification, `U01`–`U03` practical user feedback, and typographic equations).
- **[`docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](docs/OasisGuard_AI_Numerical_Verification_Report.pdf)** — **Independent Numerical Verification and Test-Gap Assessment PDF** (11-page reproducible calculation-level verification of displayed staging outputs, FAO-29 `40-30-20-10` salinity agreement, Monte Carlo median interpretation, and simulated telemetry flow conversions).
- **[`docs/scientific_research.md`](docs/scientific_research.md)** — **Full Markdown Source (`EQ-01`–`EQ-12`, 26 Verified Citations w/ DOIs/ISBNs)** covering Phases A–D, Virtual Field Station (`EN ↔ AR` stale-telemetry snapshot integrity), Cloud TTS context-aware `In` math expansion, versioned PWA revalidation (`2414738`), conditional ML `NO-GO` boundary, `9505f8c`/`2414738` QA verification matrix, and `U01`–`U03` qualitative user feedback.
- **[`docs/demo_screenshots/`](docs/demo_screenshots/)** — Verified live screenshots across Mobile (`390×844`), Tablet (`768×1024`), and Laptop (`1440×900`), hardware mockup composite [`device_trio_showcase.png`](docs/demo_screenshots/device_trio_showcase.png), and 6 interactive feature walkthrough captures.
- **[`docs/figures/`](docs/figures/)** — Four 300-DPI figures computed directly from verified equations and the live `oasisguard` Python package:
  1. [`fig1_salinity_physics.png`](docs/figures/fig1_salinity_physics.png) — FAO-29 `40-30-20-10` concentration factor (`LF = 0.15 → 1.59` vs. published `1.6`), Maas–Hoffman date palm tolerance tiers, and USDA HB-60 vs. Sheets–Hendrickx $\text{EC}_{25}$ standardization.
  2. [`fig2_tradeoff_frontier.png`](docs/figures/fig2_tradeoff_frontier.png) — Phase A monotone bisection target inversion (`S2_target`) and operational cap feasibility (`LF_max = 0.45`) across `2.5–15.0 dS/m` groundwater.
  3. [`fig3_mc_uncertainty_and_sensitivity.png`](docs/figures/fig3_mc_uncertainty_and_sensitivity.png) — Live Phase B Common-Random-Numbers (CRN) Monte Carlo `p05–p95` root-zone $\text{EC}_{e,\text{ss}}$ envelope and Phase C counterfactual decision-sensitivity ranking.
  4. [`fig4_liwa_2025_historical_simulation.png`](docs/figures/fig4_liwa_2025_historical_simulation.png) — Live Phase D 365-day historical simulation on 2025 Liwa ERA5 reanalysis (`2,540.6 mm` annual $\text{ET}_0$) comparing Fixed Baselines (`8` & `12 kL/d`), Crop-Only `S1`, and Uncertainty-Aware Robust scheduling at both `ECw = 2.5 dS/m` (`3,744.4 m³/yr`, `-14.51%`) and `ECw = 1.2 dS/m` (`3,441.8 m³/yr`, `-21.42%`).
- **[`scripts/generate_research_figures.py`](scripts/generate_research_figures.py), [`scripts/build_research_pdf.py`](scripts/build_research_pdf.py) & [`scripts/build_device_showcase.py`](scripts/build_device_showcase.py)** — Reproducible figure generator, offline PDF compiler, and multi-device hardware showcase builder.
- **[`spec/agent/plan.md`](spec/agent/plan.md)** — Original multi-agent master execution plan (`v3.0.1`) that guided architecture and scientific guardrails.

---

## Scientific Figures Preview

![Phase B Monte Carlo Uncertainty and Phase C Sensitivity](docs/figures/fig3_mc_uncertainty_and_sensitivity.png)

![2025 Liwa ERA5 Multi-Policy Historical Simulation](docs/figures/fig4_liwa_2025_historical_simulation.png)

---

## Reproducing All Figures, Device Showcase & Final PDF

```bash
# 1. Regenerate all 4 scientific figures directly from verified equations + live src/oasisguard engines
MPLCONFIGDIR=/tmp/mplcache python3 badr/scripts/generate_research_figures.py

# 2. Rebuild the Phone · Tablet · Laptop hardware mockup showcase
uv run --offline --no-project --with pillow python badr/scripts/build_device_showcase.py

# 3. Compile the final 15-page v0.8.1 PDF offline via WeasyPrint
uv run --offline --no-project --with weasyprint --with markdown python badr/scripts/build_research_pdf.py
```
