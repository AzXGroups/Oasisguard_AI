# OasisGuard AI — Scientific Validation Report

**Date**: 2026-12-18  
**Release / Target**: `v0.8.1` (Production FastAPI PWA — Phases A, B, C, D Historical 2025 Simulation, Virtual Field Station Prototype & Submission Hardening; rollback tags `v0.8.0` @ `992079a` and `rollback/v0.7.1-e7db926` @ `e7db926` preserved)  
**Scope Distinction**: This report explicitly separates **(1) Equation Verification**, **(2) Model / Screening Validation**, **(3) Genuine Usability Testing**, and **(4) Pending Field Validation**.

---

## 1. Evidence & Validation Hierarchy

| Validation Layer | Status | What Is Verified vs. What Is Not |
| :--- | :---: | :--- |
| **1. Equation Verification** | ✅ Verified | Algebraic and numerical alignment against published FAO-56, FAO-29 Rev. 1 (Tables 3 & 4), Maas & Hoffman (1977), Rhoades (1974), Keller & Bliesner (1990), Hargreaves & Samani (1985), and USDA Handbook No. 60. |
| **2. Model & Screening Validation** | ✅ Verified | Deterministic monotonicity, target numerical inversion accuracy & infeasibility, efficiency consistency, actual measurement timestamps, rainfall provenance, real-farm vs. synthetic evidence gating, vectorized Monte Carlo reproducibility/monotonicity, calculated Phase C decision-sensitivity measurement intelligence (non-EVPI), 365-day 2025 Liwa ERA5 historical simulation, simulated Virtual Field Station guardrails (bulk EC ≠ lab `ECe`), and recommendation/Copilot/TTS guardrails (**`222 / 222`** automated tests across Pytest + 3-browser Playwright). |
| **3. Genuine Usability Testing** | ✅ Documented (Qualitative) | 3 genuine external qualitative reviews recorded in [`docs/usability_results_template.md`](docs/usability_results_template.md): Milestone 3 engineering reviewers (`U01` Environmental engineer; `U02` Engineering student — UI clarity improvements implemented in EN/AR) and `U03` (18 Dec 2026, external reviewer with practical farming experience — qualitative strengths, summer/saline calibration reality check, and future feature suggestions recorded with no implementation claimed). Numerical ratings/timings were not collected and are not fabricated; blank template in [`docs/USABILITY_TESTING_TEMPLATE.md`](docs/USABILITY_TESTING_TEMPLATE.md). |
| **4. Field Agronomic & Hardware Validation** | ⏳ Pending | **Not yet performed.** Site-specific Al Dhafra calibration of `Kc`, application efficiency / distribution uniformity, subsurface drainage, transient root-zone salt dynamics, assumed uncertainty distributions, ESP32 sensor calibration (`docs/iot_hardware_architecture.md`), and date palm yield outcomes remain pending. |

---

## 2. Verified Equations & Reference Alignment

| Module / Quantity | Implemented Formula | Primary Reference | Verification Status |
| :--- | :--- | :--- | :--- |
| **Crop Evapotranspiration** | `ETc = Kc × ET0` (single coefficient) | Allen et al. (1998), FAO-56 Ch. 6 | Verified |
| **Net Irrigation Depth** | `In = max(0, ETc − Pe)` | Allen et al. (1998), FAO-56 | Verified (`ΔS = 0` documented; model precip never auto-subtracted) |
| **Gross Depth & Volume** | `Ig = In / (Ea × (1 − LF))`, `L = Ig × A_m2` | FAO-56 / FAO-29 | Verified (`1 mm × 1 m² = 1 L`) |
| **Offline `ET₀` Fallback** | `ET0 = 0.0023 × (Ra / 2.45) × (Tmean + 17.8) × √(Tmax − Tmin)` | Hargreaves & Samani (1985); FAO-56 Eq. 21–25, Eq. 50 | Verified (<0.05% vs `0.408·Ra`) |
| **Leaching Req. (Conventional)** | `LR = ECw / (5 × ECe_t − ECw)` | Rhoades (1974); Ayers & Westcot (1985), FAO-29 Rev. 1 | Verified (preserved as reference) |
| **Leaching Req. (High-Frequency)** | `LR = ECw / (2 × ECe_max)` | Ayers & Westcot (1985), FAO-29; Keller & Bliesner (1990) | Verified (preserved as reference) |
| **Steady-State Root-Zone `ECe_ss`** | `ECe_ss = ECw × [mean_{u ∈ {0,0.4,0.7,0.9,1.0}} 1/(1 − u(1 − LF))] / 2` | Ayers & Westcot (1985), FAO-29 Rev. 1, Table 3 (40-30-20-10) | Verified |
| **Target-Based Numerical Inversion** | Monotone bisection solving `ECe_ss(ECw, LF) < ECe_target` on `[max(LF_min, LR), LF_max]` | Numerical inverse of FAO-29 Table 3 closure | Verified (Phase A; respects `LR`, `LF_max = 0.45`, and infeasibility) |
| **Theoretical Relative Yield Potential** | `Yr = max(0, min(100, 100 − 3.6 × (ECe − 4.0)))` at `4.0`, `6.8`, `10.9 dS/m` | Maas & Hoffman (1977); FAO-29 Table 4 | Verified (**screening comparison only; NOT a yield forecast**) |
| **EC25 Temperature Correction** | `EC25 = ECt / (1 + 0.02 × (T − 25))` | USDA Handbook No. 60; FAO-29 | Verified (linear 2%/°C screening model) |

---

## 3. Phase A Scientific Consistency Refinements (`dev/v0.8-phase-a`)

1. **Preserved FAO Reference Formulas & Target-Based Candidate (`S2_target`)**:
   - Both conventional (`LR = ECw / (5 × ECe_t − ECw)`) and high-frequency drip (`LR = ECw / (2 × ECe_max)`) formulas remain preserved as reference comparisons (`reference_leaching_comparison`).
   - Added `invert_steady_state_ece()` and candidate `S2_target`, solving `steady_state_ece(ECw, LF) < 4.0 dS/m` via exact monotone bisection on `[max(min_operational_lf, LR), max_operational_lf]` (`0.01..0.45`).
   - When `ECw` is too saline to meet `ECe_t = 4.0 dS/m` within `LF <= 0.45` (e.g., `ECw = 6.0` gives `ECe_ss(6.0, 0.45) ≈ 4.87 dS/m > 4.0`, and `ECw = 10.0` gives `≈ 8.11 dS/m > 4.0`), `target_inversion["feasible"]` is explicitly `False` (`infeasibility_reason = "target_infeasible_within_operational_lf_cap"`) and `S2_target` is omitted.
2. **Localized Drip vs. Uniform `40-30-20-10` Limitation**:
   - Documented explicitly in code (`LOCALIZED_DRIP_LIMITATION`), API responses, Optimization Lab UI (EN/AR), downloadable reports, and Copilot context: high-frequency drip emitters maintain high moisture near the emitter core while pushing salts toward the wetted-bulb perimeter, whereas the 1-D uniform `40-30-20-10` extraction profile averages salt concentration uniformly across all depth quarters.
   - Consequently, evaluating drip `S2` through the uniform `40-30-20-10` closure is intentionally conservative and triggers agronomic review rather than silent approval.
3. **Theoretical Maas-Hoffman Relative Yield-Potential Comparisons (`4.0`, `6.8`, `10.9 dS/m`)**:
   - Added `maas_hoffman_relative_yield_potential()` and `build_yield_potential_comparisons()` comparing FAO-29 Table 4 thresholds: `4.0 dS/m` (100% — conservative default target), `6.8 dS/m` (~90% — strictly exploratory & review-only), and `10.9 dS/m` (~75% — strictly exploratory & review-only).
   - Alternative yield-loss targets (`6.8`, `10.9 dS/m`) always enforce `exploratory_only = True`, `expert_review_required = True`, `actionable = False`, never relax recommendation gating, and are never presented as actual crop yield forecasts.
4. **Consistency & Evidence Fixes**:
   - **Application efficiency**: Added `resolve_application_efficiency()` across `salinity_rules.py`, `frontier.py`, and `scenarios.py`; synchronized `evaluate_tradeoff_frontier` so volume computation and `assess_salt_risk` always use identical efficiency; aligned `app.py` saved-farm default fallback with `config/thresholds.yaml` (`default_application_efficiency = 80.0`, `verified: false`).
   - **`insufficient_evidence` classification**: Fixed the evidence-gate gap where `has_ecw=True` + low `ECe` + missing water balance (`applied_l=None` or `etc_l=None`) previously fell through as `low` risk; now classified as `insufficient_evidence` with `missing_water_balance` and `expert_review_required = True`. Moderate measured soil `ECe` (`[4.0, 6.8)`) without `ECw` now preserves `moderate` stress visibility while flagging `missing_ecw` and `expert_review_required = True`.
   - **Actual measurement timestamp handling**: Added `measured_at` to `SalinityInput` and allowed `SalinityReading.timestamp = None`; `services.py` no longer fabricates `datetime.now()` for undated readings, and `_is_recent()` returns `False` for missing or future timestamps while safety-first flagging undated readings `>= ece_90`.
   - **Rainfall provenance**: Exposed structured `input_provenance["rainfall"]` (`effective_rain_mm_per_day`, `rain_origin`, `effective_rain_threshold_mm`, `below_screening_threshold`, `weather_model_precip_auto_subtracted: false`) in API responses, Water Intelligence UI, reports, and Copilot context.
   - **Real-farm vs. synthetic demonstration separation**: `select_recommendations()` now strictly separates `advisory_context = "synthetic_demonstration"` from `"real_farm_advisory"`. For real farms (`scenario_origin != "synthetic_demonstration"`), no irrigation alternative may be classified as `"actionable"` when recent laboratory soil `ECe` (`missing_recent_soil_ece`) or confirmed subsurface drainage evidence (`missing_drainage_evidence`) is absent.

---

## 3B. Phase B — Uncertainty-Aware Decision Engine (`uncertainty.py`)

- **Reproducible Vectorized Monte Carlo (`np.random.default_rng(seed)`)**: Evaluates all fixed irrigation candidates (`S0`, `S1`, `S2`, `S2_target`, and fixed frontier volumes) simultaneously against identical shared sampled arrays (`ECw`, `ET0`, `Kc`, application efficiency — Common Random Numbers), guaranteeing monotonic behavior and bit-for-bit reproducibility.
- **Explicitly Uncalibrated Screening Distributions (`field_calibrated: False`)**:
  - `ECw`: truncated Normal (`±15%` relative SD, clipped `[0, 2.5 × ECw]`).
  - `ET0`: truncated Normal (`±12%` relative SD, clipped `[0, 2.5 × ET0]`).
  - `Kc`: Uniform `[max(0.05, Kc − 0.10), min(1.50, Kc + 0.10)]`.
  - Application efficiency: asymmetric Uniform `[max(35%, Ea − 7.5%), min(98%, Ea + 5.0%)]`.
- **Assumed Constraint Satisfaction Rates ≠ Empirical Probabilities**: Every API response, UI panel, report, and Copilot context explicitly states that constraint satisfaction fractions, water-demand failure rates, salinity exceedance rates, and `p05–p95` `ECe_ss` bands reflect **assumed screening distributions** under a steady-state model — NOT empirically validated field probabilities.
- **Guardrail Preservation**: Monte Carlo satisfaction rates **never** relax deterministic specialist-review gates. Missing recent soil `ECe`, unconfirmed subsurface drainage, elevated measured `ECe`, uncalibrated bulk sensors, and water reductions raising median modeled `ECe` keep `specialist_review_required = True` and `actionable = False`, strictly separating `min_water_robust_alternative` (modeled feasibility) from actionable advice.

---

## 3C. Phase C — Measurement Intelligence (`measurement_intelligence.py`)

- **Calculated Decision-Sensitivity Ranking (Never Hardcoded)**: Uses identical Common-Random-Numbers samples from Phase B and evaluates counterfactuals holding each uncertain parameter (`ECw`, `ET₀`, `Kc`, application efficiency) fixed at its nominal value while leaving the other three uncertain. Ranks inputs strictly by calculated `feasibility_unlocked`, `robust_volume_reduction_l`, `satisfaction_gain_pct`, and `ece_band_width_reduction_ds_m`.
- **Blocking Evidence Gaps Prioritized Separately**: Missing `ECw`, missing/undated/stale lab soil `ECe`, uncalibrated `EC_bulk`, and unconfirmed real-farm drainage are surfaced first as blocking gaps before continuous parameter refinement.
- **No Formal EVPI Claim (`formal_evpi_claimed: False`)**: Explicitly discloses that decision-sensitivity ranking is NOT a formal Expected Value of Perfect Information (EVPI) calculation because no empirical prior, observation noise model, or farm economic utility function has been calibrated.
- **Plain-Language Farmer Guidance**: Translates the highest-priority missing measurement or top sensitivity parameter into simple English and Arabic guidance on Farm Dashboard Home (with optional browser-native Web Speech read-aloud).

---

## 3D. Phase D — Historical Al Dhafra Weather Simulation (`historical_simulation.py`)

- **Verified Historical Archive (`data/historical/al_dhafra_liwa_2025.json`)**:
  - **Location**: Liwa Oasis (Mezaira'a), Al Dhafra Region, Abu Dhabi, UAE (requested `23.1333° N, 53.7833° E`; resolved ERA5 grid `23.163443° N, 53.81152° E`, elevation `101.0 m`, timezone `Asia/Dubai`).
  - **Period & Completeness**: Full calendar year `2025-01-01` to `2025-12-31` (**365 consecutive days**, `0` missing values, canonical SHA-256 checksum `565d25128b0e2e58...`).
  - **Source & Attribution**: Open-Meteo Historical Weather API (ERA5 / ERA5-Land reanalysis; `Weather data by Open-Meteo.com (CC BY 4.0); Copernicus C3S / ECMWF`).
  - **Observed Reanalysis Climatology (2025)**: Annual `ET₀ = 2,540.6 mm` (mean `6.96 mm/day`, range `2.02–13.28 mm/day`); Winter mean `4.05 mm/day` (`Tmax` `25.70 °C`), Spring `8.26 mm/day` (`37.89 °C`), Summer `9.35 mm/day` (`44.72 °C`), Autumn `6.10 mm/day` (`36.79 °C`); total model precipitation `21.2 mm` (reported for meteorological context only; never auto-subtracted as effective rainfall).
  - **Missing-Data Policy**: Missing values are preserved as `null` and counted explicitly; missing `ET₀` with valid `Tmax`/`Tmin` falls back to Hargreaves–Samani (1985) labeled `hargreaves_fallback`; days lacking both are excluded and counted in `missing_weather_days` (never fabricated as zero).
- **Comparative Multi-Policy Results (Synthetic 50-Palm Block: `1,000 m²`, `Kc = 0.9`, `Ea = 85%`, Drip, `seed = 42`, `500` MC samples/day)**:
  - **Normal Fixed Baseline (`8,000 L/day`, `ECw = 2.5 dS/m`)**: Fixed baseline uses `2,920.0 m³/yr` (`58.4 m³/palm/yr`) but suffers **`163` water-demand failure days** and **`204` steady-state salinity exceedance days** (over-watering in winter `720.0 m³` vs. `537.5 m³` robust, while severely under-watering in spring/summer). Crop-only (`S1`) uses `2,690.0 m³/yr` with `0` water failures but **`365/365` steady-state salinity exceedances** (`LF = 0`). Uncertainty-aware robust scheduling uses `3,744.4 m³/yr` (`+28.23%` vs. the under-irrigated flat baseline) to eliminate all water-demand and steady-state salinity failures (`0` failures).
  - **Excess Fixed Baseline (`12,000 L/day`, `ECw = 2.5 dS/m`)**: Fixed baseline uses `4,380.0 m³/yr` (`87.6 m³/palm/yr`) with `13` peak-summer water-demand failures and `53` salinity exceedances. Uncertainty-aware robust scheduling (`3,744.4 m³/yr`) achieves **`14.51%` modeled annual water reduction (`635.6 m³/yr` less)** — including `50.2%` lower winter demand — while reducing both water-demand and steady-state salinity failures to `0`.
  - **High Salinity (`8,000 L/day`, `ECw = 10.0 dS/m`)**: All **`365/365` days are `withheld_infeasible`** (`ECe_ss(10.0, 0.45) ≈ 8.11 > 4.0 dS/m`). Modeled annual volume and savings percentages are explicitly returned as `None` (baseline-fallback total `2,920.0 m³/yr`), never misreporting withheld days as `0 L/day` savings.
- **Critical Scientific Limitations & Guardrails**:
  - **Advisory-Only Consistency**: Aggregate governance, every individual daily timeline record (`365/365`), and every visual farm frame consistently enforce `advisory_only = True`, `specialist_review_required = True`, and `actionable = False`.
  - **Honest Non-Finite Quantiles (`uncertainty.py`)**: Full-sample order-statistic quantiles retain `+inf` (zero drainage with `ECw > 0`) at the upper tail and report `null` + `*_unbounded = true` (strictly valid RFC 8259 JSON) alongside `non_finite_ece_fraction` and explicitly labeled conditional `finite_only_*` percentiles.
  - **Complete-Year vs. Incomplete-Period Accounting**: Full-year `annual_volume_*` and annual `water_difference_vs_baseline_pct` are populated only when `evaluated_days >= 365` and `missing_weather_days == 0`; incomplete archives report `period_*` metrics and set annual totals to `None`.
  - **Identical Shared-MC Evaluation Across All Policies**: Fixed Baseline (`S0`), Crop-Only (`S1`), and Uncertainty-Aware (`Phase B`) policies are all evaluated on identical daily CRN Monte Carlo samples, explicitly separating nominal failure-day counts (`nominal_water_demand_failure_days`, `nominal_salinity_exceedance_days`) from mean assumed Monte Carlo constraint satisfaction fractions (`S1`: `365/365` nominal salinity failures vs. `~16.8%` assumed MC satisfaction when sampled `ETc < nominal ETc`).
  - **Not a Transient Soil-Salinity Trajectory**: Daily `ECe_ss` values are independent FAO-29 steady-state screening estimates for each day's weather, NOT a validated dynamic/transient root-zone salt balance (`steady_state_not_transient_trajectory = True`).
  - **Drainage & Downstream Salt Fate**: Assumes unobstructed subsurface drainage below the root zone; actual site drainage capacity, hardpan/waterlogging risk, and downstream fate of saline leachate are unmodeled limitations.
  - **Provenance Separation**: Weather reanalysis (`weather_model_reanalysis`), synthetic or user-entered farm parameters (`synthetic_demonstration` / `measured`), and modeled outcomes (`calculated_modeled_screening`) are strictly separated, and specialist-review gates remain preserved.

---

## 4. Independent Hand-Calculated Numerical Benchmarks

All benchmarks in `tests/test_v06_validation.py`, `tests/test_v061_frontier_gating.py`, and `tests/test_v080_phase_a_scientific.py` are automated and pass:

1. **Drip `S2` Salinity Benchmark (`ECw = 6.0 dS/m`)**:
   - `LR_drip = 6.0 / (2 × 32.0) = 6 / 64 = 0.09375` (`9.375%`).
   - 5-point `40-30-20-10` ratios: `1.00000`, `1.56863`, `2.73504`, `5.42373`, `10.66667` → `X = mean / 2 = 2.139400`.
   - Modeled `ECe_ss = 6.0 × 2.139400 = 12.8364 dS/m ≈ 12.84 dS/m` (`high` risk). Verified to `1e-12` relative tolerance.
2. **Golden Case (FAO-56 + FAO-29)**:
   - `A = 10,000 m²`, `ET0 = 8.0 mm/day`, `Kc = 0.9`, `Pe = 0`, `Ea = 90%`, `ECw = 6.0 dS/m`.
   - `ETc = 7.2 mm/day` → `S1 = 80,000.0 L/day`; **Flood/Basin** `LR = 6/14` → `S2 = 140,000.0 L/day`; **Drip** `LR = 6/64` → `S2 = 88,275.86 L/day`.
3. **FAO-29 Table 3 Concentration Factors (`X = ECe / ECw`)**:
   - Computed `40-30-20-10` factors match published FAO-29 Table 3 within `<= 0.06` across `LF = 0.05` (`3.25` vs `3.2`) through `LF = 0.50` (`0.76` vs `0.8`).
4. **Target Inversion Benchmarks (`ECe_t = 4.0 dS/m`, `LF_max = 0.45`)**:
   - `ECw = 2.5 dS/m` → `LF ≈ 0.1494`, `ECe_ss = 4.00 dS/m` (`strict_below` `< 4.0`), `daily_liters ≈ 7,469 L/day` (at `net = 5,400 L/day`, `Ea = 85%`).
   - `ECw = 6.0 dS/m` → `ECe_ss(6.0, 0.45) ≈ 4.87 dS/m > 4.0` → operationally infeasible (`S2_target` omitted).
   - `ECw = 10.0 dS/m` → `4.0` and `6.8 dS/m` infeasible within `LF <= 0.45`; `10.9 dS/m` invertible only as exploratory/review-only; `recommendation_status` remains `"none_feasible"`.
5. **Maas-Hoffman Piecewise-Linear Benchmarks (`a = 4.0 dS/m`, `b = 3.6 %/(dS/m)`)**:
   - `4.0 dS/m → 100.0%`; `6.8 dS/m → 89.92%`; `10.9 dS/m → 75.16%`; `17.9 dS/m → 49.96%`; `32.0 dS/m → 0.0%`.

---

## 5. Intentionally Changed Test Expectations (Scientific Justification)

| Test | Previous Expectation (v0.7.1) | Updated Expectation (v0.8 Phase A) | Scientific Justification |
| :--- | :--- | :--- | :--- |
| `tests/test_v061_frontier_gating.py::test_actionable_frontier_recommendation_when_baseline_under_irrigated` | `recommended_candidate_id.startswith("Frontier")` (`Frontier (LF=5%)`, `~6,687 L/day`) | `recommended_candidate_id == "S2_target"` (`LF ≈ 4.84%`, `~6,676 L/day`), while verifying `Frontier` points remain in `feasible_alternatives` | Introducing exact numerical inversion of the steady-state `ECe` closure (`S2_target`) solves for the minimum leaching fraction keeping `ECe_ss < 4.0 dS/m` (`LF ≈ 4.84%`), which is strictly lower volume and more exact than the coarse 20-point grid approximation (`LF = 5%`). All safety guardrails (`low` risk, `expert_review_required == False`, crop demand met) remain identical. |

---

## 6. Assumptions & Limitations

1. **Steady-State Assumption**: `ECe_ss` assumes long-term salt mass equilibrium with no rainfall dilution, mineral precipitation/dissolution, or transient root-zone salt storage.
2. **Drip vs. Uniform Leaching Profile**: High-frequency drip `LR = ECw / (2 × ECe_max)` targets moisture near the emitter bulb; evaluating a low drip `LF` through the uniform `40-30-20-10` profile yields higher conservative `ECe_ss`, triggering agronomic review rather than silent approval.
3. **Single Crop Coefficient (`Kc`)**: Dual evaporation/transpiration (`Kcb + Ke`) and cultivar-specific seasonal curves (e.g., Al-Muaini et al., 2019) are not auto-assigned; `Kc` is user-supplied.
4. **Application Efficiency Separation**: Screening assumes `(1 − Ea)` losses do not percolate uniformly as root-zone leaching, while actual subsurface drainage and distribution uniformity remain unmeasured.
5. **No Field Impact or Yield Forecast Claims**: All scenarios, weather inputs, and Maas-Hoffman relative yield-potential tables are advisory screening comparisons only; no field water savings, soil remediation, or crop yield forecasts are claimed or fabricated.
6. **OasisGuard Copilot (LLM Explanation Boundary)**: The assistant (`backend/app/copilot.py`) performs **no** independent agronomic calculations and has **no** write access to sensors, valves, or ML predictions. It explains deterministic outputs only, is prevented from overriding `recommendation_status` or `expert_review_required`, blocks unverified water-savings and yield-forecast claims, and defaults to offline deterministic templates when API credentials or connectivity are absent.
