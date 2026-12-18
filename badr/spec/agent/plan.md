# OasisGuard AI — Multi-Agent Master Execution Plan (v3.0)

> **Project**: OasisGuard AI: Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra  
> **Event**: Tatweer Hackathon 2026 (Edition 2) — Environment Track  
> **Primary Sources of Truth**:
> 1. Research Proposal & Technical Concept (11 December 2026)
> 2. Verified Scientific Research Dossier: [`docs/scientific_research.md`](../../docs/scientific_research.md) & [`docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](../../docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) (23 verified sources, `EQ-01`–`EQ-10`)
> **Status**: Research & Plan Audited/Verified ✅ (Last Validated: 2026-12-13, UTC+4) · Ready for Team Phase 0/1 Merge  
> **Staging Note**: Currently staged under `badr/` for team repository contribution; when merged into the unified root application tree, `badr/docs/`, `badr/scripts/`, and `badr/spec/` map 1-to-1 to root `docs/`, `scripts/`, and `spec/`.
> **Last Updated**: 2026-12-13 — v3.0.1 (see [Change Log](#14-change-log))

> **How to use this document**: Section 0 summarizes v2→v3 improvements. Every agent **must** read Sections 2 (guardrails), 3 (verified science & domain guards), 5 (contracts + signatures), and their assigned track in Sections 6–7 before writing code. Tick checkboxes in Section 7 and update Section 12 at every checkpoint.

---

## 0. TL;DR — What Changed in v3.0 (Built on v2) and Why

| # | Upgrade in v3.0 | Why It Matters |
| :--- | :--- | :--- |
| 1 | **Peer-reviewed research dossier + PDF (`EQ-01`–`EQ-10`) locked as canonical spec** (`docs/scientific_research.md` + `docs/OasisGuard_AI_Scientific_Research_Dossier.pdf`). | Eliminates ad-hoc formula guessing; judges and team members have an authoritative, typeset PDF with figures and verified DOIs. |
| 2 | **Hyper-saline division-by-zero / negative-liters bug fixed (`EQ-04`, `EQ-06`)**. Added `lr_max_cap = 0.50` and `unfeasible_target_ece` guard + **Golden Case 02 (`15 dS/m`)**. | Under Al-Muaini (2019a)'s real UAE `15 dS/m` well, `LR = 15/(20−15) = 3.0` made v2's `Ig = In / (Ea × (1 − LR))` output **negative liters (`−40,000 L/d`)**. Now explicitly guarded and unit-tested. |
| 3 | **Exact FAO-29 40–30–20–10 5-point `ECe_ss` (`EQ-08`) + FAO-61 drainage cap + Letey (2011) steady-state caveat**. | Replaces the rough 2-point `(1+1/LF)/4` formula (60% error at low `LF`), prevents recommending heavy leaching on poorly drained soils, and frames steady-state `LR` honestly as a conservative upper bound. |
| 4 | **Pre-verified `config/thresholds.yaml` seed table (§3.6) + Equation Traceability Matrix (§3.7)**. | Core FAO-29 / FAO-56 / Maas–Hoffman / Sheets–Hendrickx constants are already literature-verified with DOIs, saving Agent A hours in Phase 0–1. |
| 5 | **Module signatures (§5.2) reconciled with verified science**: Sheets–Hendrickx `EC25`, FAO-56 Eq. 62 arid `Kc`, Hargreaves `0.408 × Ra` unit guard, Hilhorst `EC_bulk` sensor bounds, and structured `LeachingResult`. | Prevents interface drift between Agent A, Agent B, and Agent C when stubbing on Day 1. |
| 6 | **Ready-to-run Agent Kickoff Briefs (§6.3) + updated 12 Dec evening timeline + `git init` & `make pdf` wired in**. | Workspace is not yet a git repository and research scripts already exist in `scripts/`; Phase 0 starts cleanly from current disk state. |

*(Retained from v2: walking skeleton by 13 Dec 20:00, pulled-forward user testing on 14 Dec PM – 15 Dec AM, Agent C owning `validation/` + TDD golden fixtures, guardrails-as-code in CI, quantified ML GO/NO-GO gate, and MoSCoW cut list.)*

---

## 1. Mission, Research Question & Scope

### Research Question
> *Can a transparent, low-cost application combine water-demand estimates and salinity observations to give growers more useful irrigation decisions than a fixed daily schedule, without increasing modeled salt risk?*

### Testable Hypotheses
- **H1 (Water)**: For reference farm profiles, ET-matched (`S1`) and salinity-aware (`S2`) schedules differ from the fixed grower schedule (`S0`) by a quantified, reproducible liter delta (per farm and per palm) with all assumptions exposed.
- **H2 (Salt & Feasibility)**: Whenever physically feasible (`LR ≤ lr_max_cap` and `drainage_condition != "poor"`), `S2` never yields a higher modeled steady-state root-zone `ECe` than `S0`/`S1` for the chosen target threshold — and whenever a water-saving schedule raises modeled `ECe` *or* groundwater salinity exceeds physical feasibility for the target threshold (`ECw ≥ 5 × ECe_target` or `LR > lr_max_cap`), the tool triggers an explicit trade-off / infeasibility alert and sets `expert_review_required = True`.
- **H3 (Usefulness)**: ≥ 2 real users complete the end-to-end workflow and accurately explain both the water–salinity trade-off and the non-prescription disclaimer in their own words (comprehension check), with SUS ≥ 68 as a soft target.
- **H4 (ML, conditional)**: *Only if* the data audit returns `GO`, a supervised model (Linear Regression or Random Forest) beats the naive persistence baseline ($\hat{y}_{t+1} = y_t$) on held-out measured `ECe` (MAE & RMSE under chronological / farm-grouped block splits per Roberts et al., 2017). A `NO-GO` result is a first-class, documented scientific outcome.

### Core Value Proposition
**OasisGuard AI** is a **software-first, human-in-the-loop decision-support system** (never an autonomous irrigation controller) for Al Dhafra / Liwa date palm farms that:
1. Estimates crop water demand (`ETc`) from weather inputs and locally configurable parameters, reported **per farm (`L/day`, `kL/day`)** and **per palm (`L/palm/day`)**.
2. Flags measured or modeled salinity concerns while strictly separating `ECw`, `EC_bulk`, and `ECe` (physically justified by Corwin & Lesch, 2005 and Hilhorst, 2000 dielectric bounds).
3. Computes conservative **FAO-29 leaching requirements**, checks **FAO-61 drainage constraints**, and visualizes the **water–salinity trade-off frontier**.
4. Delivers a bilingual (`en` / `ar`, RTL) Streamlit workflow with provenance badges on every displayed number and hash-stamped downloadable rationale reports.
5. Gates supervised ML strictly on verified longitudinal data (`data/audit_decision.json`), keeping the physics-informed rules engine independently operational at all times.

### Explicit Out-of-Scope (Won't Build Before Core MVP Clears Gate 3)
- Autonomous hardware valve/pump actuation.
- Live ESP32 firmware coupling (optional CSV/serial schema adapter allowed **only** in P4.7 after P4.1–P4.5 are 100% done).
- Unverified claims of achieved water savings, yield gains, or multi-season soil reclamation.
- Multi-tenant auth, user accounts, or paid cloud infrastructure.

---

## 2. Non-Negotiable Scientific & Integrity Guardrails

Every guardrail is enforced automatically by types, validators, and CI tests (`tests/test_guardrails.py`).

| # | Guardrail | Automated Enforcement Mechanism |
| :--- | :--- | :--- |
| **G1** | **Strict EC separation (`EQ-10`)** — never mix, average, or compare raw values across `ECw`, `ECe`, `EC_bulk`. Every reading stores `ec_type`, `unit`, `timestamp`, `provenance`, `temperature_corrected`, `calibration_note`. `EC_bulk → ECe` conversion is forbidden unless an explicit site-specific calibration function is supplied and tagged `modeled_rule`. Flag `EC_bulk` readings outside Hilhorst (2000) bounds ($\theta < 10\%$ or implied $\sigma_p > 3\text{ dS/m}$). | Pydantic validators; `test_guardrails.py::test_no_cross_type_aggregation`; chart helpers accept a single `ECType`. |
| **G2** | **Honest validation & zero fabricated claims** — no unvalidated forecast portrayed as an agronomic prescription; steady-state `LR` / `ECe_ss` explicitly labeled as conservative screening bounds (Letey et al., 2011); non-empty `assumptions` and `limitations` required; "Expert Agronomic Review Recommended" callout shown whenever triggered. | `ScenarioComparison` validator rejects empty `assumptions`/`limitations`; CI banned-phrase scan across `i18n/*.json`, `src/`, and `docs/` (blocks claims like `"guaranteed savings"`, `"proven water savings"`, `"prescribed dose"`). |
| **G3** | **Strict ML gating & anti-leakage** — weather alone cannot train a salinity predictor; ML runs only when `data/audit_decision.json` == `"GO"`; chronological + farm-grouped block splits (Roberts et al., 2017) benchmarked against persistence ($\hat{y}_{t+1} = y_t$) using paired MAE + RMSE (Chai & Draxler, 2014). | `ml/forecaster.py` checks `audit_decision.json` at entry; `test_ml_pipeline.py` asserts `max(train.ts) < min(test.ts)`, disjoint `farm_id` groups when multi-farm, and group-scoped lag computation. |
| **G4** | **Locally calibrated physics & domain safety** — all agronomic constants come from `config/thresholds.yaml` with `source_ref` and `verified: bool`; `LR` is domain-guarded (`lr_max_cap = 0.50`) so hyper-saline `ECw` (e.g. `15 dS/m`) never divides by `≤ 0`; `Kc` is editable with visible local-calibration caveat. | `config.py` schema check; `test_leaching.py::test_hyper_saline_no_negative_liters`; UI renders `"⚠ Unverified constant"` badge if any active constant has `verified: false`. |
| **G5** | **Graceful degradation** — missing readings flagged (never silently coerced to `0`); out-of-range/invalid units rejected with bilingual i18n keys; full offline operation via disk cache, committed Liwa weather snapshot, manual entry, or Hargreaves–Samani (`0.408 × Ra`) fallback. | `test_robustness.py` (offline mode, corrupt/BOM CSVs, 52 °C heat, missing columns); HTTP timeouts + retry wrapper. |
| **G6** | **Visible provenance everywhere** — every metric card, chart series, and report row carries an explicit `ProvenanceTag`. Demo data always renders a prominent `Demo / Simulated` banner and per-card badge. | `ui/components.metric_card()` requires `provenance: ProvenanceTag` (no default); `test_app_smoke.py` asserts demo badge presence. |
| **G7** | **Licensing & participant privacy** — Open-Meteo CC BY 4.0 attribution in UI footer, report, and `README.md`; ICBA non-commercial terms respected; user-testing records anonymized as `U01`, `U02` (raw notes in gitignored `data/private/`). | `.gitignore` rules; P5.2 release audit check. |

---

## 3. Verified Science Specification (Executable Model Reference)

> Full derivations, literature context, and figures live in [`docs/scientific_research.md`](../../docs/scientific_research.md) and [`docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](../../docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf). All outputs from §3.1–§3.2 are **screening-level decision-support estimates** tagged `modeled_rule`.

### 3.1 Water Demand (`EQ-01`–`EQ-04`)

| Eq ID | Quantity | Verified Formula | Notes & Safeguards |
| :--- | :--- | :--- | :--- |
| `EQ-01` | Crop ET & liters | `ETc = Kc(season, cultivar) × ET0`; `V_liters = mm × A_m2`; `V_palm = V_liters / tree_count` | Primary `ET0` from Open-Meteo `et0_fao_evapotranspiration` (mm/day, FAO-56 Penman–Monteith). Optional canopy cross-check: `ETc = 0.95 × LI × ET0` (Al-Muaini 2019b). |
| `EQ-02` | Arid `Kc` climate adjustment *(optional toggle)* | `Kc_adj = Kc_table + [0.04(u2 − 2) − 0.004(RH_min − 45)] × (h / 3)^0.3` | FAO-56 Eq. 62 (`1 ≤ u2 ≤ 6 m/s`, `20 ≤ RH_min ≤ 80%`, `0.1 < h ≤ 10 m`). Raises Table 12 `0.95` to `~1.14` in Al Dhafra summer. |
| `EQ-03` | Offline `ET0` fallback | `ET0 = 0.0023 × (0.408 × Ra_mj) × (Tmean + 17.8) × √max(0, Tmax − Tmin)` | Hargreaves–Samani (1985) / FAO-56 Eq. 52. **Mandatory unit guard**: `Ra_mj` (FAO-56 Eq. 21, $\text{MJ m}^{-2}\text{ d}^{-1}$) **must** be multiplied by `0.408` ($\text{mm d}^{-1}$ equiv.). Tagged `modeled_rule` with reduced-accuracy note. |
| — | Effective rainfall & net irrigation | `Pe = max(0, P − rain_threshold_mm)`; `In = max(0, ETc − Pe − ΔS)` | `ΔS = 0` default for daily steady schedules (explicitly listed in `assumptions`). |
| `EQ-04` | Gross irrigation (mm) | `LR_eff = min(LR_raw, lr_max_cap)`; `Ig = In / (Ea × (1 − LR_eff))` | `Ea ∈ (0, 1]`; `lr_max_cap = 0.50` (registry). Prevents singular/negative volumes when `LR_raw ≥ 1`. If `drainage_condition == "poor"`, cap `LR_eff ≤ lr_poor_drainage_cap` (`0.15`) and emit FAO-61 drainage hazard warning. |

### 3.2 Salinity, Temperature Standardization & Leaching (`EQ-05`–`EQ-10`)

| Eq ID | Quantity | Verified Formula | Source & Operational Guard |
| :--- | :--- | :--- | :--- |
| `EQ-05` | Temperature standardization (`EC25`) | `f_T = 0.4470 + 1.4034 × exp(−T / 26.815)`; `EC25 = EC_T × f_T` | Sheets & Hendrickx (1995), recommended by Corwin & Lesch (2005) / FAO-57. Linear fallback `EC_T / (1 + 0.02(T − 25))` selectable in config. Applied only when `temperature_c` is provided. |
| — | Unit normalization | `1 dS/m = 1 mS/cm = 1000 µS/cm = 0.1 S/m` | Reject unknown unit strings with bilingual `ValidationIssue`. |
| `EQ-06` | Leaching requirement (surface / flood / bubbler / sprinkler) | If `ECw ≥ 5 × ECe_target`: `is_feasible = False`, `LR_raw = inf`; else `LR_raw = ECw / (5 × ECe_target − ECw)` | Rhoades (1974), FAO-29. Default `ECe_target = 4.0 dS/m` (100% potential); user may inspect `6.8 dS/m` (90% potential) under brackish wells. **Letey et al. (2011) caveat**: displayed as conservative steady-state upper bound. |
| `EQ-07` | Leaching requirement (high-frequency drip) | `LR_raw = ECw / (2 × ECe_max)` (with optional conservative target mode `EQ-06`) | Rhoades (1974), FAO-29 (1976 1st ed.), Keller & Bliesner (1990) [23] (`ECe_max = 32.0 dS/m` for date palm). UI explains that peripheral wetting-front salts still require periodic seasonal flushing. |
| — | Achieved leaching fraction (screening) | `LF = clamp((Ig_applied − In_consumed) / max(Ig_applied, ε), lf_min_floor, 0.80)` | `lf_min_floor = 0.02` avoids division-by-zero in `X(LF)` when `Ig_applied ≤ In_consumed` (deficit/ET-only case flags `zero_leaching_salt_accumulation`). |
| `EQ-08` | Steady-state root-zone `ECe_ss` | `X(LF) = 0.1 × (1 + 1/(1−0.4(1−LF)) + 1/(1−0.7(1−LF)) + 1/(1−0.9(1−LF)) + 1/LF)`; `ECe_ss = X(LF) × ECw` | **Exact FAO-29 40–30–20–10 5-point factor** (`X = 3.25, 2.05, 1.59, 1.33, 1.04` at `LF = 0.05, 0.10, 0.15, 0.20, 0.30`). Tagged `modeled_rule`. |
| `EQ-09` | Osmotic stress & relative potential context | `Ks = clamp(1 − (b/100) × max(0, ECe − ECe_t), 0, 1)`; `Y_rel_pct = 100 × Ks` | FAO-56 Ch. 8 & Maas–Hoffman (1977): `ECe_t = 4.0 dS/m`, `b = 3.6 %/(dS/m)`. Shown strictly as **literature tolerance context**, never a yield forecast. |
| `EQ-10` | Bulk sensor validity check | Warn `hilhorst_out_of_bounds` if `moisture_pct < 10.0` or `ec_bulk_ds_m > 0.6` (implies $\sigma_p > 3\text{ dS/m}$ in sandy soil) | Hilhorst (2000) & Corwin & Lesch (2005). Never auto-convert `EC_bulk` to `ECe`. |

### 3.3 Deterministic Salt Risk Rubric (Explainable Rule Engine)

Evaluated top-down; first matching level sets `SaltRiskAssessment.level`, while **all** matching rules append their i18n reason key to `fired_rules`:

| Priority | Risk Level | Trigger Conditions (any) |
| :---: | :--- | :--- |
| 1 | `insufficient_evidence` | No `ECw` reading/event value **and** no measured `ECe` within `ece_recency_days` (`90` days); **or** only uncalibrated `EC_bulk` readings exist. |
| 2 | `high` | `not lr_result.is_feasible` (`unfeasible_target_ece`); **or** `Ig_applied <= In_consumed` while `ECw > 0` (`zero_leaching_salt_accumulation`); **or** projected `ECe_ss ≥ ece_90pct` (`6.8 dS/m`); **or** latest measured `ECe ≥ 6.8 dS/m`; **or** compatible measured `ECe` rising faster than `ece_trend_warn_ds_m` (`+0.5 dS/m`) over ≥ 3 readings; **or** `drainage_condition == "poor"` while `LR_raw > 0.15` (`poor_drainage_leaching_hazard`). |
| 3 | `moderate` | `ece_100pct` (`4.0`) `≤ ECe_ss < 6.8`; **or** latest measured `ECe ∈ [4.0, 6.8)`; **or** achieved `LF < LR_eff` (within 20%); **or** rising `EC_bulk` trend across ≥ 3 readings at identical `(sensor_id, depth_cm)`. |
| 4 | `low` | `ECe_ss < 4.0 dS/m`, `LF ≥ LR_eff`, `drainage_condition != "poor"`, and latest measured `ECe < 4.0 dS/m` (if present). |

**Mandatory `expert_review_required = True` triggers**:
- `level in {"high", "insufficient_evidence"}`
- `unfeasible_target_ece` or `poor_drainage_leaching_hazard` fired
- Any active threshold has `verified == False`
- Candidate reduces water vs. baseline **and** increases `ECe_ss` (H2 trade-off warning)

### 3.4 Candidate Schedules & Frontier Explorer

| ID | Schedule Name | Mathematical Definition | Purpose in Decision Support |
| :---: | :--- | :--- | :--- |
| `S0` | **Grower Fixed Baseline** | Constant `baseline_daily_liters` from `FarmProfile` | Current farm benchmark (Gu et al., 2020 Category 1). |
| `S1` | **Weather / ET-Matched** | `Ig` with `LR = 0` (`In / Ea`, minimal incidental floor `lf_min_floor` for screening `ECe_ss`) | Shows maximum pure-ET water cut — and exposes the salt penalty under saline wells (Category 3). |
| `S2` | **Salinity-Aware (Recommended Aid)** | `Ig` with `LR_eff` from `EQ-06`/`EQ-07` (respecting `lr_max_cap` & FAO-61 drainage cap) | Balances crop demand with conservative salt-leaching protection. |
| `S3` | **Deficit Illustration** *(Could / optional)* | `0.85 × S1` | Pedagogical stress case illustrating rapid root-zone salinization; always badged `High Salt Risk — Not Recommended`. |

**Water–Salinity Trade-Off Frontier (`decision/frontier.py`)**: Sweep `LF ∈ [0.05, 0.45]` (step `0.01`), plotting daily liters (farm `kL/day` & `L/palm/day`) on x-axis vs. `ECe_ss` (`EQ-08`) on y-axis, shaded with FAO-29 bands (`<4.0` green, `4.0–6.8` amber, `≥6.8` red) and annotated with `S0`, `S1`, `S2`.

### 3.5 Golden Worked Test Fixtures (TDD Anchors — Math Verification Only)

1. **`tests/fixtures/golden_case_01_brackish_6dsm.json`** (`A = 10,000 m²`, `100 palms`, `ET0 = 8.0 mm/d`, `Kc = 0.90`, `P = 0`, `Ea = 0.90`, `ECw = 6.0 dS/m`, `ECe_target = 4.0`, `ECe_max = 32.0`, `drainage = "good"`):
   - `ETc = 7.20 mm/d` → `In = 72,000 L/d` (`720 L/palm/d`); `S1` (`LR = 0`) = **`80,000 L/d`** (`800 L/palm/d`).
   - Surface/bubbler (`EQ-06`): `LR_raw = 6 / (20 − 6) = 0.42857` (≤ `0.50` cap, feasible) → `S2_surface` = **`140,000 L/d`** (`1,400 L/palm/d`), `X(0.42857) = 0.8355` → `ECe_ss = 5.01 dS/m` (`moderate`, since 5-point upper-quarter profile differs slightly from Rhoades 2-point assumption — documented transparently!).
   - Drip (`EQ-07`): `LR_drip = 6 / 64 = 0.09375` → `S2_drip` = **`88,275.9 L/d`** (`882.8 L/palm/d`); at `LF = 0.10 / 0.20 / 0.30`, 5-point `ECe_ss` = **`12.32 / 7.99 / 6.23 dS/m`**.
   - Flags: `ECw (6.0) > ECw_100pct_ref (2.7)` warning; `expert_review_required = True` when `ECe_ss ≥ 6.8`.
2. **`tests/fixtures/golden_case_02_hyper_saline_15dsm.json`** (Al-Muaini 2019a `S3` stress test: same farm, `ECw = 15.0 dS/m`):
   - Surface `EQ-06` at `ECe_target = 4.0`: `LR_raw = 15 / (20 − 15) = 3.00 > lr_max_cap (0.50)` → **must NOT return negative liters**; caps `LR_eff = 0.50` → `Ig = 160,000 L/d`, sets `is_feasible = False`, fires `unfeasible_target_ece`, `level = "high"`, `expert_review_required = True`.
   - At `ECw = 22.0 dS/m` (`5 × 4.0 − 22 = −2`): denominator ≤ 0 caught prior to division (`is_feasible = False`, `LR_eff = 0.50`).

### 3.6 Pre-Verified `config/thresholds.yaml` Seed Values

All rows below are verified in `docs/scientific_research.md` and ready for Coordinator/Agent A to commit in **P0.2**:

| Registry Key | Value | Unit | `verified` | `source_ref` |
| :--- | :---: | :---: | :---: | :--- |
| `date_palm.ece_threshold_100pct` | `4.0` | `dS/m` | `true` | Maas & Hoffman (1977) [12]; FAO-29 Table 4 [4] |
| `date_palm.ece_90pct` | `6.8` | `dS/m` | `true` | FAO-29 Table 4 [4] |
| `date_palm.ece_75pct` | `10.9` | `dS/m` | `true` | FAO-29 Table 4 [4] |
| `date_palm.ece_50pct` | `17.9` | `dS/m` | `true` | FAO-29 Table 4 [4] |
| `date_palm.ece_max_0pct` | `32.0` | `dS/m` | `true` | FAO-29 Table 4 [4] |
| `date_palm.yield_decline_slope_b` | `3.6` | `%/dS/m` | `true` | Maas & Hoffman (1977) [12]; FAO-56 Annex 1 [1] |
| `date_palm.ecw_ref_100pct` | `2.7` | `dS/m` | `true` | FAO-29 Table 4 [4] |
| `date_palm.kc_fao56_ini` / `mid` / `end` | `0.90 / 0.95 / 0.95` | `dimensionless` | `true` | FAO-56 Table 12 (sub-humid baseline) [1] |
| `date_palm.kc_uae_winter` / `summer_peak` | `0.65 / 1.15` | `dimensionless` | `true` | Al-Muaini et al. (2019a,b) & FAO-56 Eq. 62 [1, 2, 3] |
| `date_palm.reference_height_m` | `8.0` | `m` | `true` | FAO-56 Table 12 [1] |
| `ec25.sheets_hendrickx_a` / `b` / `tau` | `0.4470 / 1.4034 / 26.815` | `°C` | `true` | Sheets & Hendrickx (1995) [17]; Corwin & Lesch [6] |
| `hilhorst.min_moisture_pct` / `max_ecp_ds_m` | `10.0 / 3.0` | `% / dS/m` | `true` | Hilhorst (2000) [10] |
| `leaching.lr_max_cap` | `0.50` | `fraction` | `true` | Engineering domain cap (prevents $1-\text{LR} \le 0$) |
| `leaching.lr_poor_drainage_cap` | `0.15` | `fraction` | `true` | Conservative screening cap per FAO-61 [19] |
| `leaching.lf_min_floor` | `0.02` | `fraction` | `true` | Numerical floor for `EQ-08` when `Ig ≤ In` |
| `rainfall.effective_threshold_mm` | `2.0` | `mm/day` | `false` | Hyper-arid interception screening heuristic (editable) |
| `risk.ece_recency_days` | `90` | `days` | `false` | Operational heuristic (badge as heuristic assumption) |
| `risk.ece_trend_warn_ds_m` | `0.5` | `dS/m` | `false` | Operational screening delta across ≥ 3 readings |

*(Notice how honest G4 enforcement works immediately: the 15 literature constants are `verified: true`, while the 3 operational heuristics remain `verified: false` so the UI transparently labels them as screening heuristics rather than FAO constants!)*

### 3.7 Equation Traceability Matrix (`EQ-01`–`EQ-10`)

| Eq ID | Dossier Ref | Implementation Function | Required Unit / Guardrail Test |
| :---: | :--- | :--- | :--- |
| `EQ-01` | §2.1 | `agronomy.demand.etc_mm`, `mm_to_liters` | `tests/test_agronomy.py::test_etc_and_liter_identity` |
| `EQ-02` | §2.1 | `agronomy.demand.adjust_kc_arid` | `tests/test_agronomy.py::test_fao56_eq62_arid_kc` |
| `EQ-03` | §2.1 | `agronomy.et0_fallback.hargreaves_et0` | `tests/test_agronomy.py::test_hargreaves_0408_unit_guard` |
| `EQ-04` | §2.1 | `agronomy.demand.gross_irrigation_mm` | `tests/test_leaching.py::test_golden_cases_01_and_02` |
| `EQ-05` | §1.4 | `validation.processor.temp_correct_ec25` | `tests/test_validation.py::test_sheets_hendrickx_ec25` |
| `EQ-06` | §2.3 | `agronomy.leaching.leaching_requirement` | `tests/test_leaching.py::test_hyper_saline_no_negative_liters` |
| `EQ-07` | §2.3 | `agronomy.leaching.leaching_requirement` | `tests/test_leaching.py::test_drip_vs_surface_lr` |
| `EQ-08` | §2.3 | `agronomy.leaching.steady_state_ece` | `tests/test_leaching.py::test_fao29_table3_five_point_exact` |
| `EQ-09` | §2.2 | `agronomy.salinity_rules.salinity_stress_ks` | `tests/test_scenarios.py::test_ks_context_non_prescription` |
| `EQ-10` | §1.4 | `validation.processor.check_bulk_sensor_bounds` | `tests/test_guardrails.py::test_hilhorst_bounds_and_ec_isolation` |

---

## 4. Target Tech Stack & Repository Blueprint

- **Language & Packaging**: Python 3.11+ managed via `uv` (`pyproject.toml` + committed `uv.lock`; fallback `venv` + `requirements.txt`).
- **UI**: Streamlit (bilingual `en` / `ar`, RTL scoped CSS, Arabic-capable font Noto Sans / Noto Sans Arabic, LTR numeric spans).
- **Storage**: SQLite (`oasisguard.db`, created automatically, gitignored) + CSV upload/download templates.
- **Weather**: Open-Meteo Forecast & Historical Forecast API (`et0_fao_evapotranspiration`, CC BY 4.0) + local JSON cache + committed Liwa offline snapshot + Hargreaves–Samani (`EQ-03`) fallback.
- **Science / ML / Charts**: `numpy`, `pandas`, `pydantic` v2, `pyyaml`, `plotly`, `scikit-learn` (gated on `audit_decision.json == "GO"`).
- **Reports & Docs PDF**: Markdown + HTML (Jinja2) + JSON rationale bundles (SHA-256 `input_hash`); WeasyPrint + Matplotlib for `make pdf` research dossier builds.
- **Quality & CI**: `pytest`, `pytest-cov`, `ruff`, Streamlit `AppTest`, GitHub Actions CI, `Makefile` (`make setup | test | lint | pdf | run | demo | check`).

### Repository Layout (`✅` = already on disk as of 12 Dec 18:00)
```text
tatweerhackathon/
├── spec/agent/plan.md                                      # ✅ This v3.0 master plan & tracker
├── config/
│   └── thresholds.yaml                                     # Threshold Registry (§3.6 seed values)
├── docs/
│   ├── scientific_research.md                              # ✅ Verified 22-source dossier (EQ-01..EQ-10)
│   ├── OasisGuard_AI_Scientific_Research_Dossier.pdf       # ✅ Typeset 9-page PDF w/ verified figures
│   ├── figures/                                            # ✅ Generated 300-DPI scientific figures
│   │   ├── fig1_salinity_physics.png                       # ✅
│   │   └── fig2_tradeoff_frontier.png                      # ✅
│   ├── data_audit.md                                       # Open-Meteo & ICBA audit + GO/NO-GO
│   ├── competitor_review.md                                # Grounded in Gu et al. (2020) taxonomy
│   ├── user_testing_protocol.md                            # Consent, 5 tasks, comprehension rubric, SUS
│   ├── user_testing_results.md                             # Anonymized U01..Un outcomes & action table
│   ├── evidence_table.md                                   # Proposal Section 9 verification matrix
│   ├── judging_alignment.md                                # Official Tatweer rubric -> evidence map
│   └── pitch_and_demo_script.md                            # 3-min narrative & backup video script
├── data/
│   ├── demo/                                               # Seeded synthetic demo CSVs (is_simulated=True)
│   ├── cache/                                              # Open-Meteo cache + committed Liwa snapshot
│   ├── private/                                            # Gitignored (raw consent/notes, restricted files)
│   └── audit_decision.json                                 # Machine-readable ML gate ("GO" | "NO-GO")
├── scripts/
│   ├── generate_research_figures.py                        # ✅ Reproducible Matplotlib research plots
│   ├── build_research_pdf.py                               # ✅ Offline Markdown+LaTeX -> WeasyPrint PDF
│   ├── make_demo_data.py                                   # Seeded synthetic demo farm generator
│   └── snapshot_weather.py                                 # Saves committed offline Liwa weather JSON
├── src/oasisguard/
│   ├── __init__.py                                         # __version__ = "0.1.0"
│   ├── models.py                                           # Shared Pydantic v2 contracts (SCHEMA_VERSION)
│   ├── config.py                                           # Loads & validates config/thresholds.yaml
│   ├── i18n/                                               # en.json, ar.json, __init__.py -> t(key, lang)
│   ├── io/                                                 # open_meteo.py, csv_loader.py, storage.py
│   ├── validation/processor.py                             # Units, EC25 (EQ-05), Hilhorst guard (EQ-10)
│   ├── agronomy/                                           # demand.py, et0_fallback.py, leaching.py, salinity_rules.py
│   ├── ml/                                                 # baseline.py, forecaster.py (gated on GO)
│   ├── decision/                                           # scenarios.py, frontier.py, report.py, templates/
│   └── ui/                                                 # state.py, components.py, charts.py, pages/
├── app.py                                                  # Streamlit entrypoint
├── tests/
│   ├── fixtures/                                           # golden_case_01_brackish_6dsm.json, golden_case_02_hyper_saline_15dsm.json, malformed_*.csv
│   ├── test_models.py
│   ├── test_validation.py
│   ├── test_agronomy.py
│   ├── test_leaching.py
│   ├── test_ml_pipeline.py
│   ├── test_scenarios.py
│   ├── test_report.py
│   ├── test_robustness.py
│   ├── test_guardrails.py
│   ├── test_i18n.py
│   └── test_app_smoke.py
├── .github/workflows/ci.yml
├── .github/pull_request_template.md
├── Makefile
├── pyproject.toml
├── LICENSE
└── README.md
```

---

## 5. Shared Domain Contracts & Module Interfaces (Single Source of Truth)

### 5.1 Canonical Pydantic Contracts (`src/oasisguard/models.py`, `SCHEMA_VERSION = "1.1"`)

- **`ProvenanceTag` (Enum)**: `measured_lab`, `measured_sensor`, `grower_manual`, `open_meteo_api`, `open_meteo_cache`, `demo_synthetic`, `modeled_rule`, `modeled_ml_experimental`, `modeled_ml_validated`
- **`ECType` (Enum)**: `ECw`, `ECe`, `EC_bulk`
- **`IrrigationMethod` (Enum)**: `drip`, `bubbler`, `flood_basin`, `sprinkler`
- **`DrainageCondition` (Enum)**: `good`, `moderate`, `poor`, `unknown`
- **`FarmProfile`**: `farm_id`, `name`, `region` (default `"Al Dhafra / Liwa"`), `latitude` (`23.13`), `longitude` (`53.78`), `cultivar` (e.g. `"Lulu"`, `"Khalas"`), `area_m2`, `tree_count`, `canopy_height_m` (`8.0`), `light_interception` (`float | None`), `soil_texture`, `irrigation_method: IrrigationMethod`, `irrigation_efficiency` (`0 < Ea ≤ 1`), `drainage_condition: DrainageCondition`, `baseline_daily_liters`, `target_ece_ds_m` (`4.0`), `kc_profile: dict[str, float]`, `is_demo: bool`
- **`WeatherRecord`**: `date`, `et0_mm`, `rainfall_mm`, `temp_max_c`, `temp_min_c`, `wind_u2_m_s: float | None`, `rh_min_pct: float | None`, `provenance: ProvenanceTag`, `fetched_at`
- **`SalinityReading`**: `reading_id`, `farm_id`, `timestamp` (tz-aware UTC+4), `ec_value_ds_m`, `ec_type: ECType`, `depth_cm: float | None`, `sensor_id: str | None`, `moisture_pct: float | None`, `temperature_c: float | None`, `temperature_corrected: bool`, `calibration_note: str`, `provenance: ProvenanceTag`, `is_simulated: bool`
- **`IrrigationEvent`**: `event_id`, `farm_id`, `timestamp`, `volume_liters`, `ecw_ds_m: float | None`, `provenance: ProvenanceTag`, `is_simulated: bool`
- **`ThresholdEntry`**: `key`, `value: float`, `unit`, `source_ref`, `verified: bool`, `note`
- **`ValidationIssue`**: `row: int | None`, `field: str`, `severity: Literal["error", "warning"]`, `message_key: str`, `raw_value: str | None`
- **`LeachingResult` *(new in v3.0)***: `lr_raw: float`, `lr_effective: float`, `is_feasible: bool`, `capped_by_domain: bool`, `capped_by_drainage: bool`, `method_used: str`, `warning_keys: list[str]`
- **`Schedule`**: `schedule_id` (`"S0"`–`"S3"`), `name_key`, `daily_liters: list[float]`, `per_palm_liters: list[float]`, `lr_result: LeachingResult`, `lf_achieved: float`, `provenance: ProvenanceTag`
- **`SaltRiskAssessment`**: `level: Literal["low", "moderate", "high", "insufficient_evidence"]`, `ece_projected_ds_m: float | None`, `ks_context: float | None`, `lr_result: LeachingResult`, `lf_achieved: float`, `fired_rules: list[str]`, `evidence_used: list[str]`, `missing_evidence: list[str]`, `expert_review_required: bool`
- **`ScenarioComparison`**: `baseline_id`, `candidate_id`, `baseline_liters`, `candidate_liters`, `delta_liters`, `delta_pct`, `per_palm_delta_liters`, `tradeoff_warning_triggered: bool`, `risk: SaltRiskAssessment`, `tradeoff_summary_key: str`, `assumptions: list[str]`, `limitations: list[str]`, `unverified_constants: list[str]`, `provenance_summary: dict[str, str]`
- **`ReportBundle`**: `generated_at`, `app_version`, `schema_version`, `thresholds_version`, `input_hash` (SHA-256), `farm: FarmProfile`, `comparisons: list[ScenarioComparison]`, `provenance_table: list[dict]`, `disclaimers: list[str]`

### 5.2 Reconciled Module Signatures (Commit Stubs First in P0.3)

```python
# src/oasisguard/config.py (Coordinator)
def load_thresholds(path: str | Path = "config/thresholds.yaml") -> dict[str, ThresholdEntry]: ...

# src/oasisguard/validation/processor.py (Agent C)
def to_ds_per_m(value: float, unit: str) -> float: ...
def temp_correct_ec25(
    ec: float,
    temp_c: float,
    method: Literal["sheets_hendrickx_1995", "linear"] = "sheets_hendrickx_1995",
) -> float: ...  # EQ-05
def check_bulk_sensor_bounds(reading: SalinityReading, th: dict[str, ThresholdEntry]) -> list[ValidationIssue]: ...  # EQ-10
def validate_readings(df: pd.DataFrame, th: dict[str, ThresholdEntry]) -> tuple[list[SalinityReading], list[ValidationIssue]]: ...
def validate_events(df: pd.DataFrame) -> tuple[list[IrrigationEvent], list[ValidationIssue]]: ...

# src/oasisguard/io/open_meteo.py & agronomy/et0_fallback.py (Agent A)
def get_weather(
    lat: float, lon: float, start: date, end: date,
    mode: Literal["auto", "cache_only", "manual"] = "auto",
) -> list[WeatherRecord]: ...
def hargreaves_et0(tmax_c: float, tmin_c: float, lat_deg: float, doy: int) -> float: ...  # EQ-03 (includes 0.408 * Ra)

# src/oasisguard/agronomy/demand.py (Agent A)
def adjust_kc_arid(kc_table: float, u2_m_s: float, rh_min_pct: float, height_m: float = 8.0) -> float: ...  # EQ-02
def etc_mm(et0_mm: float, kc: float) -> float: ...  # EQ-01
def etc_canopy_mm(et0_mm: float, light_interception: float) -> float: ...  # Al-Muaini 2019b
def effective_rain_mm(rain_mm: float, threshold_mm: float) -> float: ...
def gross_irrigation_mm(etc: float, pe: float, efficiency: float, lr_effective: float, delta_s: float = 0.0) -> float: ...  # EQ-04
def mm_to_liters(mm: float, area_m2: float) -> float: ...  # EQ-01

# src/oasisguard/agronomy/leaching.py & salinity_rules.py (Agent A)
def leaching_requirement(
    ecw_ds_m: float,
    method: IrrigationMethod,
    drainage: DrainageCondition,
    th: dict[str, ThresholdEntry],
    target_ece_ds_m: float | None = None,
) -> LeachingResult: ...  # EQ-06, EQ-07 + domain & FAO-61 drainage caps
def concentration_factor_fao29(lf: float) -> float: ...  # EQ-08 exact 5-point 40-30-20-10
def steady_state_ece(ecw_ds_m: float, lf: float) -> float: ...  # EQ-08
def salinity_stress_ks(ece_ds_m: float, th: dict[str, ThresholdEntry]) -> float: ...  # EQ-09
def assess_salt_risk(
    profile: FarmProfile,
    readings: list[SalinityReading],
    events: list[IrrigationEvent],
    schedule: Schedule,
    th: dict[str, ThresholdEntry],
) -> SaltRiskAssessment: ...

# src/oasisguard/decision/scenarios.py, frontier.py, report.py (Agent B)
def build_candidates(profile: FarmProfile, weather: list[WeatherRecord], readings: list[SalinityReading], th: dict[str, ThresholdEntry]) -> list[Schedule]: ...
def compare(baseline: Schedule, candidate: Schedule, profile: FarmProfile, readings: list[SalinityReading], th: dict[str, ThresholdEntry]) -> ScenarioComparison: ...
def tradeoff_frontier(profile: FarmProfile, weather: list[WeatherRecord], ecw_ds_m: float, th: dict[str, ThresholdEntry], lf_grid: tuple[float, float, float] = (0.05, 0.45, 0.01)) -> pd.DataFrame: ...
def build_report(profile: FarmProfile, comparisons: list[ScenarioComparison], inputs: dict) -> ReportBundle: ...
def render_report(bundle: ReportBundle, fmt: Literal["md", "html", "json"], lang: Literal["en", "ar"] = "en") -> bytes: ...

# src/oasisguard/ml/baseline.py & forecaster.py (Agent A — strictly gated on audit_decision.json == "GO")
def persistence_forecast(readings: list[SalinityReading]) -> pd.Series: ...
def train_and_evaluate(df: pd.DataFrame, split: Literal["chronological", "farm_grouped"] = "farm_grouped") -> dict: ...
```

---

## 6. Multi-Agent Roster, Ownership & Ready-to-Run Dispatch Briefs

### 6.1 Exclusive File Ownership

| Agent Role | Human Mapping | Primary Deliverables | Exclusive Write Paths |
| :--- | :--- | :--- | :--- |
| **Coordinator / Architect** | Shared / Lead | Git init, `pyproject.toml`, `Makefile`, `models.py`, `config.py`, `thresholds.yaml` seed (§3.6), CI, merges, cut-list governance, judging map | `spec/agent/plan.md`, `src/oasisguard/__init__.py`, `src/oasisguard/models.py`, `src/oasisguard/config.py`, `config/thresholds.yaml` (structure/seed), `pyproject.toml`, `Makefile`, `.github/`, `.gitignore`, `docs/judging_alignment.md` |
| **Agent A: Science & ML** | Member A | Open-Meteo + Liwa snapshot + Hargreaves (`EQ-03`), demand (`EQ-01..04`), leaching (`EQ-06..08`), salinity rules (`EQ-09`), ICBA/Open-Meteo data audit + `audit_decision.json`, conditional ML | `src/oasisguard/io/open_meteo.py`, `src/oasisguard/agronomy/`, `src/oasisguard/ml/`, `docs/data_audit.md`, `docs/scientific_research.md`, `data/audit_decision.json`, `scripts/snapshot_weather.py`, `scripts/generate_research_figures.py`, `scripts/build_research_pdf.py` |
| **Agent B: Product & UI** | Member B | SQLite + CSV templates, seeded demo farm generator, scenarios (`S0`–`S3`), frontier (`decision/frontier.py`), SHA-256 report renderer, bilingual `en`/`ar` Streamlit UI | `src/oasisguard/io/storage.py`, `src/oasisguard/io/csv_loader.py`, `src/oasisguard/decision/`, `src/oasisguard/ui/`, `src/oasisguard/i18n/`, `app.py`, `data/demo/`, `scripts/make_demo_data.py` |
| **Agent C: Validation, QA & Evidence** | Member C | `validation/processor.py` (`EQ-05`, `EQ-10`), TDD golden fixtures (`01` & `02`), guardrail/robustness/i18n/smoke test suites, competitor review, user-testing kit & results, evidence table, `README.md`, pitch script | `src/oasisguard/validation/`, `tests/`, `docs/competitor_review.md`, `docs/user_testing_*.md`, `docs/evidence_table.md`, `docs/pitch_and_demo_script.md`, `README.md`, `LICENSE` |

### 6.2 Coordination Rules
1. **Contract-First & Stub-First**: Coordinator lands `models.py`, `config.py`, and `thresholds.yaml` first; owners immediately commit `NotImplementedError` stubs matching §5.2 so all 3 tracks run in parallel without blocking.
2. **Branch & PR Hygiene**: Branch `agent-a/<task>`, `agent-b/<task>`, `agent-c/<task>`; small PRs (< 400 LOC); green `make check` required before merge.
3. **Zero Unbadged Numbers**: Any PR introducing a UI metric or report field without a `ProvenanceTag` or missing an `ar.json` key fails `test_guardrails.py` / `test_i18n.py`.
4. **Definition of Done**: Code + unit test (`§3.7`) passing, `ruff` clean, bilingual keys present, checkbox updated in §7.

### 6.3 Copy-Paste Kickoff Briefs for Launching Parallel Agents
- **Brief for Agent A (Science & Data Audit)**: *"Read `spec/agent/plan.md` (§2, §3, §5) and `docs/scientific_research.md`. Implement `io/open_meteo.py`, `agronomy/et0_fallback.py` (`EQ-03` with mandatory `0.408 * Ra`), `agronomy/demand.py` (`EQ-01`, `EQ-02`, `EQ-04`), `agronomy/leaching.py` (`EQ-06`–`EQ-08` with `lr_max_cap=0.50` and FAO-61 poor-drainage cap), and `agronomy/salinity_rules.py` (`EQ-09`, §3.3 rubric). Run the Open-Meteo + ICBA data audit against §7 Gate 0 criteria and write `docs/data_audit.md` + `data/audit_decision.json`."*
- **Brief for Agent B (Storage, Decision Engine & Bilingual UI)**: *"Read `spec/agent/plan.md` (§2, §3.4, §5) and code against §5.2 interfaces. Implement `io/storage.py`, `io/csv_loader.py`, `scripts/make_demo_data.py` (every row `is_simulated=True`, `demo_synthetic`), `decision/scenarios.py` (`S0`–`S3`), `decision/frontier.py`, `decision/report.py` (SHA-256 `input_hash`), and the bilingual `en`/`ar` RTL Streamlit app (`app.py`, `ui/`, `i18n/`) enforcing G6 provenance badges on every displayed number."*
- **Brief for Agent C (Validation Layer, TDD Fixtures & Verification)**: *"Read `spec/agent/plan.md` (§2, §3.5, §3.7, §5) and `docs/scientific_research.md`. Implement `validation/processor.py` (unit conversions, `EQ-05` Sheets–Hendrickx `EC25`, `EQ-10` Hilhorst bounds, UTC+4 timestamps, strict EC type isolation), create `golden_case_01_brackish_6dsm.json` and `golden_case_02_hyper_saline_15dsm.json`, build `test_validation.py`, `test_agronomy.py`, `test_leaching.py`, `test_guardrails.py`, `test_robustness.py`, and draft `docs/competitor_review.md` grounded in Gu et al. (2020)."*

---

## 7. Phased Execution Plan & Schedule (12–19 December 2026)

### 7.1 Critical Path
```mermaid
flowchart LR
    RES["Research + PDF Dossier (DONE 12 Dec)"] --> P0["P0 Git + Contracts + Thresholds + Stubs"]
    P0 --> A1["Agent A: Agronomy + Leaching + Audit"]
    P0 --> C1["Agent C: Validation + Golden Fixtures 01 & 02"]
    P0 --> B1["Agent B: Storage + Scenarios + UI Skeleton"]
    A1 --> WS["Gate 1: Walking Skeleton (13 Dec 20:00)"]
    C1 --> WS
    B1 --> WS
    WS --> UI2["Gate 2: Full en/ar UI + Frontier + ML Gate (14 Dec 18:00)"]
    UI2 --> UT["Gate 3: >=2 Real User Tests + Milestone (15 Dec)"]
    UT --> POL["Polish + Evidence Pack + Video (16-18 Dec)"]
    POL --> FIN["Final Submission (19 Dec Morning)"]
    OUT["User Recruitment Outreach (Starts 12 Dec Evening)"] --> UT
```

---

### Pre-Gate — Scientific Foundation & PDF Dossier (12 Dec Afternoon — COMPLETED ✅)
- [x] **R0.1**: Literature verification across 22 peer-reviewed & institutional sources (`docs/scientific_research.md`).
- [x] **R0.2**: Reproducible 300-DPI scientific figures (`scripts/generate_research_figures.py` → `docs/figures/`).
- [x] **R0.3**: Typeset 9-page academic PDF dossier (`scripts/build_research_pdf.py` → `docs/OasisGuard_AI_Scientific_Research_Dossier.pdf`).

---

### Phase 0 — Repository Bootstrap, Contracts & Audit Kickoff (12 Dec, 18:00–22:30 UTC+4)
- [ ] **P0.1** (Coordinator): `git init` repository, create `LICENSE` (MIT/Apache-2.0 per hackathon rules), `.gitignore` (`*.db`, `data/cache/*`, `!data/cache/liwa_demo_snapshot.json`, `data/private/`, `.venv/`), `pyproject.toml` + `uv lock`, `Makefile` (`setup`, `test`, `lint`, `pdf`, `run`, `demo`, `check`), `.github/workflows/ci.yml`, and `.github/pull_request_template.md`. Confirm Tatweer dashboard status, Check-in 2 status, and exact 15 Dec deadline hour in `docs/judging_alignment.md`.
- [ ] **P0.2** (Coordinator): Implement `src/oasisguard/models.py` (§5.1), `src/oasisguard/config.py`, and populate `config/thresholds.yaml` with §3.6 verified seed values.
- [ ] **P0.3** (All owners): Commit §5.2 module stubs so all unit-test imports resolve.
- [ ] **P0.4** (Agent A): Execute **Data Audit** — test Open-Meteo `et0_fao_evapotranspiration` for Liwa (`23.13°N, 53.78°E`) and audit ICBA Open Data Portal (`https://data.biosaline.org/`) datasets & licenses against the quantified **ML GO Criteria** below. Record decision in `docs/data_audit.md` and `data/audit_decision.json`.
- [ ] **P0.5** (Agent C): Commit `golden_case_01_brackish_6dsm.json` and `golden_case_02_hyper_saline_15dsm.json` (§3.5) + initial TDD tests (`test_models.py`, `test_leaching.py`, `test_validation.py`). Start `docs/competitor_review.md`.
- [ ] **P0.6** (Human team + Agent C): **Send user-testing recruitment messages tonight** (target 4 bookings to guarantee ≥ 2 completions on 14 Dec PM / 15 Dec AM; remote screen-share allowed).

**Quantified ML GO Criteria (all 5 required for `"GO"`)**:
1. Explicit license permitting hackathon research use and open-source derivative code.
2. ≥ 3 distinct sites/farms, **or** ≥ 1 site with ≥ 20 chronological measured `ECe` observations.
3. ≥ 8 repeated compatible soil measurements per site (identical EC type `ECe`, method, and depth).
4. Co-registered irrigation volumes and `ECw` covering the same intervals.
5. Timestamps at ≤ monthly resolution. *(If any criterion fails → record `"NO-GO"` cleanly.)*

**Gate 0 Exit (12 Dec 22:30)**: Git repo initialized; `make setup` & `pytest` collect cleanly; `models.py` + `thresholds.yaml` + stubs committed; preliminary `audit_decision.json` committed (finalized by 13 Dec 12:00); user outreach sent.

---

### Phase 1 — Core Engines & Walking Skeleton (13 Dec)
- [ ] **P1.1** (Agent C): Complete `validation/processor.py` (`to_ds_per_m`, `EQ-05` Sheets–Hendrickx `EC25`, `EQ-10` Hilhorst bounds, missing-value flags, UTC+4 normalization, strict EC-type rejection, bilingual i18n error keys) + `test_validation.py`.
- [ ] **P1.2** (Agent A): Complete `io/open_meteo.py` (timeout, retry, JSON cache, `cache_only` mode) + `agronomy/et0_fallback.py` (`EQ-03` w/ `0.408 × Ra` guard); run `scripts/snapshot_weather.py` to commit `data/cache/liwa_demo_snapshot.json`.
- [ ] **P1.3** (Agent A): Complete `agronomy/demand.py` (`EQ-01`, `EQ-02`, `EQ-04`) + `agronomy/leaching.py` (`EQ-06`–`EQ-08`, `lr_max_cap = 0.50`, FAO-61 poor-drainage cap); verify both Golden Case 01 (`6 dS/m`) and Golden Case 02 (`15 dS/m`) pass `test_leaching.py`.
- [ ] **P1.4** (Agent A): Complete `agronomy/salinity_rules.py` (`EQ-09`, §3.3 rubric, expert-review triggers).
- [ ] **P1.5** (Agent B): Complete `io/storage.py` (SQLite), `io/csv_loader.py` (with downloadable blank CSV templates), and `scripts/make_demo_data.py` (deterministic seed, `is_simulated=True`, `demo_synthetic`).
- [ ] **P1.6** (Agent B): Complete `decision/scenarios.py` (`S0`–`S3`), `decision/frontier.py`, and `decision/report.py` (Markdown + JSON with deterministic SHA-256 `input_hash`).
- [ ] **P1.7** (Agent B): Wire **Walking Skeleton Streamlit UI** (`app.py`) end-to-end: Profile → Weather/Readings (or Demo Loader) → `S0` vs `S1` vs `S2` Comparison → Download Report.
- [ ] **P1.8** (Agent C): Complete `test_guardrails.py` (G1–G7 + banned-phrase scan), `test_i18n.py`, and `test_report.py` (hash reproducibility).

**Gate 1 Exit (13 Dec 20:00)**: `make demo` runs offline, loads the seeded demo farm, compares `S0` vs `S1` vs `S2` (farm + per-palm liters, risk level, fired rules, provenance badges), exports a hash-stamped report, and passes Golden Cases 01 & 02 in CI.

---

### Phase 2 — Bilingual Experience, Frontier Chart, ML Gate & Pilot Test (14 Dec)
- [ ] **P2.1** (Agent B): Complete `i18n/en.json` + `i18n/ar.json`, language switcher, scoped RTL CSS, Noto Sans Arabic typography, and LTR numeric/unit isolation.
- [ ] **P2.2** (Agent B): Complete full dashboard polish: isolated cards/trend charts per `ECType` (`ECw`, `EC_bulk`, `ECe`), **interactive Plotly Water–Salinity Trade-Off Frontier**, provenance summary table, Letey (2011) & non-prescription disclaimer banner, unverified-heuristic badges, expert-review callout, offline status pill, and HTML report export.
- [ ] **P2.3** (Agent A — Conditional ML Gate, *time-boxed ≤ 4 h if `GO`, ≤ 1 h if `NO-GO`*): Implement `ml/baseline.py` (persistence) and `ml/forecaster.py` (Roberts et al. 2017 chronological + farm-grouped splits, paired MAE + RMSE per Chai & Draxler 2014, plus PBIAS/NSE/RSR diagnostics per Moriasi et al. 2007). If `NO-GO`, display transparent `Experimental — Disabled (Insufficient Verified Longitudinal Data)` status panel citing `docs/data_audit.md`.
- [ ] **P2.4** (Agent C): Complete `test_ml_pipeline.py`, `test_robustness.py` (missing readings, invalid units, 52 °C heatwave, rare storm rain, Wi-Fi off, UTF-8 BOM / Arabic-header CSVs), and `test_app_smoke.py` (Streamlit `AppTest` golden path in `en` and `ar`).
- [ ] **P2.5** (Agent C): Finalize `docs/user_testing_protocol.md` (informed consent, 5 workflow tasks, think-aloud notes, comprehension questions on trade-off + non-prescription disclaimer, 10-item SUS).
- [ ] **P2.6** (Agent C + teammate): Run **internal pilot test** (~14:00 UTC+4); fix top-3 usability friction points before external user sessions.

**Gate 2 Exit (14 Dec 18:00 — Milestone Feature Freeze)**: Online + offline modes green; `en` + `ar` parity 100%; `make check` 100% green; pilot fixes merged.

---

### Phase 3 — Real User Testing & 15 Dec Milestone Submission (14 Dec PM – 15 Dec)
- [ ] **P3.1** (Human team + Agent C): Conduct **≥ 2 real user testing sessions** (target 3–4; growers or agricultural specialists prioritized). Log consent, task completion rate, time-on-task, comprehension answers, qualitative feedback, and SUS score — anonymized as `U01`, `U02` in `docs/user_testing_results.md` (raw notes kept only in `data/private/`).
- [ ] **P3.2** (Agent B): Apply blocking usability hotfixes only (zero scope expansion).
- [ ] **P3.3** (Coordinator): Tag `v0.5-milestone` and submit milestone deliverables **≥ 4 hours ahead of official deadline**.

**Gate 3 Exit**: Working core MVP + ≥ 2 consented real-user evaluations submitted with ≥ 4 h safety buffer.

---

### Phase 4 — Refinement, Evidence Pack & Pitch/Video (16–18 Dec)
- [ ] **P4.1** (Agents A + B): Resolve prioritized user-testing findings (tracked by severity × frequency in `docs/user_testing_results.md`).
- [ ] **P4.2** (Agent A): Refresh `make pdf` if any threshold/note changed so `docs/OasisGuard_AI_Scientific_Research_Dossier.pdf` stays 100% synced with code.
- [ ] **P4.3** (Agent C): Compile `docs/evidence_table.md` mapping every row of Proposal Section 9 (§8 below) to automated test outputs, screenshots, and user-test transcripts.
- [ ] **P4.4** (Agent C): Write production `README.md` (3-command quickstart, architecture & equation summary, honest limitations, Open-Meteo/ICBA attributions, verified references).
- [ ] **P4.5** (Agent C + Coordinator): Finalize `docs/pitch_and_demo_script.md` (3-minute arc: Liwa water–salt dilemma → why fixed & ET-only schedules fail under brackish wells → live OasisGuard frontier "aha" → honest validation & user-test evidence). Rehearse ≥ 2× across all 3 teammates; **record backup MP4 demo video on 18 Dec**.
- [ ] **P4.6** *(Optional)*: Deploy read-only demo instance to Streamlit Community Cloud.
- [ ] **P4.7** *(Optional Stretch — strictly after P4.1–P4.5)*: Add decoupled ESP32 CSV/JSON sensor parser + schema doc (`docs/esp32_ingestion_spec.md`).

**Hard Code Freeze**: 18 Dec 18:00 UTC+4.

---

### Phase 5 — Final QA & Official Hackathon Submission (19 Dec Morning)
- [ ] **P5.1** (Agent C): Run `make check` + `make pdf`, verify clean install in a fresh directory/machine, test full demo flow with network disabled, complete G1–G7 audit.
- [ ] **P5.2** (Coordinator): Audit git commit log (genuine multi-member commits), open-source `LICENSE`, CC BY 4.0 attribution, zero PII/secrets/unlicensed files; tag `v1.0-final`.
- [ ] **P5.3** (Human team): Submit final repository, MVP, supporting evidence pack + Research Dossier PDF, and demo video on the official Tatweer Hackathon dashboard **on 19 Dec morning**.

---

## 8. Evaluation & Success Criteria Matrix (Proposal Section 9)

| Metric | Planned Verification Method | Acceptance Bar | Evidence Artifact | Owner |
| :--- | :--- | :--- | :--- | :--- |
| **Forecast Performance** | Out-of-sample MAE & RMSE (plus PBIAS/NSE/RSR) on measured `ECe` vs. persistence under Roberts (2017) block splits | Executed **only** if `audit_decision.json == "GO"`; honestly report whether ML beats persistence; `NO-GO` documented transparently | `docs/data_audit.md`, `data/audit_decision.json` | Agent A |
| **Water Demand** | Farm (`L/d`) & per-palm (`L/palm/d`) deltas + % difference across `S0`, `S1`, `S2` | Golden Cases 01 & 02 exact within ±0.1%; `1 mm × A m² = A L` & `0.408 × Ra` unit-tested; zero magic numbers outside `thresholds.yaml` | `test_agronomy.py`, `test_leaching.py` | Agent A / B |
| **Salt Risk & Feasibility** | §3.3 rubric per `ECType` + `EQ-08` 5-point frontier + `EQ-06` hyper-saline & FAO-61 drainage guards | Zero cross-EC mixing; trade-off warning fires whenever cutting water raises `ECe_ss`; `15 dS/m` case caps cleanly without negative liters | `test_guardrails.py`, `test_scenarios.py` | Agent A / B |
| **User Testing** | ≥ 2 real users complete 5-task workflow + comprehension check + SUS | Consent logged; ≥ 80% task completion; accurate explanation of water–salt trade-off & non-prescription disclaimer; SUS reported | `docs/user_testing_results.md` | Agent C |
| **Robustness** | Automated fault-injection suite (missing values, bad units, 52 °C heat, offline mode, malformed/BOM CSVs) | 100% pass in `test_robustness.py`; every error surfaces a bilingual i18n message key | `test_robustness.py` | Agent C |
| **Traceability** | Deterministic SHA-256 `input_hash` on reports + provenance coverage check | Identical inputs → identical `input_hash`; 100% of UI metric cards carry `ProvenanceTag` | `test_report.py`, `test_app_smoke.py` | Agent B / C |
| **Bilingual & RTL Quality** | Key-parity test (`en.json` ↔ `ar.json`) + `AppTest` smoke run in both languages | 0 missing/empty Arabic translations; screenshots of `en` and `ar` views in evidence pack | `test_i18n.py`, `docs/evidence_table.md` | Agent B / C |

---

## 9. Scope Control — MoSCoW Cut List

| Priority | Scope Items |
| :--- | :--- |
| **Must** *(15 Dec Milestone)* | Contracts, `thresholds.yaml`, validation (`EQ-05`, `EQ-10`), demand + leaching + hyper-saline/drainage guards (`EQ-01..09`), §3.3 salt rubric, `S0`/`S1`/`S2` comparison (farm + per-palm), provenance badges, disclaimers, Markdown/JSON report w/ SHA-256 hash, seeded demo farm, offline Liwa weather snapshot, `en` UI, ≥ 2 real user tests |
| **Should** *(15 Dec target; 16–17 Dec fallback)* | Full `ar` RTL UI, interactive Plotly trade-off frontier chart, HTML report, Hargreaves offline fallback (`EQ-03`), FAO-56 Eq. 62 arid `Kc` toggle (`EQ-02`), SQLite multi-session persistence, `AppTest` smoke suite |
| **Could** | `S3` deficit illustration, Streamlit Community Cloud live URL, `EC_bulk` depth-stratified trend panel, ESP32 CSV/serial schema adapter (P4.7) |
| **Won't** *(This Hackathon)* | Valve/pump hardware actuation, live ESP32 firmware dependency, user accounts/auth, native mobile app, crop yield forecasting |

**Automatic Cut Trigger**: If Gate 1 slips past **13 Dec 23:00 UTC+4**, immediately drop all *Could* items and defer non-essential *Should* polish until after the 15 Dec milestone submission.

---

## 10. Demo Resilience Plan

- **Zero-Wi-Fi Guarantee**: `data/cache/liwa_demo_snapshot.json` + seeded `data/demo/` CSVs committed in git → `make demo` runs 100% offline.
- **CI-Verified Live Path**: The 3-minute live demo script follows the exact sequence exercised by `tests/test_app_smoke.py`.
- **Redundant Media**: Backup 1080p MP4 demo recording (18 Dec), exported HTML sample report, and `docs/OasisGuard_AI_Scientific_Research_Dossier.pdf` bundled in the submission pack.
- **Dual-Machine Check**: Fresh `git clone && make setup && make demo` verified on two team laptops on 19 Dec morning.

---

## 11. Risks, Open Questions & Blockers Log

| ID | Risk / Open Question | Likelihood / Impact | Mitigation / Action | Owner | Status |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **R1** | No openly licensed longitudinal `ECe` + irrigation time series on ICBA portal | High / High (ML) | Quantified 5-point GO rubric; `NO-GO` path is pre-designed and scientifically valid | A | Open (P0.4) |
| **R2** | Recruiting ≥ 2 real growers / agri-specialists before 15 Dec | Medium / High | Start outreach tonight (12 Dec); book 4 slots for ≥ 2 completions; support remote screen-share | C + Team | Open (P0.6) |
| **R3** | Hyper-saline wells (`15 dS/m`) cause singular/negative `LR` math | High / Critical | **Resolved in v3.0 design**: `lr_max_cap = 0.50`, `is_feasible` flag, `unfeasible_target_ece` alert + Golden Case 02 | A / C | Designed ✅ |
| **R4** | Date palm `Kc` varies across cultivar, tree size, and microclimate | High / Medium | Pre-verified FAO-56 + UAE presets (`§3.6`), FAO-56 Eq. 62 toggle, Al-Muaini canopy note, user override | A | Designed ✅ |
| **R5** | Open-Meteo outage or offline judging room | Medium / Medium | Committed Liwa weather snapshot + disk cache + manual entry + Hargreaves (`0.408 × Ra`) fallback | A | Planned (P1.2) |
| **R6** | Steady-state screening model overstates real transient root-zone `ECe` | High / High | Exact FAO-29 5-point `X(LF)` + explicit Letey et al. (2011) conservative-bound disclosure + FAO-61 drainage cap | A / B | Designed ✅ |
| **R7** | Arabic RTL CSS breaks numeric units (`dS/m`, `L/day`) in Streamlit | Medium / Low | Wrap numeric+unit spans in `dir="ltr"` helper inside `ui/components.py`; test on 13–14 Dec | B | Planned (P2.1) |
| **R8** | Parallel agent merge conflicts or signature drift | Medium / Medium | Exclusive write paths (§6.1), reconciled §5.2 signatures, stub-first Day 1 commit | Coord | Active |
| **R9** | Time-zone or portal surprise on 15 Dec milestone deadline | Low / Critical | Verify exact deadline hour in P0.1; enforce ≥ 4 h early submission rule | Coord | Open (P0.1) |
| **R10** | License / attribution omission (Open-Meteo CC BY 4.0, ICBA non-commercial) | Low / Medium | Mandatory footer in UI, report template, and `README.md`; audited in P5.2 | A / C | Planned |

---

## 12. Live Status Board

| Milestone / Gate | Target (UTC+4) | Status | Notes |
| :--- | :--- | :---: | :--- |
| **Pre-Gate — Scientific Research & PDF Dossier** | 12 Dec 18:00 | ✅ Done | `docs/scientific_research.md`, 2 figures, `OasisGuard_AI_Scientific_Research_Dossier.pdf` verified |
| **Gate 0 — Git init, contracts, `thresholds.yaml`, stubs, audit started, outreach** | 12 Dec 22:30 | 🟨 Next up | Ready to execute immediately (§6.3 briefs) |
| **Gate 1 — Walking Skeleton (`make demo` offline + Golden Cases 01 & 02)** | 13 Dec 20:00 | ⬜ Pending | Cut-list trigger at 13 Dec 23:00 |
| **Gate 2 — Milestone Feature Freeze (`en`/`ar`, frontier, ML gate, pilot)** | 14 Dec 18:00 | ⬜ Pending | |
| **Gate 3 — ≥ 2 Real User Tests & Milestone Submission** | 15 Dec (≥ 4 h early) | ⬜ Pending | |
| **Hard Code Freeze & Backup Demo Video** | 18 Dec 18:00 | ⬜ Pending | |
| **Final QA & Official Dashboard Submission** | 19 Dec Morning | ⬜ Pending | |

Legend: ⬜ Pending · 🟨 Next / In Progress · ✅ Done · 🟥 Blocked

---

## 13. Verified Scientific & Platform References

*(Full citations, ISBNs, and DOIs in [`docs/scientific_research.md`](../../docs/scientific_research.md) §5 — numbering 1-to-1 synced)*

1. **Allen et al. (1998)** — *FAO Irrigation and Drainage Paper 56 (Crop Evapotranspiration)* (`EQ-01`–`EQ-03`, `EQ-09`).
2. **Al-Muaini et al. (2019a)** — Saline groundwater (`5` vs `15 dS/m`) irrigation of `'Lulu'` date palm in UAE, *Agric. Water Manage.* 211: 123–131 (`10.1016/j.agwat.2018.09.042`).
3. **Al-Muaini et al. (2019b)** — Commercial UAE date palm water use & canopy light interception, *Agric. Water Manage.* 223: 105702 (`10.1016/j.agwat.2019.105702`).
4. **Ayers & Westcot (1985)** — *Water Quality for Agriculture*, FAO Paper 29 Rev. 1 (`EQ-06`, `EQ-08`, Table 3 & Table 4).
5. **Chai & Draxler (2014)** — Paired RMSE and MAE model evaluation, *Geosci. Model Dev.* 7: 1247–1250 (`10.5194/gmd-7-1247-2014`).
6. **Corwin & Lesch (2005)** — Apparent soil electrical conductivity ($\text{EC}_a$ vs $\text{EC}_e$), *Comput. Electron. Agric.* 46: 11–43 (`10.1016/j.compag.2004.10.005`).
7. **Fragaszy & McDonnell (2017)** — *Oasis at a Crossroads: Agriculture and Groundwater in Liwa*, IWMI Report 15.
8. **Gu et al. (2020)** — Irrigation scheduling approaches review, *J. Irrig. Drain. Eng.* 146(6): 04020007 (`10.1061/(ASCE)IR.1943-4774.0001464`).
9. **Hargreaves & Samani (1985)** — Temperature-based reference $\text{ET}_0$, *Appl. Eng. Agric.* 1(2): 96–99 (`10.13031/2013.26773`).
10. **Hilhorst (2000)** — Pore water dielectric conductivity sensor bounds (`EQ-10`), *SSSAJ* 64(6): 1922–1925 (`10.2136/sssaj2000.6461922x`).
11. **Letey et al. (2011)** — Steady-state vs. transient leaching requirement evaluation, *Agric. Water Manage.* 98(4): 502–506 (`10.1016/j.agwat.2010.08.009`).
12. **Maas & Hoffman (1977)** — Crop salt tolerance assessment (`4.0 dS/m`, `3.6%/dS/m`), *J. Irrig. Drain. Div. ASCE* 103(2): 115–134 (`10.1061/JRCEA4.0001137`).
13. **Moriasi et al. (2007)** — Hydrological evaluation metrics (NSE, PBIAS, RSR), *Trans. ASABE* 50(3): 885–900 (`10.13031/2013.23153`).
14. **Raes et al. (2009)** — FAO AquaCrop Part II: Main algorithms, *Agron. J.* 101(3): 438–447 (`10.2134/agronj2008.0140s`).
15. **Rhoades, Chanduvi & Lesch (1999)** — *Soil Salinity Assessment*, FAO Paper 57 (ISBN 92-5-104281-0).
16. **Roberts et al. (2017)** — Temporal & spatial block cross-validation against leakage, *Ecography* 40(8): 913–929 (`10.1111/ecog.02881`).
17. **Sheets & Hendrickx (1995)** — Exponential $\text{EC}_{25}$ temperature standardization (`EQ-05`), *Water Resour. Res.* 31(10): 2401–2409 (`10.1029/95WR01951`).
18. **Steduto et al. (2009)** — FAO AquaCrop Part I: Concepts & principles, *Agron. J.* 101(3): 426–437 (`10.2134/agronj2008.0139s`).
19. **Tanji & Kielen (2002)** — *Agricultural Drainage Water Management in Arid and Semi-Arid Areas*, FAO Paper 61.
20. **Open-Meteo** — Historical Forecast API (`et0_fao_evapotranspiration`, CC BY 4.0): `https://open-meteo.com/en/docs/historical-forecast-api`
21. **ICBA Open Data Portal** — `https://data.biosaline.org/`
22. **Brooke (1996)** — System Usability Scale (SUS), in *Usability Evaluation in Industry* (pp. 189–194).
23. **Rhoades (1974)** — Drainage for salinity control (*ASA Monograph 17*) & **Keller & Bliesner (1990)** — *Sprinkle and Trickle Irrigation* (`EQ-07`); **Tatweer Hackathon Edition 2** Schedule & Terms (`https://tatweerhackathon.com/schedule`, `https://tatweerhackathon.com/terms`).

---

## 14. Change Log
- **v3.0.1 — 2026-12-13**: Completed full scientific & mathematical audit across all files under `badr/`. Synced §13 reference indices `[1]`–`[23]` 1-to-1 with `docs/scientific_research.md` §5, added exact Rhoades (1974) / Keller & Bliesner (1990) attribution for high-frequency drip `EQ-07`, added FAO-57 official PDF URL/ISBN, and added `badr/` staging mapping note.
- **v3.0 — 2026-12-12 (18:00 UTC+4)**: Linked typeset Research Dossier PDF (`docs/OasisGuard_AI_Scientific_Research_Dossier.pdf`) and generated figures (`docs/figures/`). Fixed hyper-saline `LR ≥ 1` negative-liters/division-by-zero vulnerability via `lr_max_cap = 0.50`, `LeachingResult`, and **Golden Case 02 (`15 dS/m`)**. Added FAO-61 poor-drainage leaching cap, Hargreaves `0.408 × Ra` unit guard, Hilhorst `EC_bulk` sensor validity guard, pre-verified `config/thresholds.yaml` seed table (§3.6), `EQ-01`–`EQ-10` traceability matrix (§3.7), reconciled §5.2 Python signatures, added copy-paste Agent Kickoff Briefs (§6.3), added `make pdf` & `git init` to Phase 0, and synced status board to real workspace state.
- **v2.1 — 2026-12-12 (17:18 UTC+4)**: Synced initial `docs/scientific_research.md` findings and exact FAO-29 40–30–20–10 `X(LF)` formula.
- **v2.0 — 2026-12-12**: Added walking-skeleton schedule, Threshold Registry architecture, module interfaces, rebalanced Agent C validation ownership, guardrail enforcement mechanisms, MoSCoW cut list, and risk log expansion.
- **v1.0 — 2026-12-12**: Initial multi-agent execution plan from research proposal PDF.
