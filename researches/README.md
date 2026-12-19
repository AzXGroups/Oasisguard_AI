# OasisGuard Researches — Verified Scientific Research, Agricultural Models & Master Agent Plan

This directory contains the finalized `v0.8.1` scientific report, independent numerical verification report, live empirical/simulation figures, 26-source verified bibliography, typeset 15-page PDF dossier, and live multi-device responsive demo showcase aligned with the completed **OasisGuard AI `v0.8.1`** release (**full `222 / 222` automated test gate passed on `9505f8c`, followed by `7` targeted tests for production hotfix `2414738` and `25+` `v0.8.1` scientific/numerical/DB regression checks**, + `19 / 19` live HTTPS staging checks + `3` genuine external qualitative user reviews `U01`–`U03`, with `U03` framed strictly as **practical user feedback rather than formal agronomic validation**).

- **Live Production App**: [https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/) (Staging: [https://oasisguard-ai-staging.onrender.com/](https://oasisguard-ai-staging.onrender.com/))
- **Final Demonstration Video (`1080p`, `3m 46s`)**: [Watch on YouTube (`G0EWEUMcWp0`)](https://www.youtube.com/watch?v=G0EWEUMcWp0) · [GitHub Release `v0.8.1` Asset](https://github.com/AzXGroups/Oasisguard_AI/releases/tag/v0.8.1) · [Narration Transcript](../docs/demo/OasisGuard_Final_Narration_Transcript.md)

[![OasisGuard AI Final Demonstration Video — Watch on YouTube](../docs/demo/OasisGuard_Final_Demo_Thumbnail.png)](https://www.youtube.com/watch?v=G0EWEUMcWp0)

---

## Tatweer Final Judging Rubric Traceability (`100 Points`)

| Criterion | Weight | Where Verified in `researches/` & Root Repository |
| :--- | :---: | :--- |
| **1. Working MVP** | **30 pts** | Live Responsive PWA (`EN` LTR & `AR` RTL), 3m 46s YouTube demo, [Multi-Device Showcase (`device_trio_showcase.png`)](docs/demo_screenshots/device_trio_showcase.png), [`OasisGuard_AI_Numerical_Verification_Report.pdf`](docs/OasisGuard_AI_Numerical_Verification_Report.pdf), and **200+ passing Pytest + 38 Playwright E2E checks**. |
| **2. Problem & Fit** | **20 pts** | §1 of [`OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf): Al Dhafra non-renewable aquifer depletion (Fragaszy & McDonnell, 2017, *IWMI*) vs. brackish root-zone salinization (Al-Muaini et al., 2019a,b) for 3 clear user personas. |
| **3. Evidence from Real Users** | **20 pts** | §7.2 of [`scientific_research.md`](docs/scientific_research.md) & [`../docs/usability_results_template.md`](../docs/usability_results_template.md): `U01`, `U02` shipped UI improvements + `U03` practical farming review (explicitly framed as practical user feedback, not formal agronomic validation) and resulting `v0.8.1` seasonal `ET₀`, pumping-cost screening, and WhatsApp/SMS summary utilities. |
| **4. Novelty** | **15 pts** | Exact FAO-29 `40-30-20-10` closure + 80-iteration monotone bisection (`S2_target`) + FAO-56 Eq. 62 hyper-arid $K_c$ + Common-Random-Numbers Monte Carlo + opt-in 4-layer daily transient salt-mass balance + strict `EC_bulk ≠ lab ECe` quarantine + bilingual voice PWA. |
| **5. Feasibility & Impact** | **15 pts** | `$0` on-farm hardware required to start (`~$0–$7/mo` single-container Linux PWA), longitudinal SQLite WAL dated-measurement tracking, and optional `~$130–$220` (`~480–810 AED`) read-only solar ESP32-S3 pilot BOM ([`../docs/iot_hardware_architecture.md`](../docs/iot_hardware_architecture.md)). |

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
- **[`docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](docs/OasisGuard_AI_Numerical_Verification_Report.pdf)** — **Independent Numerical Verification and Test-Gap Assessment PDF** (11-page reproducible calculation-level verification of displayed outputs, FAO-29 `40-30-20-10` salinity agreement, deterministic `Nominal ECe_ss` vs. Monte Carlo `MC p50 ECe` display separation, and simulated telemetry flow precision).
- **[`docs/scientific_research.md`](docs/scientific_research.md)** — **Full Markdown Source (`EQ-01`–`EQ-12`, 26 Verified Citations w/ DOIs/ISBNs)** covering Phases A–D, Virtual Field Station (`EN ↔ AR` stale-telemetry snapshot integrity), Cloud TTS context-aware `In` math expansion, versioned PWA revalidation (`2414738`), conditional ML `NO-GO` boundary, `9505f8c`/`2414738` QA verification matrix, and `U01`–`U03` qualitative user feedback.
- **[`docs/demo_screenshots/`](docs/demo_screenshots/)** — Verified live screenshots across Mobile (`390×844`), Tablet (`768×1024`), and Laptop (`1440×900`), hardware mockup composite [`device_trio_showcase.png`](docs/demo_screenshots/device_trio_showcase.png), and 6 interactive feature walkthrough captures.
- **[`docs/figures/`](docs/figures/)** — Four 300-DPI figures computed directly from verified equations and the live `oasisguard` Python package:
  1. [`fig1_salinity_physics.png`](docs/figures/fig1_salinity_physics.png) — FAO-29 `40-30-20-10` concentration factor (`LF = 0.15 → 1.59` vs. published `1.6`), Maas–Hoffman date palm tolerance tiers, and USDA HB-60 vs. Sheets–Hendrickx $\text{EC}_{25}$ standardization.
  2. [`fig2_tradeoff_frontier.png`](docs/figures/fig2_tradeoff_frontier.png) — Phase A monotone bisection target inversion (`S2_target`) and operational cap feasibility (`LF_max = 0.45`) across `2.5–15.0 dS/m` groundwater.
  3. [`fig3_mc_uncertainty_and_sensitivity.png`](docs/figures/fig3_mc_uncertainty_and_sensitivity.png) — Live Phase B Common-Random-Numbers (CRN) Monte Carlo `p05–p95` root-zone $\text{EC}_{e,\text{ss}}$ envelope and Phase C counterfactual decision-sensitivity ranking.
  4. [`fig4_liwa_2025_historical_simulation.png`](docs/figures/fig4_liwa_2025_historical_simulation.png) — Live Phase D 365-day historical simulation on 2025 Liwa ERA5 reanalysis (`2,540.6 mm` annual $\text{ET}_0$) comparing Fixed Baselines (`8` & `12 kL/d`), Crop-Only `S1`, and Uncertainty-Aware Robust scheduling at both `ECw = 2.5 dS/m` (`3,744.4 m³/yr`, `-14.51%`) and `ECw = 1.2 dS/m` (`3,441.8 m³/yr`, `-21.42%`).
- **[`scripts/generate_research_figures.py`](scripts/generate_research_figures.py), [`scripts/build_research_pdf.py`](scripts/build_research_pdf.py) & [`scripts/build_device_showcase.py`](scripts/build_device_showcase.py)** — Reproducible figure generator, offline PDF compiler, and multi-device hardware showcase builder.
- **[`spec/agent/plan.md`](spec/agent/plan.md)** — Multi-agent master execution plan (`v3.0.1`) that guided architecture and scientific guardrails (`G1`–`G7`).

---

## Scientific Figures Preview

![Phase B Monte Carlo Uncertainty and Phase C Sensitivity](docs/figures/fig3_mc_uncertainty_and_sensitivity.png)

![2025 Liwa ERA5 Multi-Policy Historical Simulation](docs/figures/fig4_liwa_2025_historical_simulation.png)

---

## Reproducing All Figures, Device Showcase & Final PDF

```bash
# 1. Regenerate 300-DPI figures from verified equations & live oasisguard engine
PYTHONPATH=src:backend python3 researches/scripts/generate_research_figures.py

# 2. Rebuild the 3-device hardware composite (Mobile · Tablet · Laptop)
python3 researches/scripts/build_device_showcase.py

# 3. Rebuild the Final 15-page PDF dossier via WeasyPrint
python3 researches/scripts/build_research_pdf.py
```
