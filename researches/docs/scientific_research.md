# OasisGuard AI: Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra

**Scientific Foundation, Uncertainty-Aware Modeling & Empirical Verification Report (`v0.8.1` Final Submission Release)**  
*Final Scientific & Technical Verification Dossier | Tatweer Hackathon 2026 (Environment Track) | 18 December 2026*

---

## Abstract & Executive Summary

Date palm (*Phoenix dactylifera* L.) cultivation across Liwa and Al Dhafra depends on brackish-to-saline groundwater under hyper-arid atmospheric demand. Reducing irrigation volumes solely to match crop evapotranspiration ($\text{ET}_c$) without accounting for root-zone salt accumulation risks osmotic crop stress and secondary soil salinization, whereas fixed daily schedules frequently over-extract non-renewable groundwater during cool months and under-irrigate during peak summer advection.

**OasisGuard AI (`v0.8.1` Final Submission Hardening Release)** implements and verifies an accessible, bilingual (**English / Arabic RTL**), software-first **human-in-the-loop decision-support platform** (deployed live at `https://oasisguard-ai-demo.onrender.com/` and `https://oasisguard-ai-staging.onrender.com/`, with live walkthrough footage at `https://www.youtube.com/watch?v=G0EWEUMcWp0`) addressing the research question:

> *Can a transparent, low-cost application combine water-demand estimates and salinity observations to give growers more useful irrigation decisions than a fixed daily schedule, without increasing modeled salt risk?*

Building from 26 peer-reviewed and authoritative agricultural/hydrological references (FAO Papers 29, 56, 57, and 61; USDA Handbook No. 60; IWMI; ICBA; ECMWF ERA5/ERA5-Land; and *Agricultural Water Management*, *Water Resources Research*, *SSSAJ*, *Ecography*, *Transactions of the ASABE*, and *GMD*), the finalized platform integrates five verified scientific and engineering layers:

1. **Phase A — Deterministic FAO-56 / FAO-29 Screening & Exact Target Inversion**: Pairs FAO-56 water demand ($\text{ET}_c = K_c \times \text{ET}_0$, Open-Meteo `ET0` + offline Hargreaves–Samani fallback) with exact 5-point `40-30-20-10` root-zone salinity closure, 80-iteration monotone bisection target inversion (`S2_target`), strict physicochemical separation of $\text{EC}_w$, laboratory $\text{EC}_e$, and raw $\text{EC}_{\text{bulk}}$, and real-farm vs. synthetic advisory gating.
2. **Phase B — Vectorized Common-Random-Numbers (CRN) Monte Carlo Uncertainty Engine**: Evaluates candidate schedules across shared NumPy parameter samples ($\text{EC}_w$, $\text{ET}_0$, $K_c$, application efficiency $E_a$), reporting `p05–p95` root-zone $\text{EC}_{e,\text{ss}}$ bands (retaining unbounded $+\infty$ zero-drainage states transparently) while preserving deterministic specialist-review gates (`field_calibrated = false`).
3. **Phase C — Counterfactual Decision-Sensitivity Measurement Intelligence**: Ranks missing blocking farm evidence ahead of dynamically computed CRN parameter-uncertainty reductions without claiming uncalibrated Expected Value of Perfect Information (`formal_evpi_claimed = false`).
4. **Phase D — 365-Day Historical Al Dhafra (Liwa 2025 ERA5) Multi-Policy Simulation**: Evaluates Fixed Baseline (`S0`), Crop-Only (`S1`), and Uncertainty-Aware Robust policies across 365 verified 2025 daily reanalysis records for Mezaira'a / Liwa (`2,540.6 mm` annual $\text{ET}_0$), demonstrating how flat `8,000 L/d` baselines incur `163` water-demand and `204` salinity exceedance days, how over-irrigated `12,000 L/d` (`4,380.0 m³/yr`) baselines yield **`14.51%` (`3,744.4 m³/yr`) modeled annual reduction at $\text{EC}_w = 2.5\text{ dS/m}$** (research dossier brackish benchmark) and **`21.42%` (`3,441.8 m³/yr`) modeled annual reduction at $\text{EC}_w = 1.2\text{ dS/m}$** (`Demo farm · Excess irrigation` video preset) with `0` failures (both modeled screening outcomes, not measured field savings), and how hyper-saline `10.0 dS/m` regimes are transparently withheld (`365/365` days `withheld_infeasible`).
5. **Phase 9 / 9.1 & `v0.8.1` Final Hardening — Virtual Field Station, Voice/PWA Integrity & Verified QA Progression**: Validates unit normalization, USDA HB-60 $\text{EC}_{25}$ compensation, stale/fault rejection (`> 3600 s`), authoritative stale-telemetry snapshot preservation across `EN ↔ AR` localization and view switches, context-aware Cloud TTS mathematical symbol expansion (`In` expanded solely in math formulas, never English prepositions), versioned PWA asset revalidation, and bulk-EC quarantine across the **full `222 / 222` automated test gate passed on commit `9505f8c`** (`184` Pytest + `38` cross-browser Playwright checks), **followed by `7` targeted verification tests for production PWA cache-revalidation hotfix `2414738`**, **19 / 19 live HTTPS Linux container checks**, and **3 genuine external qualitative user reviews (`U01`, `U02`, and `U03` practical user feedback from farming experience—explicitly distinguished from formal agronomic validation)**—while enforcing `predictions_served = false`, `iot_connected = false`, zero valve actuation, and zero fabricated field water-saving claims.

---

## 1. Hydrogeological Context, UAE Empirical Benchmarks & Soil-Water Physics

### 1.1 Hydrogeological Context of Liwa Oasis & Al Dhafra
- **Primary Source**: Fragaszy & McDonnell (2017, *IWMI/USAID Project Report No. 15*) [7].
- **Local Resource Reality**: Liwa sits atop a shallow freshwater mound on the northern edge of the Rub' al Khali desert that historically held >80% of Abu Dhabi's remaining fresh groundwater. Intensive tube-well pumping vastly exceeds near-zero natural recharge, lowering water tables and causing upconing of deeper brackish groundwater. High evaporative demand coupled with saline irrigation accelerates secondary root-zone salinization, making coupled water-and-salt management central to Abu Dhabi groundwater governance (Law No. 5 and the Liwa Strategic Water Reserve).

### 1.2 Empirical Date Palm (*Phoenix dactylifera* L.) Water Use & Salinity Trials in the UAE
- **Controlled Saline Groundwater Trials — Al-Muaini et al. (2019a)** (*Agricultural Water Management*, 211: 123–131; DOI: `10.1016/j.agwat.2018.09.042`) [2]:
  - Measured actual transpiration ($\text{ET}_c$) of the UAE **'Lulu'** date palm cultivar over four years using compensation heat-pulse sap-flow sensors under **$S1 = 5\text{ dS/m}$** and **$S3 = 15\text{ dS/m}$** groundwater.
  - Peak mid-summer $\text{ET}_c$ reached **$190\text{ L tree}^{-1}\text{ d}^{-1}$** at $5\text{ dS/m}$ ($S1$, fruit yield $68\text{ kg tree}^{-1}$) but fell to **$130\text{ L tree}^{-1}\text{ d}^{-1}$** at $15\text{ dS/m}$ ($S3$, yield $46\text{ kg tree}^{-1}$) due to osmotic suppression of root water uptake, compared with conventional uniform farm watering up to **$275\text{ L tree}^{-1}\text{ d}^{-1}$**.
- **Commercial Farm Survey — Al-Muaini et al. (2019b)** (*Agricultural Water Management*, 223: 105702; DOI: `10.1016/j.agwat.2019.105702`) [3]:
  - Surveyed 10 commercial Abu Dhabi date palm farms using proximal canopy light interception ($\text{LI}$) and satellite fractional ground cover ($\text{FGC}$), finding median consumption of **$70\text{ kL tree}^{-1}\text{ yr}^{-1}$** (~10% of mature commercial palms $>100\text{ kL tree}^{-1}\text{ yr}^{-1}$) and establishing:

$$\text{ET}_c = 0.95 \times \text{LI} \times \text{ET}_0$$

  - Recommended an operational allocation target of **$1.5 \times \text{ET}_c$** (combining a 25% safety margin and a 25% leaching allowance) under Abu Dhabi Law No. 5. OasisGuard AI cites these savings strictly as literature motivation, never as software-achieved outcomes.

### 1.3 Verified Crop Salt-Tolerance Benchmarks (`config/thresholds.yaml`)
- **Primary Sources**: Maas & Hoffman (1977) [12]; Ayers & Westcot (1985, *FAO Paper 29 Rev. 1*, Table 4) [4]; Allen et al. (1998, *FAO Paper 56*) [1].
- Date palm is classified as **salt tolerant** with saturation-extract threshold $\text{EC}_{e,t} = 4.0\text{ dS/m}$ (at $25^\circ\text{C}$) and linear yield-decline slope $b = 3.6\%\text{ per dS/m}$ above $4.0\text{ dS/m}$, registered as `verified: true` in `config/thresholds.yaml`:

| Relative Yield Potential Tier | 100% (Default Target) | 90% (Exploratory) | 75% (Exploratory) | 50% (Reference) | 0% ($\text{EC}_{e,\max}$) | Slope $b$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Root-Zone $\text{EC}_e$ (dS/m at 25°C)** | **4.0** | **6.8** | **10.9** *(11)* | **17.9** *(18)* | **32.0** | **3.6% / dS/m** |
| **Ref. $\text{EC}_w$ (dS/m, ~15–20% LF)** | **2.7** | **4.5** | **7.3** | **12.0** | **21.0** | — |
| **OasisGuard Governance** | Actionable if gated | Review-only | Review-only | High-risk alert | Drip LR denominator | Context only |

*(Values `6.8 / 10.9 / 17.9 / 32.0` follow the exact Maas–Hoffman piecewise-linear slope $b = 3.6\%/\text{dS/m}$; FAO-29 Table 4 prints integer-rounded `11` and `18` at 75% and 50% potential.)*

### 1.4 Physicochemical Separation of EC Metrics & $25^\circ\text{C}$ Standardization
- **Primary Sources**: U.S. Salinity Laboratory Staff (1954, *USDA Handbook No. 60*) [24]; Rhoades, Chanduvi & Lesch (1999, *FAO Paper 57*) [15]; Corwin & Lesch (2005) [6]; Sheets & Hendrickx (1995) [17]; Hilhorst (2000) [10].

| Metric | Symbol | Physical Medium | Implemented OasisGuard Handling (`models.py`, `processor.py`, `virtual_station.py`) |
| :--- | :---: | :--- | :--- |
| **Irrigation Water EC** | $\text{EC}_w$ | Applied well / mainline water | Normalized from `dS/m`, `mS/cm`, or `µS/cm` (`1 dS/m = 1000 µS/cm`); drives FAO-29 leaching & frontier equations. |
| **Saturation Extract EC** | $\text{EC}_e$ | Lab extract from saturated soil paste | Gold-standard benchmark against Table 4 thresholds; requires actual timestamp (`recency_window_days = 30`). |
| **Pore-Water EC** | $\text{EC}_p$ ($\sigma_p$) | In-situ soil solution at field $\theta$ | Typically $\ge 2\times\text{EC}_e$ at field capacity; concentrates hyperbolically as soil dries. |
| **Bulk / Apparent Soil EC** | $\text{EC}_{\text{bulk}}$ ($\sigma_b$) | Composite solid + liquid + air matrix | **Strictly isolated (`bulk_sensor`)**; forbidden from threshold comparison as $\text{EC}_e$ without documented site calibration [6]. |

- **Temperature Standardization to $25^\circ\text{C}$ (`EQ-05`)**: Electrolytic conductivity rises by ~1.9%–2.1% per $^\circ\text{C}$ [6, 15, 24]. Both `validation/processor.py` and `virtual_station.py` implement the classical **USDA Handbook No. 60** linear compensation ($\alpha = 0.02\ ^\circ\text{C}^{-1}$), which tracks the **Sheets & Hendrickx (1995)** exponential EMI curve within $<1.5\%$ across $15\text{–}45^\circ\text{C}$ (Figure 1c):

$$\text{EC}_{25,\text{HB60}} = \frac{\text{EC}_T}{1 + 0.02(T - 25)}, \qquad f_{T,\text{SH95}} = 0.4470 + 1.4034 \, e^{-T / 26.815}$$

- **Dielectric Bulk-Sensor Boundary (`EQ-10`, Hilhorst, 2000 [10])**: Capacitive probes estimate pore-water conductivity via $\sigma_p = \epsilon_p \sigma_b / (\epsilon_b - \epsilon_{b=0})$, which is physically linear **only** for volumetric moisture $\theta \ge 0.10$ and $\sigma_p \le 3.0\text{ dS/m}$. Because Al Dhafra sandy soils irrigated with $5\text{–}15\text{ dS/m}$ water routinely violate both bounds, OasisGuard AI structurally blocks automatic `EC_bulk` $\to \text{EC}_e$ conversion across SQL constraints, FastAPI validation, and Virtual Field Station ingestion.

![Verified Salinity Physics Curves](figures/fig1_salinity_physics.png)

*Figure 1: Verified physicochemical relationships in OasisGuard AI: (a) Exact FAO-29 40–30–20–10 concentration factor $X(\text{LF})$ vs. discarded two-point approximation; (b) Maas & Hoffman (1977) / FAO-29 date palm tolerance tiers; (c) Implemented USDA Handbook No. 60 ($2\%/^\circ\text{C}$) vs. Sheets & Hendrickx (1995) $\text{EC}_{25}$ standardization.*

---

## 2. Deterministic Agronomic, Leaching & Target-Inversion Engine (Phase A)

### 2.1 FAO-56 Water Demand, Hargreaves Fallback & Rainfall Provenance
- **Primary Sources**: Allen et al. (1998, *FAO Paper 56*) [1]; Hargreaves & Samani (1985) [9].
- **Crop Evapotranspiration & Gross Volume (`EQ-01`, `EQ-04`)**: For irrigated area $A$ ($\text{m}^2$) and tree count $N_{\text{trees}}$, $1\text{ mm} \times 1\text{ m}^2 = 1\text{ L}$:

$$\text{ET}_c = K_c \times \text{ET}_0, \qquad I_n = \max(0,\ \text{ET}_c - P_e), \qquad I_g = \frac{I_n}{E_a \cdot (1 - \text{LF})}, \qquad V_L = I_g \times A$$

- **Climatic & Cultivar $K_c$ Context (`EQ-02`)**: FAO-56 Table 12 lists sub-humid date palm $K_c = 0.90 / 0.95 / 0.95$ ($\text{RH}_{\min}=45\%$, $u_2=2\text{ m/s}$, $h=8\text{ m}$); under hyper-arid advection ($\text{RH}_{\min}\approx 20\%$, $u_2\approx 3\text{ m/s}$), FAO-56 Eq. 62 raises $K_{c,\text{mid}}$ to $1.14$, matching regional UAE ranges ($0.60\text{–}1.18$). Because orchard age and canopy light interception vary widely across farms [3], `Kc` remains user-configurable rather than silently hardcoded by season.
- **Offline Temperature-Only $\text{ET}_0$ Fallback (`EQ-03`, `agronomy/et0_fallback.py`)**: Uses Hargreaves–Samani (FAO-56 Eq. 21–25, 52) with latent heat $\lambda = 2.45\text{ MJ kg}^{-1}$ ($1/2.45 \approx 0.408\text{ mm MJ}^{-1}\text{ m}^2$):

$$\text{ET}_0 = 0.0023 \cdot \left(\frac{R_a}{2.45}\right) \cdot (T_{\text{mean}} + 17.8) \cdot \sqrt{\max(0,\ T_{\max} - T_{\min})}$$

- **Rainfall Provenance Safeguard**: Model precipitation from NWP/reanalysis grids is exposed for meteorological context (`weather_model_precip_auto_subtracted = false`) and is never silently deducted from irrigation demand unless confirmed against `effective_rain_threshold = 5.0 mm` (`verified: false`).

### 2.2 FAO-29 Exact `40-30-20-10` Closure, Localized-Drip Nuance & Monotone Bisection (`S2_target`)
- **Reference Leaching Formulas (`EQ-06`, `EQ-07`, `agronomy/leaching.py`)** [4, 23]:

$$\text{LR}_{\text{conv}} = \frac{\text{EC}_w}{5\,\text{EC}_{e,t} - \text{EC}_w}, \qquad \text{LR}_{\text{drip}} = \frac{\text{EC}_w}{2\,\text{EC}_{e,\max}}$$

- **Exact 5-Point `40-30-20-10` Root-Zone Concentration Closure (`EQ-08`)** [4]: Averaging soil-water concentration across the five cumulative root-extraction boundaries $u \in \{0,\ 0.4,\ 0.7,\ 0.9,\ 1.0\}$ and halving for saturated-paste conversion ($\text{EC}_e \approx 0.5\,\text{EC}_{sw}$) reproduces published **FAO-29 Rev. 1 Table 3** reference concentration factors within $\le 0.06$ across $\text{LF} \in \{0.05,\ 0.10,\ 0.15,\ 0.20,\ 0.30,\ 0.40,\ 0.50\}$ ($X = 3.25,\ 2.05,\ \mathbf{1.59},\ 1.33,\ 1.04,\ 0.87,\ 0.76$ vs. published FAO-29 Table 3 values $3.2,\ 2.1,\ \mathbf{1.6},\ 1.3,\ 1.0,\ 0.9,\ 0.8$; notably at $\text{LF} = 0.15$, the analytical value $1.59$ rounds directly to the published Table 3 factor of $1.6$):

$$X(\text{LF}) = \frac{1}{10}\sum_{k=0}^{4} \frac{1}{1 - u_k(1 - \text{LF})}, \qquad \text{EC}_{e,\text{ss}}(\text{EC}_w, \text{LF}) = \text{EC}_w \cdot X(\text{LF})$$

- **Localized-Drip vs. 1-D Uniform Closure Disclosure (`LOCALIZED_DRIP_LIMITATION`)**: Under $\text{EC}_w = 6.0\text{ dS/m}$, high-frequency drip $\text{LR}_{\text{drip}} = 6 / 64 = 0.09375$ maintains moisture near the emitter core while pushing salts to the wetting-bulb perimeter; evaluating $\text{LF} = 0.09375$ through the 1-D uniform `40-30-20-10` closure yields conservative $\text{EC}_{e,\text{ss}} = 12.84\text{ dS/m}$ (`high` risk), intentionally triggering specialist review rather than silent approval.
- **Exact Monotone Bisection Target Inversion (`EQ-11`, `invert_steady_state_ece`)**: Since $X(\text{LF})$ is strictly decreasing on $(0, 1)$, Phase A solves $\text{EC}_{e,\text{ss}}(\text{EC}_w, \text{LF}) < \text{EC}_{e,\text{target}}$ to $10^{-12}$ tolerance in 80 bisection iterations over $[\max(\text{LF}_{\min}, \text{LR}),\ \text{LF}_{\max}]$ (`0.01..0.45`) to generate candidate **`S2_target`**:
  - At $\text{EC}_w = 2.5\text{ dS/m}$: $\text{LF}_{\text{req}} \approx 0.1486$ ($14.86\%$, rounded to $14.9\%$; $\text{EC}_{e,\text{ss}} = 4.00\text{ dS/m}$), strictly more exact and water-efficient than coarse grid stepping (Figure 2a).
  - At $\text{EC}_w = 6.0$ or $10.0\text{ dS/m}$: $\text{EC}_{e,\text{ss}}(\text{EC}_w, 0.45) = 4.87$ or $8.11\text{ dS/m} > 4.0\text{ dS/m}$; `invert_steady_state_ece` returns `feasible = False` (`target_infeasible_within_operational_lf_cap`) and omits `S2_target` (Figure 2b).
- **Steady-State Overestimation & Drainage Caveats**: Following **Letey et al. (2011)** [11] and **Tanji & Kielen (2002, *FAO Paper 61*)** [19], all steady-state outputs are disclosed as conservative equilibrium screening bounds assuming unobstructed subsurface drainage (neglecting calcite/gypsum precipitation, transient storage, and shallow water-table capillary rise [14, 18]).

![Phase A Target Inversion and Operational Feasibility](figures/fig2_tradeoff_frontier.png)

*Figure 2: (a) Phase A water–salinity frontier on the 50-palm block ($\text{EC}_w = 2.5\text{ dS/m}$, $\text{ET}_0 = 6.96\text{ mm/d}$, $K_c = 0.9$, $E_a = 85\%$), highlighting exact `S2_target` monotone bisection ($\text{LF} = 14.9\%$, $8.66\text{ kL/d}$); (b) Steady-state $\text{EC}_{e,\text{ss}}$ feasibility curves up to $\text{LF}_{\max} = 0.45$ across $2.5\text{–}15.0\text{ dS/m}$ wells.*

### 2.3 Evidence Gating & Real-Farm vs. Synthetic Advisory Separation
- **No Fabricated Timestamps**: Undated readings retain `timestamp = None` (`_is_recent() == False`) while safety-flagging undated soil readings $\ge 6.8\text{ dS/m}$.
- **Missing Water-Balance Gate**: Presence of $\text{EC}_w$ + low $\text{EC}_e$ without complete water balance (`applied_l` or `etc_l` missing) classifies as `insufficient_evidence` (`expert_review_required = True`).
- **Real-Farm Actionability Gate**: `select_recommendations()` strictly separates `synthetic_demonstration` from `real_farm_advisory`; for real farms, **no schedule is ever marked `"actionable"`** when recent dated laboratory $\text{EC}_e$ ($\le 30\text{ days}$) or confirmed subsurface drainage evidence is absent.

---

## 3. Uncertainty-Aware Screening & Measurement Intelligence (Phases B & C)

### 3.1 Common-Random-Numbers (CRN) Vectorized Monte Carlo (`decision/uncertainty.py`)
To quantify parameter sensitivity without hiding deterministic rules, Phase B evaluates all fixed candidates (`S0`, `S1`, `S2`, `S2_target`, and the 20-point frontier) simultaneously over identical NumPy random draws (`np.random.default_rng(seed=42)`, $N = 1,000$, Common Random Numbers):

$$\text{EC}_w^{(i)} \sim \mathcal{N}_{\text{trunc}}\left(\text{EC}_w,\ (0.15\,\text{EC}_w)^2\right)\ \text{on}\ [0,\ 2.5\,\text{EC}_w], \qquad \text{ET}_0^{(i)} \sim \mathcal{N}_{\text{trunc}}\left(\text{ET}_0,\ (0.12\,\text{ET}_0)^2\right)\ \text{on}\ [0,\ 2.5\,\text{ET}_0]$$

$$K_c^{(i)} \sim \mathcal{U}(\max(0.05, K_c - 0.10),\ \min(1.50, K_c + 0.10)), \qquad E_a^{(i)} \sim \mathcal{U}(\max(35\%, E_a - 7.5\%),\ \min(98\%, E_a + 5.0\%))$$

- **Honest Non-Finite Quantiles & Uncalibrated Disclosure (`EQ-12`)**: Every distribution carries `field_calibrated = False`; constraint satisfaction rates ($\ge 85\%$) and water-demand failure limits ($\le 5\%$) are explicitly labeled **assumed screening rates, not empirical field probabilities**. Whenever a sample experiences zero drainage ($\text{LF}^{(i)} = 0$ with $\text{EC}_w^{(i)} > 0$), full-sample order statistics retain $+\infty$ (`null` with `*_unbounded = true` in strict RFC-8259 JSON) alongside `non_finite_ece_fraction` and conditional `finite_only_*` percentiles.
- **Guardrail Invariance**: Monte Carlo satisfaction never relaxes deterministic `specialist_review_required` or missing-evidence blocks, strictly distinguishing `min_water_robust_alternative` ($10.26\text{ kL/d}$ at $\text{LF}=28\%$, $86.8\%$ satisfaction in Figure 3a) from `actionable = False`.

### 3.2 Counterfactual Decision-Sensitivity Measurement Intelligence (`decision/measurement_intelligence.py`)

Phase C answers *"Which measurement should the grower or specialist collect next?"* in two strict tiers:

1. **Tier 1 — Discrete Blocking Evidence Gaps**: Surfaces missing $\text{EC}_w$, missing/undated/stale ($>30\text{ d}$) laboratory $\text{EC}_e$, uncalibrated `EC_bulk`, or unconfirmed drainage before continuous refinement.
2. **Tier 2 — Calculated CRN Counterfactual Sensitivity**: Holds each uncertain input ($\text{ET}_0$, $E_a$, $K_c$, $\text{EC}_w$) at its nominal value one at a time while keeping the other three uncertain on the exact same CRN draws, ranking strictly by calculated `feasibility_unlocked`, `robust_volume_reduction_l`, `satisfaction_gain_pct`, and `ece_band_width_reduction_ds_m` (Figure 3b)—while explicitly setting `formal_evpi_claimed = False`.

![Phase B Monte Carlo Uncertainty Envelope and Phase C Sensitivity Ranking](figures/fig3_mc_uncertainty_and_sensitivity.png)

*Figure 3: Live `oasisguard` Phase B & C outputs ($50\text{ palms}$, $1,000\text{ m}^2$, $\text{EC}_w = 2.5\text{ dS/m}$, $\text{ET}_0 = 6.96\text{ mm/d}$, $K_c = 0.9$, $E_a = 85\%$, $N = 1,000$ CRN samples): (a) Median `p50` and `p05–p95` root-zone $\text{EC}_{e,\text{ss}}$ envelope identifying `Frontier (LF=28%)` ($10.26\text{ kL/d}$) as minimum-water robust candidate; (b) Calculated CRN counterfactual decision-sensitivity ranking.*

---

## 4. 365-Day Historical Al Dhafra Reanalysis Simulation (Phase D)

### 4.1 Verified 2025 Liwa Oasis (Mezaira'a) ERA5 / ERA5-Land Archive
- **Primary Sources**: Hersbach et al. (2020, *QJRMS*, DOI: `10.1002/qj.3803`) [25]; Muñoz-Sabater et al. (2021, *ESSD*, DOI: `10.5194/essd-13-4349-2021`) [26]; Open-Meteo Historical Weather API (CC BY 4.0 / Copernicus C3S) [20].
- **Archive Integrity (`data/historical/al_dhafra_liwa_2025.json`)**: Requested Mezaira'a / Liwa (`23.1333° N, 53.7833° E`; resolved grid `23.163443° N, 53.81152° E`, elevation `101.0 m`, `Asia/Dubai`), spanning **365 consecutive calendar days** (`2025-01-01` to `2025-12-31`, `0` missing values, canonical SHA-256 checksum verified on load).
- **2025 Reanalysis Climatology**: Cumulative annual $\text{ET}_0 = \mathbf{2,540.6\text{ mm}}$ (daily mean $6.96\text{ mm/d}$, range $2.02\text{–}13.28\text{ mm/d}$): Winter mean $4.05\text{ mm/d}$ ($\overline{T}_{\max} = 25.7^\circ\text{C}$), Spring $8.26\text{ mm/d}$ ($37.9^\circ\text{C}$), Summer $9.35\text{ mm/d}$ ($44.7^\circ\text{C}$), Autumn $6.10\text{ mm/d}$ ($36.8^\circ\text{C}$). Total model precipitation ($21.2\text{ mm}$) is never auto-subtracted (`Pe = 0 mm/d`).

### 4.2 Multi-Policy Annual & Seasonal Evaluation (`decision/historical_simulation.py`)
Evaluated on a synthetic 50-palm drip block ($A = 1,000\text{ m}^2$, $K_c = 0.9$, $E_a = 85\%$, $P_e = 0\text{ mm/d}$, `seed = 42`, $400$ shared CRN samples/day—yielding identical annual totals at $500$ samples/day) following Gu et al. (2020) [8] scheduling categories. Across the 2025 Liwa archive ($\text{ET}_0 = 2,540.6\text{ mm/yr}$), modeled **net crop evapotranspiration ($\text{ET}_c = K_c \cdot \text{ET}_0$)** is $2,286.5\text{ m}^3\text{/yr}$ ($45.7\text{ m}^3\text{/palm/yr}$), while gross irrigation volumes below additionally incorporate delivery efficiency ($E_a$), salt-leaching fraction ($\text{LF}$), and CRN uncertainty margins:

| Scenario Regime & Policy | Annual Applied Volume ($\text{m}^3\text{/yr}$) | Gross Applied Per Palm ($\text{m}^3\text{/palm/yr}$) | Feasible / Withheld Days | Nominal Water-Failure Days | Nominal Salinity-Exceedance Days | Modeled $\Delta$ vs. Fixed Baseline |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Regime 1: Flat Baseline (`8,000 L/d`, `ECw = 2.5 dS/m`, `demo:normal`)** | | | | | | |
| `S0` Fixed Calendar Baseline (`8,000 L/d`) | `2,920.0` | `58.4` | `365 / 0` | **`163`** | **`204`** | — |
| `S1` Weather / Crop-Only (`LF = 0`) | `2,690.0` | `53.8` | `365 / 0` | `0` | **`365`** | `-7.88%` *(unsafe)* |
| **Phase B Uncertainty-Aware Robust (`ECw = 2.5 dS/m`)** | **`3,744.4`** | **`74.9`** | **`365 / 0`** | **`0`** | **`0`** | **`+28.23%`** *(fixes deficit)* |
| **Regime 2a: Excess Baseline — Research Dossier Brackish Benchmark (`12,000 L/d`, `ECw = 2.5 dS/m`)** | | | | | | |
| `S0` Excess Fixed Baseline (`12,000 L/d`) | `4,380.0` | `87.6` | `365 / 0` | `13` *(peak summer)* | `53` | — |
| **Phase B Uncertainty-Aware Robust (`ECw = 2.5 dS/m`)** | **`3,744.4`** | **`74.9`** | **`365 / 0`** | **`0`** | **`0`** | **`-14.51%`** (`-635.6 m³`) |
| **Regime 2b: Excess Baseline — Final Demo Video Preset (12,000 L/d, ECw = 1.2 dS/m, `demo:excess`)** | | | | | | |
| `S0` Excess Fixed Baseline (12,000 L/d) | `4,380.0` | `87.6` | `365 / 0` | `13` *(peak summer)* | `22` | — |
| **Phase B Uncertainty-Aware Robust (`ECw = 1.2 dS/m`)** | **`3,441.8`** | **`68.8`** | **`365 / 0`** | **`0`** | **`0`** | **`-21.42%`** (`-938.2 m³`) |
| **Regime 3: High Salinity (8,000 L/d, ECw = 10.0 dS/m, `demo:high_salinity`)** | | | | | | |
| **Phase B Uncertainty-Aware Robust (`ECw = 10.0 dS/m`)** | `None` *(withheld)* | `None` | **`0 / 365`** | — | — | `None` *(never `0 L` saved)* |

### 4.3 Reconciling the Two Modeled Water-Reduction Figures (`14.51%` vs. `21.42%`)

To prevent any ambiguity between the **Research Dossier brackish-well benchmark (`14.51%`)** and the **Final Demonstration Video walkthrough (`21.42%`, Scene 4 `01:09–01:46` of `https://www.youtube.com/watch?v=G0EWEUMcWp0`, verified in `docs/demo/OasisGuard_Final_Narration_Transcript.md` and `docs/demo/VERIFICATION_SUMMARY.md`)**, Table 4.3 documents the complete parameter configurations of both runs. Both runs evaluate the **exact same 4,380.0 m³/year (12,000 L/day) fixed baseline** over the same 365-day 2025 Liwa ERA5 archive using identical deterministic and CRN Monte Carlo code (`run_historical_simulation`); **both figures are modeled steady-state screening outputs, never measured field water savings**:

| Input / Output Parameter | Research Dossier Benchmark (Regime 2a) | Final Demo Video Preset (Regime 2b, `demo:excess`) | Why the Modeled Output Differs |
| :--- | :---: | :---: | :--- |
| **Weather Archive & Span** | Liwa 2025 ERA5 (365 d, $\text{ET}_0 = 2,540.6\text{ mm}$) | Liwa 2025 ERA5 (365 d, $\text{ET}_0 = 2,540.6\text{ mm}$) | Identical daily meteorological forcing (`Pe = 0.0 mm/d`). |
| **Block Geometry & Crop Params** | 50 palms, $1,000\text{ m}^2$, $K_c = 0.9$, Drip $E_a = 85\%$ | 50 palms, $1,000\text{ m}^2$, $K_c = 0.9$, Drip $E_a = 85\%$ | Identical net $\text{ET}_c = 2,286.5\text{ m}^3\text{/yr}$ & `S1` $= 2,690.0\text{ m}^3\text{/yr}$. |
| **Fixed Baseline Schedule (`S0`)** | **12,000 L/day (4,380.0 m³/year)** | **12,000 L/day (4,380.0 m³/year)** | Identical over-irrigated calendar baseline (87.6 m³/palm/yr). |
| **CRN Monte Carlo Config** | `seed=42`, `N=400` (`=500`), $\ge 85\%$ sat, $\le 5\%$ wf | `seed=42`, `N=400` (`=500`), $\ge 85\%$ sat, $\le 5\%$ wf | Identical uncertainty priors ($\text{EC}_w \pm 15\%$, $\text{ET}_0 \pm 12\%$, $K_c \pm 0.10$, $E_a\ [-7.5,+5.0]\%$). |
| **Irrigation-Water Salinity ($\text{EC}_w$)** | **2.5 dS/m** *(moderately brackish well)* | **1.2 dS/m** *(`Demo farm · Excess irrigation`)* | **Sole differing input** (`backend/app/static/app.js` `demo:excess`). |
| **Nominal Target LF (`S2_target`)** | **14.86%** (for $\text{EC}_{e,\text{ss}} < 4.0\text{ dS/m}$) | **4.82%** (for $\text{EC}_{e,\text{ss}} < 4.0\text{ dS/m}$) | Higher $\text{EC}_w$ requires >3× greater nominal leaching fraction. |
| **Selected Robust Frontier Tier** | `Frontier (LF=28%)` (mean sat $= 86.0\%$) | `Frontier (LF=22%)` (mean sat $= 91.8\%$) | Lower $\text{EC}_w$ needs a smaller leaching + uncertainty buffer. |
| **Modeled Annual Robust Volume** | **3,744.4 m³/year** (74.9 m³/palm/yr) | **3,441.8 m³/year** (68.8 m³/palm/yr) | 302.6 m³/year extra leaching required at $\text{EC}_w = 2.5\text{ dS/m}$. |
| **Modeled Reduction vs. 4,380 m³/yr** | **14.51%** (-635.6 m³/yr, 0 fail days) | **21.42%** (-938.2 m³/yr, 0 fail days) | **Modeled screening difference only** (`advisory_only = true`). |

**Key Scientific Insights & Regional Literature Context (Figure 4)**:

1. **Why Flat Schedules Fail Both Ways**: An `8,000 L/d` flat schedule over-irrigates in winter (`720.0 m³` vs. `537.5 m³` robust at $\text{EC}_w = 2.5\text{ dS/m}$) yet fails crop demand on `163` spring/summer days and exceeds $4.0\text{ dS/m}$ steady-state salinity on `204` days.
2. **Distinguishing Crop Evapotranspiration ($\text{ET}_c$) from Gross Applied Irrigation (Regional Context, Not Direct Validation)**: In OasisGuard's synthetic 50-palm demonstration block (`20 m²` irrigated area per palm), modeled **net crop evapotranspiration ($\text{ET}_c$)** is `45.7 m³/palm/yr`, whereas modeled **gross applied irrigation** rises to `68.8 m³/palm/yr` at $\text{EC}_w = 1.2\text{ dS/m}$ and `74.9 m³/palm/yr` at $\text{EC}_w = 2.5\text{ dS/m}$ once drip delivery efficiency ($E_a = 85\%$), FAO-29 salt leaching, and CRN safety margins are included. In published regional literature, Al-Muaini et al. (2019b) [3] report a UAE commercial-farm median of `70 m³/palm/yr` (`70 kL/tree/yr`) for **actual tree crop evapotranspiration ($\text{ET}_c$)** across mature commercial orchards and explicitly distinguish crop water use from gross irrigation application (recommending operational irrigation allocations up to $1.5 \times \text{ET}_c$ to accommodate safety and leaching allowances). Because tree water consumption ($\text{ET}_c$) and gross applied irrigation are related but physically distinct quantities—and commercial orchard canopy sizes and spacings differ from the synthetic `20 m²/palm` block—Al-Muaini et al. (2019a, 2019b) [2, 3] are presented strictly as **regional scientific context** motivating salinity-aware leaching allowances rather than direct empirical validation of OasisGuard's modeled irrigation volumes.
3. **Why Pure ET-Matching (`S1`) Is Dangerous Under Brackish Wells**: `S1` cuts gross water to `2,690.0 m³/yr` (`53.8 m³/palm/yr`) with `0` water failures, but incurs **`365 / 365` nominal steady-state salinity exceedances** (`LF = 0`).
4. **Seasonal Reallocation Under Over-Irrigation (`14.51%` at `2.5 dS/m` vs. `21.42%` at `1.2 dS/m`)**: Against `12,000 L/d` (`4,380.0 m³/yr`), the robust policy reduces modeled annual application by **`14.51%` (`635.6 m³/yr`, winter `-50.2%`)** at $\text{EC}_w = 2.5\text{ dS/m}$ and by **`21.42%` (`938.2 m³/yr`, winter `-54.2%`)** at $\text{EC}_w = 1.2\text{ dS/m}$, while adding targeted summer leaching buffer on the `13` hottest days to eliminate both water-demand and steady-state salinity failures (`0 / 0`).
5. **Infeasibility & Non-Transient Honesty**: Under $\text{EC}_w = 10.0\text{ dS/m}$, all `365` days return `withheld_infeasible` (`annual_volume = None`), preventing withheld days from masquerading as water savings; all daily records enforce `steady_state_not_transient_trajectory = True` and `actionable = False`.

![2025 Liwa ERA5 Multi-Policy Historical Simulation](figures/fig4_liwa_2025_historical_simulation.png)

*Figure 4: Live Phase D 365-day simulation on verified 2025 Liwa ERA5 reanalysis (`23.16°N, 53.81°E`, $50\text{ palms}$, $1,000\text{ m}^2$, $400$ CRN samples/day): (a) Daily irrigation trajectories comparing Uncertainty-Aware Robust at $\text{EC}_w = 2.5\text{ dS/m}$ (`3,744.4 m³/yr`, `-14.51%` vs. `12 kL/d`) and $\text{EC}_w = 1.2\text{ dS/m}$ (`3,441.8 m³/yr`, `-21.42%` vs. `12 kL/d`), Crop-Only `S1`, Excess Fixed (`12 kL/d`), and Flat Fixed (`8 kL/d`); (b) Seasonal modeled volume reallocation (`m³`).*

---

## 5. System Architecture, Virtual Field Station & Conditional ML Boundary

### 5.1 Conditional Machine-Learning Gate Outcome (`NO-GO` Enforced Honestly)
Consistent with Section 7 of the research proposal and **Roberts et al. (2017)** [16], **Chai & Draxler (2014)** [5], and **Moriasi et al. (2007)** [13], training a salinity predictor requires repeated, co-registered laboratory $\text{EC}_e$ time series, irrigation volumes, and $\text{EC}_w$ across multiple farm blocks. Because no openly licensed dataset meeting all longitudinal alignment criteria was verified during the hackathon data audit, `backend/app/domain/forecasting.py` explicitly enforces **`available = False`, `model_trained = False`, `predictions_served = False`**, serving zero synthetic ML forecasts while documenting exact prerequisites for future chronological and farm-grouped block cross-validation against naive persistence ($\hat{y}_{t+1} = y_t$).

### 5.2 Virtual Farm Root-Zone Profile & Phase 9/9.1/`v0.8.1` ESP32 Virtual Field Station Prototype
- **4-Layer Conceptual Root-Zone Visualizer (`src/oasisguard/virtual_farm.py`)**: Renders the analytical `40-30-20-10` depth-quarter concentration gradient (`0–30`, `30–60`, `60–90`, `90–120 cm`) in EN/AR HTML5 canvas without claiming transient solute-transport simulation.
- **Simulated ESP32-S3 Telemetry Integration (`backend/app/domain/virtual_station.py`, `docs/iot_hardware_architecture.md`)**:
  - Models a solar ESP32-S3 node (`esp32-s3-sim-aldhafra-01`, `15 min` cadence) across 4 deterministic scenarios (`normal`, `excess_irrigation`, `high_salinity`, `sensor_failure`), performing unit conversions (`µS/cm ↔ dS/m`, `L/min → m³/hr → L/day`) and USDA HB-60 $\text{EC}_{25}$ compensation.
  - **Quarantine, Stale-Telemetry & Localization Snapshot Integrity (Phase 9.1 & `v0.8.1`)**: Rejects non-finite, out-of-range, faulted, future-dated, or stale (`> 3600 s`) frames; forwards **only** valid `irrigation_water_ec25_ds_m` (`kind="ecw"`) and `delivered_irrigation_volume_l` tagged `SIMULATED TELEMETRY`; quarantines `bulk_soil_ec` (`equivalent_to_lab_ece = false`); preserves the authoritative `state.activeSnapshot` (`Last valid analysis — outdated telemetry`) across `EN ↔ AR` localization toggles and tab transitions via `refreshVirtualFarmLocalization()` and `getEffectiveAnalysisPayload()` without overwriting retained telemetry with manual configuration defaults; withholds current irrigation advice across Home, Copilot, voice briefings, and SHA-256 stamped reports whenever telemetry is stale; and keeps `/api/v1/iot/contract` at `connected: false` with zero valve actuation.

### 5.3 Bilingual Responsive PWA, Cache Revalidation, Grounded Copilot & Cloud Voice (`v0.8.1`)
- **Architecture & PWA Revalidation Hardening (`backend/app/main.py`, `index.html`, `sw.js`)**: FastAPI + SQLite backend (`HttpOnly; Secure` session isolation, CSRF protection, `Cache-Control: no-store` on `/api/*`) powering a responsive **Mobile-First PWA** (`390×844` mobile, `768×1024` tablet, `1440×900` laptop to `5120×2880` 5K UHD) and legacy Streamlit interface in English LTR and Arabic RTL. Following the full `222 / 222` automated release gate on `9505f8c` (and `v0.8.1` tag `20840f9`), production hotfix `2414738`—verified by `7` targeted automated tests—synchronizes versioned `/static/app.js?v=...` and `/static/styles.css?v=...` shell asset bindings between `index.html` and `sw.js` (`oasisguard-shell-v094`) alongside `Cache-Control: no-cache, must-revalidate` on shell endpoints (`/`, `/sw.js`, `/static/app.js`, `/static/styles.css`), guaranteeing deterministic CDN/browser cache revalidation without breaking offline Service Worker shell caching.
- **Grounded Bilingual Copilot & Context-Aware Cloud TTS (`Charon`)**: Explains deterministic engine outputs in `Practical Guidance` or `Scientific Analysis` modes (`gemini-2.5-flash` with `gemini-3.1-flash-lite` 503 failover and deterministic offline fallback), blocks crop-only prescriptions on routine water questions, and delivers natural EN/AR spoken summaries via browser `SpeechSynthesis` and Gemini Cloud TTS (`Charon`, `Aoede`, `Sulafat` via `gemini-3.8-flash-lite-tts` with `gemini-3.1-flash-tts-preview` failover, verified zero prompt leakage across all 10 narration segments in `docs/demo/VERIFICATION_SUMMARY.md`). Release `v0.8.1` (`voice_accessibility.py`, `tts.py`) restricts speech expansion of `In` (*"net irrigation requirement"* in English and its localized Arabic equivalent) strictly to mathematical formulas (`In = ...`, `Ig = In / Ea`, `ETc − Pe = In`) so ordinary English prepositions (*"In Al Dhafra"*, *"In this scenario"*) are never misspoken.

---

## 6. Four-Tier Verification, QA Gate (`9505f8c` + `2414738`) & Practical User Feedback (`U01`–`U03`)

### 6.1 Four-Tier Validation Hierarchy & Proposal Section 9 Fulfillment

| Validation Tier / Proposal Metric | Status | Verified Evidence in Repository (`v0.8.1` / `9505f8c` → `2414738`) |
| :--- | :---: | :--- |
| **1. Equation & Benchmark Verification** | **Verified (Pass)** | Hand-calculated FAO-56/29 benchmarks (`12.8364 dS/m` drip S2 to `10^-12`; Table 3 `X(LF)` within `≤ 0.06`; `S2_target` bisection; Maas–Hoffman points; HB-60 `EC25`). |
| **2. Automated Unit, API, E2E & Cloud QA** | **222 / 222 + 7 Hotfix** | **Full `222 / 222` gate passed on `9505f8c`** (`184 / 184` Pytest unit/scientific/API/voice/VFS tests + `38 / 38` Playwright tests across Chromium, Firefox & WebKit: `0` WCAG 2.1 AA contrast violations, `0px` overflow across desktop/5K + Retina mobile/tablet viewports, EN↔AR stale-telemetry preservation; progression `102 → 214 → 216 → 219 → 222`), **followed by `7` targeted tests for production PWA hotfix `2414738`** + **`19 / 19` Live HTTPS Render Staging Checks** (`1.37s` cold / `0.29s` warm 365-day simulation). |
| **3. Genuine External Usability & User Feedback** | **3 Real Reviewers** | Qualitative external user reviews (`U01` Environmental engineer via Google Meet; `U02` Engineering student written review; `U03` Practical user feedback from farming experience on 18 Dec 2026) in `docs/usability_results_template.md`. All 5 `U01`/`U02` EN/AR UX improvements shipped; **`U03` represents practical user feedback rather than formal agronomic validation**, with roadmap suggestions recorded transparently without claiming implementation; uncollected numerical SUS/timings marked *Not collected* [22]. |
| **4. Formal Agronomic Field & Hardware Validation** | *Pending (Future)* | Multi-season Al Dhafra lysimeter/sap-flow $K_c$ calibration, catch-can uniformity, paired lab $\text{EC}_e$ curves, and Phases 10–12 physical ESP32 bench/shadow pilot remain future work. |

### 6.2 Genuine External Usability Improvements (`U01`, `U02`) & Practical User Feedback (`U03`)
1. **Simplify UI & Bulletize Explanations (`U01`, `U02` — Implemented)**: Refactored Farm Dashboard guidance and salinity trade-off text into concise bilingual bullet points (`en.json`, `ar.json`, `app.js`).
2. **Clarify Why Daily Water Figures Differ (`U02` — Implemented)**: Added bilingual *"Why do the daily water numbers differ?"* breakdown contrasting *Crop Water Need*, *Baseline Irrigation*, and *Salt-Safe Alternative*.
3. **Explain Specialist Review Under Low Salinity Risk (`U02` — Implemented)**: Added automatic EN/AR callout explaining missing field drainage / lab $\text{EC}_e$ confirmation whenever modeled risk is `low` yet `recommendation_status == "feasible_requires_review"`.
4. **Plain-Language Glossary & Clean Weather Provenance (`U02` — Implemented)**: Added bilingual *Simple Terms Guide* (`ECw` vs. `ECe`, leaching, baseline) and localized weather-provenance labeling.
5. **Practical User Feedback from Farming Experience (`U03`, 18 Dec 2026 — Practical User Feedback, Not Formal Agronomic Validation)**: An external reviewer with practical farming experience provided qualitative user feedback on the working interface—finding the bilingual layout visually clear, noting that the built-in per-palm vs. whole-farm explanation resolved initial confusion, appreciating from a practical user perspective that OasisGuard prompts soil and drip checks prior to reducing water, and highlighting voice-assisted guidance plus the AI Assistant as particularly accessible for older farmers. The reviewer also questioned whether synthetic demonstration volumes reflect real peak-summer and saline-groundwater conditions—reinforcing why site-specific farm measurements and formal field calibration remain essential—and suggested six future roadmap items (simplified seasonal controls, water/electricity cost estimates, SMS notifications, multi-plot management, easier simulation onboarding, and affordable physical sensor integration). **`U03` is documented strictly as practical user feedback rather than formal agronomic validation or evidence of measured water savings, and no implementation of the newly suggested roadmap features is claimed.**

### 6.3 Canonical Equation-to-Code Traceability Matrix (`EQ-01`–`EQ-12`)

| ID | Quantity / Mechanism | Reference | Production Implementation | Automated Verification Suite |
| :---: | :--- | :--- | :--- | :--- |
| `EQ-01` | Crop demand $\text{ET}_c = K_c \cdot \text{ET}_0$ & volume | FAO-56 [1] | `backend/app/domain/irrigation.py` | `backend/tests/test_irrigation.py` |
| `EQ-02` | Arid $K_c$ climate context (FAO-56 Eq. 62) | FAO-56 [1]; Al-Muaini [2, 3] | `config/thresholds.yaml`, user `kc` | `tests/test_v06_validation.py` |
| `EQ-03` | Offline Hargreaves–Samani ($R_a / 2.45$) | Hargreaves [9]; FAO-56 [1] | `src/oasisguard/agronomy/et0_fallback.py` | `tests/test_v03_science.py` |
| `EQ-04` | Gross depth $I_n / (E_a(1-\text{LF}))$ & efficiency sync | FAO-29 / 56 [1, 4] | `src/oasisguard/decision/scenarios.py` | `tests/test_v080_phase_a_scientific.py` |
| `EQ-05` | $\text{EC}_{25}$ standardization (HB-60 & SH95 ref.) | USDA HB-60 [24]; SH95 [17] | `validation/processor.py`, `virtual_station.py` | `tests/test_v06_validation.py`, `test_v090_*.py` |
| `EQ-06` | Conventional surface $\text{LR} = \text{EC}_w/(5\text{EC}_{e,t}-\text{EC}_w)$ | Rhoades [23]; FAO-29 [4] | `src/oasisguard/agronomy/leaching.py` | `tests/test_v03_science.py`, `test_v05_*.py` |
| `EQ-07` | High-freq drip $\text{LR} = \text{EC}_w/(2\text{EC}_{e,\max})$ + limit | FAO-29 [4]; Keller [23] | `src/oasisguard/agronomy/leaching.py` | `tests/test_v080_phase_a_scientific.py` |
| `EQ-08` | Exact 5-point `40-30-20-10` $X(\text{LF})\cdot\text{EC}_w$ | FAO-29 Table 3 [4] | `src/oasisguard/agronomy/leaching.py` | `tests/test_v06_validation.py` |
| `EQ-09` | Maas–Hoffman $4.0 / 6.8 / 10.9\text{ dS/m}$ context | Maas & Hoffman [12] | `src/oasisguard/agronomy/leaching.py` | `tests/test_v080_phase_a_scientific.py` |
| `EQ-10` | Strict `EC_bulk` isolation & Hilhorst bounds | Corwin [6]; Hilhorst [10] | `salinity_rules.py`, `iot.py`, `virtual_station.py` | `backend/tests/test_salinity.py`, `test_v090_*.py` |
| `EQ-11` | Monotone bisection target inversion (`S2_target`) | Numerical inverse of `EQ-08` | `leaching.py::invert_steady_state_ece` | `tests/test_v061_frontier_gating.py` |
| `EQ-12` | CRN Monte Carlo, counterfactual MI & ERA5 365d sim | ERA5 [25, 26]; FAO-29/56 | `uncertainty.py`, `measurement_intelligence.py`, `historical_simulation.py` | `tests/test_v080_phase_{b,c,d}_*.py`, `test_v080_review_corrections.py` |

---

## 7. Complete Verified Bibliography

1. **Allen, R. G., Pereira, L. S., Raes, D., & Smith, M.** (1998). *Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements*. FAO Irrigation and Drainage Paper No. 56. Rome: FAO. https://www.fao.org/4/X0490E/x0490e00.htm
2. **Al-Muaini, A., Green, S., Dakheel, A., Abdullah, A.-H., Abou Dahr, W. A., Dixon, S., Kemp, P., & Clothier, B.** (2019a). Irrigation management with saline groundwater of a date palm cultivar in the hyper-arid United Arab Emirates. *Agricultural Water Management*, 211, 123–131. https://doi.org/10.1016/j.agwat.2018.09.042
3. **Al-Muaini, A., Green, S., Abou Dahr, W. A., Kennedy, L., Kemp, P., Dawoud, M., & Clothier, B.** (2019b). Water use and irrigation requirements for date palms on commercial farms in the hyper-arid United Arab Emirates. *Agricultural Water Management*, 223, 105702. https://doi.org/10.1016/j.agwat.2019.105702
4. **Ayers, R. S., & Westcot, D. W.** (1985). *Water Quality for Agriculture*. FAO Irrigation and Drainage Paper No. 29 (Rev. 1). Rome: FAO. https://www.fao.org/4/T0234E/T0234E00.htm
5. **Chai, T., & Draxler, R. R.** (2014). Root mean square error (RMSE) or mean absolute error (MAE)? – Arguments against avoiding RMSE in the literature. *Geoscientific Model Development*, 7, 1247–1250. https://doi.org/10.5194/gmd-7-1247-2014
6. **Corwin, D. L., & Lesch, S. M.** (2005). Apparent soil electrical conductivity measurements in agriculture. *Computers and Electronics in Agriculture*, 46(1–3), 11–43. https://doi.org/10.1016/j.compag.2004.10.005
7. **Fragaszy, S., & McDonnell, R.** (2017). *Oasis at a Crossroads: Agriculture and Groundwater in Liwa*. IWMI/USAID Project Report No. 15. International Water Management Institute. https://gw-mena.iwmi.org/wp-content/uploads/sites/3/2017/04/Rep.15-Groundwater-governance-in-Liwa-oasis-report_final_cover.pdf
8. **Gu, Z., Qi, Z., Burghate, R., Yuan, S., Jiao, X., & Xu, J.** (2020). Irrigation scheduling approaches and applications: A review. *Journal of Irrigation and Drainage Engineering*, 146(6), 04020007. https://doi.org/10.1061/(ASCE)IR.1943-4774.0001464
9. **Hargreaves, G. H., & Samani, Z. A.** (1985). Reference crop evapotranspiration from temperature. *Applied Engineering in Agriculture*, 1(2), 96–99. https://doi.org/10.13031/2013.26773
10. **Hilhorst, M. A.** (2000). A pore water conductivity sensor. *Soil Science Society of America Journal*, 64(6), 1922–1925. https://doi.org/10.2136/sssaj2000.6461922x
11. **Letey, J., Hoffman, G. J., Hopmans, J. W., Grattan, S. R., Suarez, D. L., Corwin, D. L., Oster, J. D., Wu, L., & Amrhein, C.** (2011). Evaluation of soil salinity leaching requirement guidelines. *Agricultural Water Management*, 98(4), 502–506. https://doi.org/10.1016/j.agwat.2010.08.009
12. **Maas, E. V., & Hoffman, G. J.** (1977). Crop salt tolerance—Current assessment. *Journal of the Irrigation and Drainage Division*, 103(2), 115–134. https://doi.org/10.1061/JRCEA4.0001137
13. **Moriasi, D. N., Arnold, J. G., Van Liew, M. W., Bingner, R. L., Harmel, R. D., & Veith, T. L.** (2007). Model evaluation guidelines for systematic quantification of accuracy in watershed simulations. *Transactions of the ASABE*, 50(3), 885–900. https://doi.org/10.13031/2013.23153
14. **Raes, D., Steduto, P., Hsiao, T. C., & Fereres, E.** (2009). AquaCrop—The FAO crop model to simulate yield response to water: II. Main algorithms and software description. *Agronomy Journal*, 101(3), 438–447. https://doi.org/10.2134/agronj2008.0140s
15. **Rhoades, J. D., Chanduvi, F., & Lesch, S. M.** (1999). *Soil Salinity Assessment: Methods and Interpretation of Electrical Conductivity Measurements*. FAO Irrigation and Drainage Paper No. 57 (ISBN 92-5-104281-0). Rome: FAO. https://www.fao.org/3/x2002e/x2002e.pdf
16. **Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., Hauenstein, S., Lahoz-Monfort, J. J., Schröder, B., Thuiller, W., Warton, D. I., Wintle, B. A., Hartig, F., & Dormann, C. F.** (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913–929. https://doi.org/10.1111/ecog.02881
17. **Sheets, K. R., & Hendrickx, J. M. H.** (1995). Noninvasive soil water content measurement using electromagnetic induction. *Water Resources Research*, 31(10), 2401–2409. https://doi.org/10.1029/95WR01951
18. **Steduto, P., Hsiao, T. C., Raes, D., & Fereres, E.** (2009). AquaCrop—The FAO crop model to simulate yield response to water: I. Concepts and underlying principles. *Agronomy Journal*, 101(3), 426–437. https://doi.org/10.2134/agronj2008.0139s
19. **Tanji, K. K., & Kielen, N. C.** (2002). *Agricultural Drainage Water Management in Arid and Semi-Arid Areas*. FAO Irrigation and Drainage Paper No. 61. Rome: FAO. https://www.fao.org/4/Y4263E/y4263e00.htm
20. **Open-Meteo** (2026). *Historical Weather & Forecast API Documentation (`et0_fao_evapotranspiration`, CC BY 4.0)*. https://open-meteo.com/en/docs/historical-weather-api
21. **International Center for Biosaline Agriculture (ICBA)** (2026). *ICBA Open Data Portal*. https://data.biosaline.org/
22. **Brooke, J.** (1996). SUS: A "quick and dirty" usability scale. In P. W. Jordan, B. Thomas, B. A. Weerdmeester, & I. L. McClelland (Eds.), *Usability Evaluation in Industry* (pp. 189–194). London: Taylor & Francis.
23. **Rhoades, J. D.** (1974). Drainage for salinity control. In J. van Schilfgaarde (Ed.), *Drainage for Agriculture* (Agronomy Monograph No. 17, pp. 433–461). ASA; and **Keller, J., & Bliesner, R. D.** (1990). *Sprinkle and Trickle Irrigation*. New York: Van Nostrand Reinhold.
24. **United States Salinity Laboratory Staff** (1954). *Diagnosis and Improvement of Saline and Alkali Soils* (L. A. Richards, Ed.; USDA Agriculture Handbook No. 60). Washington, D.C.: U.S. Department of Agriculture.
25. **Hersbach, H., Bell, B., Berrisford, P., Hirahara, S., Horányi, A., Muñoz-Sabater, J., Nicolas, J., Peubey, C., Radu, R., Schepers, D., Simmons, A., et al.** (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146(730), 1999–2049. https://doi.org/10.1002/qj.3803
26. **Muñoz-Sabater, J., Dutra, E., Agustí-Panareda, A., Albergel, C., Arduini, G., Balsamo, G., Boussetta, S., Choulga, M., Harrigan, S., Hersbach, H., et al.** (2021). ERA5-Land: A state-of-the-art global reanalysis dataset for land applications. *Earth System Science Data*, 13(9), 4349–4383. https://doi.org/10.5194/essd-13-4349-2021
