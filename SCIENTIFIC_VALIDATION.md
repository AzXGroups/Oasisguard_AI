# OasisGuard AI — Scientific Validation Report

**Date**: 2026-12-13  
**Version**: v0.7.1  
**Status**: Verified against published FAO-56, FAO-29 Rev. 1, Maas-Hoffman (1977), Rhoades (1974), and Hargreaves-Samani (1985) references. **Field agronomic validation in Al Dhafra remains pending.**

---

## 1. Verified Equations & Reference Alignment

| Module / Quantity | Implemented Formula | Primary Reference | Verification Status |
| :--- | :--- | :--- | :--- |
| **Crop Evapotranspiration** | `ETc = Kc × ET0` (single coefficient) | Allen et al. (1998), FAO-56 Ch. 6 | Verified |
| **Net Irrigation Depth** | `In = max(0, ETc − Pe)` | Allen et al. (1998), FAO-56 | Verified (`ΔS = 0` assumption documented) |
| **Gross Depth & Volume** | `Ig = In / (Ea × (1 − LR))`, `L = Ig × A_m2` | FAO-56 / FAO-29 | Verified (`1 mm × 1 m² = 1 L`) |
| **Offline `ET₀` Fallback** | `ET0 = 0.0023 × (Ra / 2.45) × (Tmean + 17.8) × √(Tmax − Tmin)` | Hargreaves & Samani (1985); FAO-56 Eq. 21–25, Eq. 50 | Verified (`Ra/2.45 = 0.40816·Ra` vs `0.408·Ra`, <0.05% diff) |
| **Leaching Req. (Conventional)** | `LR = ECw / (5 × ECe_t − ECw)` | Rhoades (1974); Ayers & Westcot (1985), FAO-29 Rev. 1 | Verified |
| **Leaching Req. (High-Frequency)** | `LR = ECw / (2 × ECe_max)` | Ayers & Westcot (1985), FAO-29; Keller & Bliesner (1990) | Verified |
| **Steady-State Root-Zone `ECe_ss`** | `ECe_ss = ECw × [mean_{u ∈ {0,0.4,0.7,0.9,1.0}} 1/(1 − u(1 − LF))] / 2` | Ayers & Westcot (1985), FAO-29 Rev. 1, Table 3 (40-30-20-10 uptake) | Verified |
| **EC25 Temperature Correction** | `EC25 = ECt / (1 + 0.02 × (T − 25))` | USDA Handbook No. 60; FAO-29 | Verified (linear 2%/°C screening model) |

---

## 2. v0.6.1 Frontier Evaluation, Baseline Salinity & Recommendation Gating

Following independent review of v0.6, the decision and screening engine (`frontier.py`, `scenarios.py`, `services.py`) was refined to close four scientific integrity gaps:

1. **Full Trade-Off Frontier Evaluation (`evaluate_tradeoff_frontier`)**:
   - Rather than restricting feasibility screening to `S1` and `S2`, every candidate point across the `LF = 0.05..0.45` frontier is evaluated through `assess_salt_risk`, crop demand coverage (`infiltrated >= net_demand_l`), and the H2 baseline salinity trade-off check.
   - Example: under **Normal conditions** (`ECw = 2.5 dS/m`, `drip`, `S0 = 8,000 L/day`), `S1` (`LF = 0`, `high`) and `S2` (`drip LR = 3.9%`, `ECe_ss = 9.67 dS/m`, `high`) are both unsafe and excluded, while the frontier correctly identifies `LF >= ~15.5%` (`~7,521+ L/day`, `ECe_ss <= 3.88 dS/m`) as potentially feasible.
2. **Respecting `expert_review_required` & Distinction of Recommendations (`select_recommendations`)**:
   - **Potentially Feasible Modeled Alternatives** (`feasible_alternatives`, `best_feasible_alternative`): options satisfying `risk.level == "low"`, positive crop water demand coverage, feasible `LR`, and required `ECw` evidence.
   - **Actionable Recommendations** (`actionable_recommendation`, `recommended_candidate_id`): issued **only** when a feasible option also has `expert_review_required == False` (e.g., it does not reduce water while raising modeled `ECe` vs. baseline, baseline is known, and no blocking review triggers exist).
   - When all feasible options require agronomic review (e.g., cutting water from `8,000` to `7,521 L/day` raises modeled `ECe_ss` from `3.27` to `3.88 dS/m`), `recommendation_status` is set to `"feasible_requires_review"` and `recommended_candidate_id` remains `None`.
   - When an under-irrigated baseline (`S0 = 6,000 L/day`, zero drainage, `high` risk) is evaluated with `ECw = 1.2 dS/m` (`drip`), `S1` and `S2` remain unsafe under uniform `40-30-20-10` screening while `Frontier (LF=5%)` (`~6,687 L/day`, `ECe_ss = 3.90 dS/m`, `low` risk, no H2 conflict) is identified as `"actionable"`.
3. **Baseline (`S0`) Modeled Salinity (`assess_baseline_schedule`)**:
   - When `baseline_daily_liters > 0`, `net_demand_l > 0`, and `ECw` are available, `S0`'s achieved leaching fraction `LF_S0` and modeled `ECe_ss` are computed and displayed alongside `S1`/`S2`, explicitly tagged with assumptions (steady-state `40-30-20-10` uptake, `applied * efficiency = infiltrated`, unmeasured subsurface drainage).
   - When inputs are insufficient (e.g. `ECw` absent or `baseline = 0`), `S0` is marked `insufficient_evidence` with `ECe_ss = None`.

---

## 3. Independent Hand-Calculated Benchmark Tests

All benchmarks in `tests/test_v06_validation.py` and `tests/test_v061_frontier_gating.py` are automated and pass:

1. **Golden Case (FAO-56 + FAO-29)**:
   - `A = 10,000 m²`, `ET0 = 8.0 mm/day`, `Kc = 0.9`, `Pe = 0`, `Ea = 90%`, `ECw = 6.0 dS/m`.
   - `ETc = 7.2 mm/day` → `S1 = 80,000.0 L/day`; **Flood/Basin** `LR = 6/14` → `S2 = 140,000.0 L/day`; **Drip** `LR = 6/64` → `S2 = 88,275.86 L/day`.
2. **FAO-29 Table 3 Concentration Factors (`X = ECe / ECw`)**:
   - Computed `40-30-20-10` factors match published FAO-29 Table 3 within `<= 0.06` across `LF = 0.05` (`3.25` vs `3.2`) through `LF = 0.50` (`0.76` vs `0.8`).
3. **Baseline Salinity & Gating Benchmarks**:
   - `Normal conditions` (`S0 = 8,000 L/d`, `Ea = 85%`, `net = 5,400 L/d`, `ECw = 2.5 dS/m`): `infiltrated = 6,800 L/d`, `LF = 1400/6800 = 0.2059`, `ECe_ss ≈ 3.27 dS/m` (`low`).
   - `High salinity` (`ECw = 10.0 dS/m`), zero crop demand (`Pe >= ETc`), or bulk-sensor-only inputs (`EC_bulk`): `feasible_alternatives = []`, `recommended_candidate_id = None`, `recommendation_status = "none_feasible"`.

---

## 4. Assumptions & Limitations

1. **Steady-State Assumption**: `ECe_ss` assumes long-term salt mass equilibrium with no rainfall dilution, mineral precipitation/dissolution, or transient root-zone salt storage.
2. **Drip vs. Uniform Leaching Profile**: High-frequency drip `LR = ECw / (2 × ECe_max)` targets moisture near the emitter bulb; evaluating a low drip `LF` through the uniform `40-30-20-10` profile yields higher `ECe_ss`, triggering agronomic review rather than silent approval.
3. **Single Crop Coefficient (`Kc`)**: Dual evaporation/transpiration (`Kcb + Ke`) and cultivar-specific seasonal curves (e.g., Al-Muaini et al., 2019) are not auto-assigned; `Kc` is user-supplied.
4. **Application Efficiency Separation**: Screening assumes `(1 − Ea)` losses do not percolate uniformly as root-zone leaching, while actual subsurface drainage and distribution uniformity remain unmeasured.
5. **No Field Impact Claims**: All scenarios and weather inputs are advisory decision-support comparisons; no field water savings, soil remediation, or yield outcomes are claimed or fabricated.
6. **OasisGuard Copilot (LLM Explanation Boundary)**: The assistant (`backend/app/copilot.py`) performs **no** independent agronomic calculations and has **no** write access to sensors, valves, or ML predictions. It explains deterministic outputs only, is prevented from overriding `recommendation_status` or `expert_review_required`, and defaults to offline deterministic templates when API credentials or connectivity are absent. Live external Gemini API execution depends on supplying a user-owned `OASISGUARD_GEMINI_API_KEY` at runtime.
