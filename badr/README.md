# Badr — Final Scientific Research, System Modeling & Live Demo Verification (`v0.8.0` / Phase 9.1)

This directory contains the finalized scientific report, live empirical/simulation figures, 26-source verified bibliography, typeset 14-page PDF dossier, and live multi-device responsive demo showcase aligned with the completed **OasisGuard AI `v0.8.0` / Phase 9.1** platform (`219 / 219` automated tests + `19 / 19` live HTTPS staging checks + `2` genuine external usability evaluations).

- **Live Deployed App Tested**: [https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)

---

## Live Multi-Device Responsive Showcase (Mobile · Tablet · Laptop)

![OasisGuard AI Multi-Device Showcase — Mobile, Tablet, and Laptop](docs/demo_screenshots/device_trio_showcase.png)

### Live Feature Demo Captures

| High-Salinity Safety Lockout | FAO-29 Water–Salinity Frontier |
| :---: | :---: |
| ![High Salinity Demo](docs/demo_screenshots/demo_high_salinity.png) | ![FAO-29 Analytics Frontier](docs/demo_screenshots/demo_analytics_frontier.png) |
| **Grounded AI Assistant (`OasisGuard Copilot`)** | **Full Arabic RTL Interface (`العربية`)** |
| ![AI Assistant Demo](docs/demo_screenshots/demo_ai_assistant.png) | ![Arabic RTL Demo](docs/demo_screenshots/demo_arabic_rtl.png) |

---

## Deliverables

- **[`docs/OasisGuard_AI_Scientific_Research_Dossier.pdf`](docs/OasisGuard_AI_Scientific_Research_Dossier.pdf)** — **Final Typeset 14-Page Scientific Report & Verification PDF** (compiled offline via WeasyPrint with 4 embedded 300-DPI figures, full `14.51%` vs. `21.42%` scenario reconciliation table, and typographic equations).
- **[`docs/scientific_research.md`](docs/scientific_research.md)** — **Full Markdown Source (`EQ-01`–`EQ-12`, 26 Verified Citations w/ DOIs/ISBNs)** covering Phases A–D, Virtual Field Station (Phase 9/9.1), conditional ML `NO-GO` boundary, 219-test verification matrix, and `U01`/`U02` usability outcomes.
- **[`docs/demo_screenshots/`](docs/demo_screenshots/)** — Verified live screenshots from `https://oasisguard-ai-demo.onrender.com/` across Mobile (`390×844`), Tablet (`768×1024`), and Laptop (`1440×900`), hardware mockup composite [`device_trio_showcase.png`](docs/demo_screenshots/device_trio_showcase.png), and 4 interactive feature walkthrough captures.
- **[`docs/figures/`](docs/figures/)** — Four 300-DPI figures computed directly from verified equations and the live `oasisguard` Python package:
  1. [`fig1_salinity_physics.png`](docs/figures/fig1_salinity_physics.png) — FAO-29 `40-30-20-10` concentration factor, Maas–Hoffman date palm tolerance tiers, and USDA HB-60 vs. Sheets–Hendrickx $\text{EC}_{25}$ standardization.
  2. [`fig2_tradeoff_frontier.png`](docs/figures/fig2_tradeoff_frontier.png) — Phase A monotone bisection target inversion (`S2_target`) and operational cap feasibility (`LF_max = 0.45`) across `2.5–15.0 dS/m` groundwater.
  3. [`fig3_mc_uncertainty_and_sensitivity.png`](docs/figures/fig3_mc_uncertainty_and_sensitivity.png) — Live Phase B Common-Random-Numbers (CRN) Monte Carlo `p05–p95` root-zone $\text{EC}_{e,\text{ss}}$ envelope and Phase C counterfactual decision-sensitivity ranking.
  4. [`fig4_liwa_2025_historical_simulation.png`](docs/figures/fig4_liwa_2025_historical_simulation.png) — Live Phase D 365-day historical simulation on 2025 Liwa ERA5 reanalysis (`2,540.6 mm` annual $\text{ET}_0$) comparing Fixed Baselines (`8` & `12 kL/d`), Crop-Only `S1`, and Uncertainty-Aware Robust scheduling.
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

# 3. Compile the final 14-page PDF offline via WeasyPrint
uv run --offline --no-project --with weasyprint --with markdown python badr/scripts/build_research_pdf.py
```
