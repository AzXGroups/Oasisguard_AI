# OasisGuard AI

**Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra**  
*Tatweer Hackathon 2026 (Edition 2) — Environment Track*

---

## Project Overview

Date palm (*Phoenix dactylifera* L.) cultivation in Liwa and Al Dhafra relies on brackish-to-saline groundwater under hyper-arid evaporative demand. Cutting irrigation strictly to match weather-driven crop demand (`ETc`) without accounting for root-zone salt accumulation risks osmotic crop stress and secondary soil salinization, whereas fixed daily schedules often over-extract non-renewable groundwater.

**OasisGuard AI** is a **software-first, human-in-the-loop decision-support system** (not an autonomous irrigation controller) designed to help growers and agricultural specialists evaluate the **water–salinity trade-off** transparently:

> **Core Research Question**: *Can a transparent, low-cost application combine water-demand estimates and salinity observations to give growers more useful irrigation decisions than a fixed daily schedule, without increasing modeled salt risk?*

### Key Capabilities (Planned MVP)
1. **Locally Configurable Water Demand (`FAO-56`)**: Computes `ETc = Kc × ET0` (reported **per farm** and **per palm**), supporting Open-Meteo `et0_fao_evapotranspiration`, FAO-56 Eq. 62 arid-climate `Kc` adjustment, and an offline Hargreaves–Samani (`0.408 × Ra`) fallback.
2. **Strict Salinity Metric Separation**: Explicitly distinguishes irrigation water conductivity (`ECw`), laboratory saturated-paste extract (`ECe`), and bulk soil sensor readings (`EC_bulk`), with $25^\circ\text{C}$ temperature standardization (Sheets & Hendrickx, 1995) and dielectric sensor validity checks (Hilhorst, 2000).
3. **Conservative Leaching & Drainage Checks (`FAO-29` / `FAO-61`)**: Compares grower fixed baseline (`S0`), pure ET-matched (`S1`), and salinity-aware (`S2`) schedules along an interactive water–salinity frontier, incorporating hyper-saline feasibility guards and poor-drainage waterlogging caps.
4. **Honest Conditional ML & Traceability**: Gates supervised forecasting strictly on audited longitudinal `ECe` time series (benchmarked against naive persistence under chronological/farm-grouped block splits), badges all data provenance, and exports SHA-256 hash-stamped bilingual (`en` / `ar`) rationale reports.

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
├── README.md                                               # Project overview & team index
└── badr/                                                   # Badr: Scientific research, models & agent plan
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
