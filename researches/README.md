# OasisGuard Researches — Verified Scientific Research, Agricultural Models & Master Agent Plan

This directory contains the audited scientific literature foundation, verified mathematical model specifications (`EQ-01`–`EQ-10`), generated analytical figures, 9-page typeset PDF dossier, and the **v3.0.1 Multi-Agent Master Execution Plan** for **OasisGuard AI**.

---

## Contents

- [`spec/agent/plan.md`](spec/agent/plan.md) — **Multi-Agent Master Execution Plan (v3.0.1)**: 4-role parallel agent architecture (Coordinator + Agents A, B, C), guardrails `G1`–`G7`, canonical Pydantic v2 schemas, reconciled Python module signatures, pre-verified `thresholds.yaml` seed constants, TDD golden cases (`6 dS/m` and `15 dS/m`), and 12–19 December execution gates.
- [`docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) — **Finalized 15-Page Scientific Research Dossier (PDF)**: Ready-to-read academic reference compiled from verified equations, scenario reconciliation, and 300-DPI figures (base draft also retained at [`docs/OasisGuard_AI_Scientific_Research_Dossier.pdf`](docs/OasisGuard_AI_Scientific_Research_Dossier.pdf)).
- [`docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](docs/OasisGuard_AI_Numerical_Verification_Report.pdf) — **Numerical Verification Report (PDF)**: Equation-by-equation numerical verification against `FAO-56`, `FAO-29`, and benchmark cases.
- [`docs/scientific_research.md`](docs/scientific_research.md) — **Markdown Research Dossier**: Complete derivations, operational bounds, traceability matrix, and 23 verified citations with DOIs/ISBNs.
- [`docs/figures/`](docs/figures/) — Reproducible 300-DPI plots generated directly from the verified equations.
- [`scripts/generate_research_figures.py`](scripts/generate_research_figures.py) & [`scripts/build_research_pdf.py`](scripts/build_research_pdf.py) — Deterministic figure and PDF build scripts.

---

## Key Validated Takeaways

### 1. Local Al Dhafra / UAE Context & Empirical Benchmarks
- **Liwa Hydrogeology**: Intensive extraction thins Liwa's freshwater lens and causes saline upconing, accelerating root-zone salt accumulation under high evaporative demand (*Fragaszy & McDonnell, 2017, IWMI Report 15*).
- **UAE Date Palm Water Use & Salinity Trials**:
  - **Al-Muaini et al. (2019a, `'Lulu'` cultivar, *Agric. Water Manage.* 211)**: Peak summer `ETc` dropped from `190 L/palm/day` at `5 dS/m` to `130 L/palm/day` at `15 dS/m` due to osmotic stress, vs. conventional fixed schedules up to `275 L/palm/day`.
  - **Al-Muaini et al. (2019b, 10 commercial Abu Dhabi farms, *Agric. Water Manage.* 223)**: Median tree consumption was `70 kL/palm/year` (`ETc = 0.95 × LI × ET0`), recommending `1.5 × ETc` (25% safety + 25% leaching) under Abu Dhabi Law No. 5.
- **Crop Salt Tolerance (*Maas & Hoffman, 1977; FAO-29 Table 4*)**: Date palm saturation-extract threshold `ECe,t = 4.0 dS/m` (100% potential) with linear slope `b = 3.6% per dS/m` (`6.8 / 10.9 / 17.9 / 32.0 dS/m` at `90% / 75% / 50% / 0%` relative potential).

### 2. Sensor Physics & Strict EC Metric Isolation (`Guardrail G1`)
- **`ECw`, `ECe`, and `EC_bulk` Are Physically Non-Interchangeable** (*Corwin & Lesch, 2005; FAO-57*).
- **Hilhorst (2000) Bulk Sensor Boundary (`EQ-10`)**: Standard dielectric conversion (`σ_p = ε_p σ_b / (ε_b − ε_{b=0})`) is only valid for volumetric moisture `θ ≥ 10%` and pore-water `σ_p ≤ 3.0 dS/m`. Hyper-arid UAE sandy soils irrigated with `5–15 dS/m` water routinely exceed both limits, requiring strict isolation of uncalibrated `EC_bulk` from `ECe`.
- **Mandatory `25 °C` Temperature Standardization (`EQ-05`)**: Uses **Sheets & Hendrickx (1995)** (`f_T = 0.4470 + 1.4034 exp(−T / 26.815)`); uncompensated `40 °C` summer topsoil inflates EC readings by **~31%**.

![Verified Salinity Physics Curves](docs/figures/fig1_salinity_physics.png)

### 3. Verified Demand, Leaching & Domain Safety Models (`EQ-01`–`EQ-09`)
- **FAO-56 Demand & Unit Guards (`EQ-01`–`EQ-03`)**: `ETc = Kc × ET0` (`1 mm × A m² = A L`), FAO-56 Eq. 62 arid `Kc` adjustment (`0.95 → ~1.14` in Al Dhafra summer), and Hargreaves–Samani offline `ET0` fallback guarded by the `0.408` (`MJ m⁻² d⁻¹ → mm d⁻¹`) conversion factor.
- **Exact 5-Point FAO-29 Root-Zone Concentration (`EQ-08`)**: Implements the exact 40–30–20–10 five-point factor `X(LF)` (`3.25, 2.05, 1.59, 1.33, 1.04` at `LF = 0.05..0.30`), matching FAO-29 Table 3 directly.
- **Hyper-Saline & Poor-Drainage Caps (`EQ-04`, `EQ-06`)**:
  - Caps effective leaching at `lr_max_cap = 0.50` and raises `unfeasible_target_ece` (`expert_review_required = True`) when wells like `15 dS/m` make a `4.0 dS/m` target physically unfeasible—preventing division-by-zero or negative irrigation volumes.
  - Caps leaching expansion on poorly drained soils (`lr_poor_drainage_cap = 0.15`) per **FAO-61 (Tanji & Kielen, 2002)** and frames steady-state `LR` as a conservative upper bound per **Letey et al. (2011)**.

![Water-Salinity Trade-Off Frontier](docs/figures/fig2_tradeoff_frontier.png)

### 4. Validation & Anti-Leakage Protocol
- **Conditional ML Gate**: Supervised models run only if audited datasets pass all 5 `GO` criteria; otherwise the physics/rules engine runs standalone.
- **Block Cross-Validation & Metrics**: Enforces chronological and farm-grouped block splits (**Roberts et al., 2017**), paired **MAE + RMSE** (**Chai & Draxler, 2014**), skill/bias checks (**Moriasi et al., 2007**), and a mandatory **naive persistence baseline**.

---

## Reproducing Figures & PDF

```bash
# 1. Regenerate 300-DPI figures from verified equations
python3 researches/scripts/generate_research_figures.py

# 2. Rebuild the PDF dossier via WeasyPrint
uv run --with weasyprint --with markdown python researches/scripts/build_research_pdf.py
```
