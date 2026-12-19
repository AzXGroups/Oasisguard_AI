# OasisGuard AI: Verified Scientific Research, Agricultural Models & Validation Dossier

**Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra**  
*Technical Literature Review & Model Verification Reference | Tatweer Hackathon 2026 (Environment Track) | 12 December 2026*

---

## Executive Summary

Date palm (*Phoenix dactylifera* L.) cultivation across Liwa and Al Dhafra depends on brackish-to-saline groundwater under hyper-arid evaporative demand. Cutting irrigation volumes exclusively to match atmospheric demand ($\text{ET}_c$) without accounting for root-zone salt accumulation risks osmotic crop stress and soil degradation, whereas fixed calendar watering often over-extracts non-renewable groundwater.

This dossier establishes the **peer-reviewed scientific foundation, mathematical equations, operational bounds, and validation governance** for the **OasisGuard AI** decision-support prototype. Every equation and threshold in `src/oasisguard/` and `config/thresholds.yaml` traces strictly to established academic and institutional literature (FAO Irrigation and Drainage Papers 29, 56, 57, and 61; IWMI; ICBA; ASCE; ASABE; and peer-reviewed *Agricultural Water Management*, *Water Resources Research*, *Soil Science Society of America Journal*, *Ecography*, and *Geoscientific Model Development* studies). No unverified methods, synthetic accuracy claims, or unproven agronomic prescriptions are permitted.

### Upgraded Research Prompt Used for Literature Verification
> *Conduct an exhaustive, evidence-grounded scientific review to anchor the **OasisGuard AI** decision-support system (date palm irrigation and salinity management in Al Dhafra / Liwa, UAE). Restrict all citations strictly to established, peer-reviewed academic journals and authoritative agricultural/hydrological institutions (FAO, IWMI, ICBA, ASCE, ASABE, USDA) with verified DOIs or official URLs—introducing no unproven methods or fabricated claims. Structure findings across three pillars: (1) Al Dhafra hydrogeology, UAE empirical date palm water/salinity trials, and physicochemical separation of $\text{EC}_w$, $\text{EC}_e$, $\text{EC}_p$, and $\text{EC}_{\text{bulk}}$; (2) FAO-56 water demand, arid $K_c$ adjustment, Hargreaves–Samani fallback, Maas–Hoffman / FAO-56 $K_s$ stress, and FAO-29 steady-state leaching vs. transient critiques; and (3) block cross-validation against autocorrelation leakage, hydrological accuracy metrics, and open-data provenance.*

---

## 1. Scientific Foundation: Al Dhafra Context & Soil-Water Salinity Physics

### 1.1 Hydrogeological Context of Liwa Oasis & Al Dhafra
- **Primary Source**: Fragaszy & McDonnell (2017), *Oasis at a Crossroads: Agriculture and Groundwater in Liwa*, IWMI/USAID Project Report No. 15 [7].
- **Established Findings**:
  - Liwa sits atop a shallow freshwater mound on the northern margin of the Rub' al Khali desert that historically stored over 80% of Abu Dhabi Emirate's remaining fresh groundwater reserves.
  - Modern tube-well extraction for date palms, fodder, and protected agriculture vastly exceeds near-zero natural recharge, causing water-table drawdown, upconing of deeper saline aquifers, and rising well salinity.
  - High potential evapotranspiration coupled with brackish irrigation accelerates secondary root-zone salinization, making integrated water-and-salt stewardship central to Abu Dhabi groundwater regulations (including Law No. 5 and the Liwa Strategic Water Reserve).

### 1.2 Empirical Date Palm (*Phoenix dactylifera* L.) Water Use & Salinity Response in the UAE
- **Controlled Saline Groundwater Trials — Al-Muaini et al. (2019a)** (*Agricultural Water Management*, 211: 123–131; DOI: `10.1016/j.agwat.2018.09.042`) [2]:
  - Investigated the UAE **'Lulu'** date palm cultivar irrigated with **$S1 = 5\text{ dS/m}$** and **$S3 = 15\text{ dS/m}$** groundwater, measuring tree transpiration ($\text{ET}_c$) via compensation heat-pulse sap-flow sensors.
  - Peak summer $\text{ET}_c$ reached **$190\text{ L tree}^{-1}\text{ d}^{-1}$** at $5\text{ dS/m}$ ($S1$) but declined to **$130\text{ L tree}^{-1}\text{ d}^{-1}$** at $15\text{ dS/m}$ ($S3$) due to osmotic restriction on root water uptake.
  - Conventional fixed farm watering reached up to **$275\text{ L tree}^{-1}\text{ d}^{-1}$**. Aligning seasonal irrigation to $\text{ET}_0$ with an explicit leaching fraction indicated *potential* reductions of 25%–50% relative to fixed over-irrigation (treated in OasisGuard AI strictly as published literature context, never as a software-claimed saving).
- **Commercial Farm Survey — Al-Muaini et al. (2019b)** (*Agricultural Water Management*, 223: 105702; DOI: `10.1016/j.agwat.2019.105702`) [3]:
  - Surveyed 10 commercial Abu Dhabi date palm farms using proximal canopy light interception ($\text{LI}$) and satellite fractional ground cover ($\text{FGC}$).
  - Median commercial tree water use was **$70\text{ kL tree}^{-1}\text{ yr}^{-1}$** (~10% of large commercial palms exceeded $100\text{ kL tree}^{-1}\text{ yr}^{-1}$), roughly double smaller research-station trees.
  - Derived the canopy-scaled evapotranspiration relationship:
    $$\text{ET}_c = 0.95 \times \text{LI} \times \text{ET}_0$$
  - Recommended an operational allocation target of **$1.5 \times \text{ET}_c$** (incorporating a **25% safety factor** + **25% salt-leaching fraction**) to balance crop health with Abu Dhabi Law No. 5 groundwater limits.

### 1.3 Salt Tolerance Benchmarks for Date Palm
- **Primary Sources**: Maas & Hoffman (1977) [12]; Ayers & Westcot (1985, *FAO Paper 29*) [4]; Allen et al. (1998, *FAO Paper 56*) [1].
- Date palm is classified as **salt tolerant**, with saturation-extract threshold $\text{EC}_{e,t} = 4.0\text{ dS/m}$ (at $25^\circ\text{C}$) and linear yield-decline slope $b = 3.6\%\text{ per dS/m}$ above $4.0\text{ dS/m}$:

| Relative Yield Potential | 100% (Threshold) | 90% | 75% | 50% | 0% (Max $\text{EC}_e$) | Slope $b$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Root-Zone $\text{EC}_e$ (dS/m at 25°C)** | **4.0** | **6.8** | **10.9** *(11)* | **17.9** *(18)* | **32.0** | **3.6% / dS/m** |
| **Ref. $\text{EC}_w$ (dS/m, ~15–20% LF)** | **2.7** | **4.5** | **7.3** | **12.0** | **21.0** | — |

*(Values `6.8 / 10.9 / 17.9 / 32.0` follow the exact Maas–Hoffman linear slope $b = 3.6\%/\text{dS/m}$; FAO-29 Table 4 prints integer-rounded `11` and `18` at 75% and 50% yield.)*

### 1.4 Physicochemical Separation of EC Metrics (`ECw`, `ECe`, `ECp`, `EC_bulk`)
- **Primary Sources**: Rhoades, Chanduvi & Lesch (1999, *FAO Paper 57*) [15]; Corwin & Lesch (2005) [6]; Sheets & Hendrickx (1995) [17]; Hilhorst (2000) [10].

| Metric | Symbol | Physical Medium | Agronomic Meaning & Non-Interchangeability |
| :--- | :---: | :--- | :--- |
| **Irrigation Water EC** | $\text{EC}_w$ | Applied well / drip water | Solute input concentration per liter applied; root-zone salinity concentrates well above $\text{EC}_w$ as pure water evapotranspires. |
| **Saturation Extract EC** | $\text{EC}_e$ | Lab extract from saturated soil paste | **Universal agronomic benchmark** for crop tolerance tables [4, 12]; costly and slow for daily farm tracking. |
| **Pore Water EC** | $\text{EC}_p$ ($\sigma_p$) | In-situ soil solution at field moisture | Actual osmotic concentration around roots; typically $\ge 2 \times \text{EC}_e$ at field capacity and rises sharply as soil dries. |
| **Apparent / Bulk Soil EC** | $\text{EC}_a$ / $\text{EC}_{\text{bulk}}$ ($\sigma_b$) | Bulk solid + liquid + air matrix | Fast field sensor reading (EMI/TDR/FDR), simultaneously affected by moisture $\theta$, clay conductance, bulk density, and temperature. **Requires site-specific calibration to $\text{EC}_e$** [6]. |

#### Temperature Standardization to $25^\circ\text{C}$ (`EQ-05`)
Electrolytic conductivity rises by ~1.9%–2.1% per $^\circ\text{C}$ [6, 15]. Standardizing raw field conductivity $\text{EC}_T$ measured at temperature $T$ ($^\circ\text{C}$) to $25^\circ\text{C}$ via the **Sheets & Hendrickx (1995)** exponential model (recommended by Corwin & Lesch, 2005 [6]) gives:

$$\text{EC}_{25} = \text{EC}_T \cdot f_T, \qquad f_T = 0.4470 + 1.4034 \, e^{-T / 26.815}$$

At $T = 25^\circ\text{C}$, $f_{25} = 0.9994 \approx 1.000$. At $T = 40^\circ\text{C}$ (common in Al Dhafra summer topsoil), $f_{40} = 0.763$—meaning an uncompensated sensor over-reports salinity by **31%**.

#### Dielectric Bulk-to-Pore Sensor Validity Boundary (Hilhorst, 2000)
Capacitive/dielectric sensors relate pore-water conductivity $\sigma_p$ to bulk conductivity $\sigma_b$ and bulk dielectric permittivity $\epsilon_b$ via:

$$\sigma_p = \frac{\epsilon_p \, \sigma_b}{\epsilon_b - \epsilon_{b=0}}$$

where $\epsilon_p \approx 80.3$ (at $20^\circ\text{C}$) and $\epsilon_{b=0} \approx 4.1$ (range $1.9\text{–}7.6$). **Critical Operational Bound**: Hilhorst (2000) [10] proved linearity only for volumetric moisture $\theta \ge 0.10$ and $\sigma_p \le 3.0\text{ dS/m}$. Under hyper-arid UAE sandy soils irrigated with $5\text{–}15\text{ dS/m}$ groundwater, bulk sensors routinely violate both bounds—providing rigorous physical justification for **Guardrail G1** (strictly isolating `EC_bulk` from `ECe`).

![Verified Salinity Physics Curves](figures/fig1_salinity_physics.png)

*Figure 1: Verified physicochemical curves implemented in OasisGuard AI: (a) Exact FAO-29 40–30–20–10 concentration factor $X(\text{LF})$ vs. rough two-point approximation; (b) Maas & Hoffman (1977) / FAO-29 date palm tolerance thresholds and OasisGuard risk bands; (c) Sheets & Hendrickx (1995) $\text{EC}_{25}$ temperature standardization factor.*

---

## 2. Established Agricultural & Hydrological Models

### 2.1 Crop Water Demand & Arid Climate Adjustment (FAO-56)

- **Primary Sources**: Allen et al. (1998, *FAO Paper 56*) [1]; Hargreaves & Samani (1985) [9].
- **Single Crop Coefficient Demand (`EQ-01`)**: Where $1\text{ mm}$ over irrigated area $A$ ($\text{m}^2$) equals $A$ liters ($V_{\text{palm}} = V / N_{\text{trees}}$):

$$\text{ET}_c = K_c \times \text{ET}_0, \qquad V_{\text{net}} = \max(0,\ \text{ET}_c - P_{\text{eff}} - \Delta S) \times A$$

- **FAO-56 Table 12 Standard Sub-Humid Date Palm $K_c$** ($\text{RH}_{\min} = 45\%$, $u_2 = 2\text{ m/s}$, $h = 8\text{ m}$): $K_{c,\text{ini}} = 0.90$, $K_{c,\text{mid}} = 0.95$, $K_{c,\text{end}} = 0.95$ (basal $K_{cb} = 0.80, 0.85, 0.85$).
- **Arid-Climate $K_c$ Adjustment — FAO-56 Equation 62 (`EQ-02`)**: Under Al Dhafra summer advection ($\text{RH}_{\min} \approx 20\%$, $u_2 \approx 3\text{ m/s}$, $h = 8\text{ m}$), Eq. 62 adjusts $K_{c,\text{mid}}$ from $0.95$ to **$1.14$**, consistent with regional hyper-arid empirical ranges ($0.60\text{–}1.18$):

$$K_{c,\text{mid}} = K_{c,\text{mid(table)}} + \left[0.04(u_2 - 2) - 0.004(\text{RH}_{\min} - 45)\right] \left(\frac{h}{3}\right)^{0.3}$$

- **Offline Temperature-Only $\text{ET}_0$ Fallback — Hargreaves–Samani / FAO-56 Eq. 52 (`EQ-03`)**: Where $R_a$ ($\text{MJ m}^{-2}\text{ d}^{-1}$) is extraterrestrial radiation (FAO-56 Eq. 21) and **$0.408 = 1/2.45$ converts $\text{MJ m}^{-2}\text{ d}^{-1}$ to $\text{mm d}^{-1}$** (FAO-56 Eq. 20; omitting `0.408` overestimates $\text{ET}_0$ by $2.45\times$):

$$\text{ET}_0 = 0.0023 \cdot (0.408 \, R_a) \cdot (T_{\text{mean}} + 17.8) \cdot \sqrt{T_{\max} - T_{\min}}$$

- **Gross Applied Irrigation with Leaching (`EQ-04`)**: Where $E_a \in (0, 1]$ is application efficiency and $\text{LR}_{\text{eff}} = \min(\text{LR},\ \text{LR}_{\max})$ enforces a physical domain cap ($\text{LR}_{\max} = 0.50$) to prevent singular or negative volumes under hyper-saline groundwater:

$$I_{\text{gross}} = \frac{\max(0,\ \text{ET}_c - P_{\text{eff}} - \Delta S)}{E_a \cdot (1 - \text{LR}_{\text{eff}})}$$

### 2.2 Coupled Water & Osmotic Salinity Stress (FAO-56 Chapter 8)
Above $\text{EC}_{e,\text{threshold}} = 4.0\text{ dS/m}$, osmotic stress suppresses transpiration via `EQ-09`:

$$K_s = \max\left(0,\ \min\left(1,\ 1 - \frac{b}{100}\left(\overline{\text{EC}_e} - \text{EC}_{e,\text{threshold}}\right)\right)\right)$$

When soil water depletion ($D_r > \text{RAW}$) co-occurs with salinity, FAO-56 combines both multiplicatively:

$$K_s = \left(\frac{\text{TAW} - D_r}{\text{TAW} - \text{RAW}}\right) \cdot \left[1 - \frac{b}{100}\left(\overline{\text{EC}_e} - \text{EC}_{e,\text{threshold}}\right)\right]$$

### 2.3 Steady-State Leaching, Exact 5-Point Concentration & High-Salinity Bounds

- **FAO-29 / Rhoades Leaching Requirement Formulas (`EQ-06`, `EQ-07`)** [4, 15, 23] — Surface / basin / sprinkler (Rhoades, 1974; Ayers & Westcot, 1985 FAO-29 Rev. 1) vs. high-frequency localized drip (Rhoades, 1974; Ayers & Westcot, 1976 FAO-29 1st ed.; Keller & Bliesner, 1990 [23]):

$$\text{LR}_{\text{surf}} = \frac{\text{EC}_w}{5\,\text{EC}_{e,\text{target}} - \text{EC}_w}, \qquad \text{LR}_{\text{drip}} = \frac{\text{EC}_w}{2\,\text{EC}_{e,\max}}$$

- **Exact FAO-29 40–30–20–10 Root-Zone Concentration Factor (`EQ-08`)** [4]: Under the classical 40%–30%–20%–10% quarter-depth water extraction pattern and $\text{EC}_e = 0.5\,\text{EC}_{sw}$, steady-state root-zone salinity is:

$$X(\text{LF}) = \frac{1}{10}\left(1 + \frac{1}{1 - 0.4(1-\text{LF})} + \frac{1}{1 - 0.7(1-\text{LF})} + \frac{1}{1 - 0.9(1-\text{LF})} + \frac{1}{\text{LF}}\right), \qquad \text{EC}_{e,\text{ss}} = X(\text{LF}) \cdot \text{EC}_w$$

| Leaching Fraction ($\text{LF}$) | 0.05 | 0.10 | 0.15 | 0.20 | 0.30 | 0.43 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Exact FAO-29 $X(\text{LF}) = \text{EC}_e / \text{EC}_w$** | **3.25** | **2.05** | **1.59** | **1.33** | **1.04** | **0.84** |
| *FAO-29 Table 3 Published Values* | *3.2* | *2.1* | *1.5* | *1.3* | *1.0* | *—* |
| *Discarded 2-point `(1+1/LF)/4` approx.* | *5.25* | *2.75* | *1.92* | *1.50* | *1.08* | *0.83* |

- **High-Salinity Feasibility Boundary ($\text{EC}_w \ge 5\,\text{EC}_{e,\text{target}}$)**: As shown in Figure 2(b), when $\text{EC}_w = 15\text{ dS/m}$ (Al-Muaini $S3$ regime [2]), holding $\text{EC}_e = 4.0\text{ dS/m}$ yields $\text{LR}_{\text{surf}} = 15 / (20 - 15) = 3.00 > 1.0$, which is **physically unfeasible** (100% yield potential cannot be maintained with $15\text{ dS/m}$ water alone; even at $\text{LF} = 0.45$, $\text{EC}_{e,\text{ss}} \approx 12.2\text{ dS/m}$, ~71% relative potential). **Mandatory Software Guard**: Whenever $\text{EC}_w \ge 5\,\text{EC}_{e,\text{target}}$ or $\text{LR} > \text{LR}_{\max}$ ($0.50$), OasisGuard AI caps $\text{LR}_{\text{eff}} = \text{LR}_{\max}$, flags `unfeasible_target_ece`, sets `expert_review_required = True`, and explains that water blending or an agronomist-supervised target threshold adjustment (e.g., $90\%$ or $75\%$ potential) is required.
- **Transient vs. Steady-State Critique (Letey et al., 2011 [11])**: Transient models (UNSATCHEM, TETrans) prove that steady-state FAO-29 equations **systematically overestimate required leaching** (especially at low $\text{LF}$) by neglecting salt precipitation (calcite/gypsum), soil storage buffering, and episodic rain. OasisGuard AI therefore labels $\text{LR}$ and $\text{EC}_{e,\text{ss}}$ as **conservative steady-state screening bounds**, not transient soil predictions.
- **Drainage & Waterlogging Constraints (Tanji & Kielen, 2002, *FAO Paper 61* [19]; AquaCrop / BUDGET [14, 18])**: Applying extra leaching water over **poor drainage or shallow water tables** induces waterlogging and upward capillary resalinization. When `drainage_condition == "poor"`, OasisGuard AI caps recommended leaching expansion and triggers an immediate drainage warning.

![Water-Salinity Trade-Off Frontier](figures/fig2_tradeoff_frontier.png)

*Figure 2: (a) Golden Case ($1\text{ ha}$, $\text{ET}_0 = 8\text{ mm/d}$, $K_c = 0.9$, $E_a = 0.9$, $\text{EC}_w = 6\text{ dS/m}$) water–salinity trade-off frontier comparing S1 (near-ET only), S2a (90%-potential target $\text{LR}$), S0 (fixed schedule), and S2b (conservative 100%-threshold $\text{LR}$); (b) Steady-state $\text{EC}_{e,\text{ss}}$ feasibility curves across groundwater salinities from $2.7$ to $15.0\text{ dS/m}$.*

### 2.4 Peer-Reviewed Taxonomy of Irrigation Scheduling Approaches

Following **Gu et al. (2020)** (*Journal of Irrigation and Drainage Engineering*, DOI: `10.1061/(ASCE)IR.1943-4774.0001464`) [8]:

1. **Fixed / Calendar Schedules (`S0`)**: Zero sensing cost, but ignores seasonal $\text{ET}_0$ and groundwater salinity shifts.
2. **Soil-Moisture Triggered Control**: Tracks volumetric water status, but blind to osmotic stress unless paired with calibrated salinity monitoring.
3. **Weather / ET-Only Scheduling (`S1`)**: Matches $\text{ET}_c$, risking root-zone salt accumulation when cutting water under brackish wells.
4. **Salinity-Aware Integrated Decision Support (`S2` — OasisGuard AI)**: Couples FAO-56 $\text{ET}_c$ with FAO-29/61 leaching & drainage rules, exposing trade-offs and data limitations to keep a human grower or agronomist in control.

---

## 3. Validation Standards, Anti-Leakage Protocol & Open-Data Governance

### 3.1 Quantitative Model Evaluation Metrics
- **Primary Sources**: Moriasi et al. (2007, *Transactions of the ASABE*) [13]; Chai & Draxler (2014, *Geoscientific Model Development*) [5].
- **Conditional Forecast Evaluation** (*executed only if audited real longitudinal $\text{EC}_e$ data pass the GO gate*):
  - Report **both MAE and RMSE** in $\text{dS/m}$ (Chai & Draxler, 2014 [5]: MAE captures average error magnitude; RMSE penalizes high-salinity tail misses).
  - Benchmark every candidate model (Linear Regression, Random Forest) against a **naive persistence baseline** ($\hat{y}_{t+1} = y_t$). Any model that fails to beat persistence out-of-sample is rejected.
  - Report **PBIAS** (systematic over/under-prediction bias), **NSE** (Nash–Sutcliffe Efficiency), and **RSR** ($\text{RMSE}/\text{SD}_{\text{obs}}$) where sample size permits [13].

### 3.2 Preventing Temporal & Spatial Autocorrelation Leakage

- **Primary Source**: Roberts et al. (2017, *Ecography*, DOI: `10.1111/ecog.02881`) [16].
- **Core Problem**: Soil salinity time series are strongly autocorrelated in time and clustered by farm/plot. Random $k$-fold cross-validation leaks neighboring states into training folds and underestimates real-world error [16].
- **Temporal Block Split**: Strictly chronological train $\to$ test (`max(train.timestamp) < min(test.timestamp)`), or rolling-origin forward chaining.
- **Spatial / Hierarchical Block Split**: Group by `farm_id` / `plot_id` so held-out evaluation tests unseen farm blocks when multi-site records exist.
- **Group-Scoped Lag Computation**: Compute lagged $\text{EC}_e$, lagged moisture, and cumulative irrigation strictly inside each farm/plot prior to splitting.

### 3.3 Open-Data Provenance & Licensing Governance
- **Open-Meteo (`et0_fao_evapotranspiration`)** [20]: Computes daily/hourly FAO-56 Penman–Monteith $\text{ET}_0$ from archived NWP model runs (ECMWF IFS, GFS, DWD ICON) under **CC BY 4.0** (attribution mandatory). Because NWP grid cells reflect regional desert forecasts rather than on-farm microclimate gauges, records must carry provenance `open_meteo_api` with an oasis-microclimate note.
- **ICBA Open Data Portal (`data.biosaline.org`)** [21]: Publishes date palm salinity tolerance programs (e.g., 'Lulu' and regional varieties at 5, 10, and 15 dS/m) under **non-commercial attribution terms** (CC BY-NC equivalent). Per-dataset license and longitudinal schema alignment must be verified before training.

### 3.4 Boundaries Between Software Verification & Agronomic Field Validation
A one-week prototype rigorously validates **equation fidelity** (unit tests against analytical FAO benchmarks), **input/offline robustness**, **out-of-sample forecast error vs. persistence** (if `GO`), and **user comprehension** ($\ge 2$ real users, SUS [22]). Proving water conservation, soil desalination, or yield stability requires multi-season field trials with sap-flow/lysimeter instrumentation and laboratory $\text{EC}_e$ monitoring.

---

## 4. Canonical Equation & Parameter Traceability Matrix

| ID | Quantity / Rule | Verified Formula / Parameter | Source | Target Module & Test |
| :--- | :--- | :--- | :--- | :--- |
| `EQ-01` | Crop ET & liters | $\text{ET}_c = K_c \cdot \text{ET}_0;\ V_L = \text{mm} \cdot A_{\text{m}^2}$ | FAO-56 [1] | `agronomy/demand.py` · `test_agronomy.py` |
| `EQ-02` | Arid $K_c$ adjustment | FAO-56 Eq. 62 ($u_2, \text{RH}_{\min}, h$) | FAO-56 [1] | `agronomy/demand.py` · `test_agronomy.py` |
| `EQ-03` | Offline $\text{ET}_0$ fallback | Hargreaves–Samani w/ $0.408\,R_a$ guard | FAO-56 Eq. 52 [1, 9] | `agronomy/et0_fallback.py` · `test_agronomy.py` |
| `EQ-04` | Gross irrigation | $I_g = I_n / (E_a(1 - \min(\text{LR}, \text{LR}_{\max})))$ | FAO-29 / 56 [1, 4] | `agronomy/demand.py` · `test_leaching.py` |
| `EQ-05` | $\text{EC}_{25}$ temp correction | $f_T = 0.4470 + 1.4034\,e^{-T/26.815}$ | Sheets & Hendrickx [17] | `validation/processor.py` · `test_validation.py` |
| `EQ-06` | Surface/sprinkler $\text{LR}$ | $\text{EC}_w / (5\,\text{EC}_{e,t} - \text{EC}_w)$ w/ domain guard | Rhoades / FAO-29 [4] | `agronomy/leaching.py` · `test_leaching.py` |
| `EQ-07` | High-freq drip $\text{LR}$ | $\text{EC}_w / (2\,\text{EC}_{e,\max})$ | Rhoades / Keller [4, 23] | `agronomy/leaching.py` · `test_leaching.py` |
| `EQ-08` | Screening $\text{EC}_{e,\text{ss}}$ | Exact 5-point 40–30–20–10 $X(\text{LF})\cdot\text{EC}_w$ | FAO-29 Table 3 [4] | `agronomy/leaching.py` · `test_leaching.py` |
| `EQ-09` | Salinity context / $K_s$ | $\text{EC}_{e,t}=4.0\text{ dS/m},\ b=3.6\%/\text{dS/m}$ | Maas & Hoffman [12] | `agronomy/salinity_rules.py` · `test_scenarios.py` |
| `EQ-10` | Bulk EC sensor bounds | Warn if $\theta < 10\%$ or $\sigma_p > 3\text{ dS/m}$; isolate `EC_bulk` | Hilhorst / Corwin [6, 10] | `validation/processor.py` · `test_guardrails.py` |

---

## 5. Complete Verified Bibliography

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
20. **Open-Meteo** (2026). *Historical Forecast API Documentation (`et0_fao_evapotranspiration`, CC BY 4.0)*. https://open-meteo.com/en/docs/historical-forecast-api
21. **International Center for Biosaline Agriculture (ICBA)** (2026). *ICBA Open Data Portal*. https://data.biosaline.org/
22. **Brooke, J.** (1996). SUS: A "quick and dirty" usability scale. In P. W. Jordan, B. Thomas, B. A. Weerdmeester, & I. L. McClelland (Eds.), *Usability Evaluation in Industry* (pp. 189–194). London: Taylor & Francis.
23. **Rhoades, J. D.** (1974). Drainage for salinity control. In J. van Schilfgaarde (Ed.), *Drainage for Agriculture* (Agronomy Monograph No. 17, pp. 433–461). ASA; and **Keller, J., & Bliesner, R. D.** (1990). *Sprinkle and Trickle Irrigation*. New York: Van Nostrand Reinhold.
