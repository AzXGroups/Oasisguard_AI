# OasisGuard AI (`v0.8.4`)

**Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra**  
*Tatweer Hackathon 2026 (Edition 2) — Environment Track*

> **Advisory Decision-Support Only**: OasisGuard AI does not perform autonomous pump or valve actuation, does not deploy trained ML forecasts (`predictions_served = false`), does not connect to physical farm hardware (`iot_connected = false`), and does not claim empirically verified field water savings. All irrigation and salinity outputs are modeled screening estimates requiring specialist confirmation before field changes.

---

## Quick Submission Links

| Resource | Link | Details |
| :--- | :--- | :--- |
| **Official Judges' Guide & Rubric Map** | **[`JUDGES.md`](JUDGES.md)** | **Start here**: 60-second walkthrough, Mermaid architecture, real vs. simulated matrix, `U01`–`U05` evidence & rubric map |
| **Live Production MVP** | **[https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)** · **[Direct Dashboard (`/app`)](https://oasisguard-ai-demo.onrender.com/app)** | Animated bilingual overview at `/` + full 6-view FastAPI Responsive PWA at `/app` (EN LTR & AR RTL, Cloud Voice) |
| **Final Demonstration Video (`1080p`)** | **[Watch on YouTube](https://youtu.be/G0EWEUMcWp0)** · [GitHub Release `v0.8.1`](https://github.com/AzXGroups/Oasisguard_AI/releases/tag/v0.8.1) | `3m 46s` genuine live production footage (Desktop + Mobile AR RTL, `Charon` narration, synced subtitles) |
| **Demo Transcript, Subtitles & Verification** | [`docs/demo/OasisGuard_Final_Narration_Transcript.md`](docs/demo/OasisGuard_Final_Narration_Transcript.md) · [`OasisGuard_Final_Subtitles.srt`](docs/demo/OasisGuard_Final_Subtitles.srt) · [`VERIFICATION_SUMMARY.md`](docs/demo/VERIFICATION_SUMMARY.md) | Timestamped narration, 36-cue SRT, and `ffprobe` / listening verification summary |
| **Scientific Methodology & Final Dossier (PDF)** | [`SCIENTIFIC_VALIDATION.md`](SCIENTIFIC_VALIDATION.md) · [`OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) | 15-page typeset report: FAO-56 / FAO-29 equations, scenario reconciliation, 26 verified references, and limitations |
| **Numerical Verification Report (PDF)** | [`OasisGuard_AI_Numerical_Verification_Report.pdf`](researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf) | Independent 11-page equation-by-equation numerical verification against `FAO-56`, `FAO-29`, and golden cases |
| **Automated QA, CI & Test Evidence** | [`TEST_REPORT.md`](TEST_REPORT.md) · [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | **`234 / 234` automated QA gate passing** (`191` Pytest + `43` 3-browser Playwright E2E/WCAG/PWA/VFS/Usability) |
| **Usability Testing Evidence & Template** | [`docs/usability_results_template.md`](docs/usability_results_template.md) · [`docs/USABILITY_TESTING_TEMPLATE.md`](docs/USABILITY_TESTING_TEMPLATE.md) | 5 genuine qualitative external reviews (`U01`, `U02`, `U04`, `U05` usability sessions; `U03` practical farming feedback) + blank protocol template |
| **External User Survey & Independent Validation (19 Dec)** | **[`docs/external_user_evidence_and_independent_validation.md`](docs/external_user_evidence_and_independent_validation.md)** · [`docs/external_user_survey_results.md`](docs/external_user_survey_results.md) | Independent 19 Dec validation report + anonymous Google Forms survey (`9` received, `1` excluded, `8` retained; mean `4.75/5` ease of use; controlled live browser recalculation & production acceptance checks on frozen `v0.8.4` @ `b275c26`) |
| **Virtual Hardware Integration Concept** | [`docs/iot_hardware_architecture.md`](docs/iot_hardware_architecture.md) | Deterministic ESP32-S3 simulation prototype architecture (not physically constructed; no valve actuation) |
| **Release History & Archived Planning Docs** | [`CHANGELOG.md`](CHANGELOG.md) · [`docs/archive/README.md`](docs/archive/README.md) | Full changelog from `v0.1` through **`v0.8.4`** (preserving `v0.8.0`–`v0.8.3` and all rollback tags) |

### Final Demonstration Video (`1080p` — Click to Watch on YouTube)

[![OasisGuard AI Final Demonstration Video Thumbnail](docs/demo/OasisGuard_Final_Demo_Thumbnail.png)](https://youtu.be/G0EWEUMcWp0)

---

## How Judges Can Try the Working MVP in 60 Seconds

1. **Open the Live Production Landing Page (`/`) & Dashboard (`/app`)** (zero install, no login required): **[https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)** explores the animated bilingual water–salinity overview (`Every drop has a purpose.`), and clicking **`Try OasisGuard` / `Open app`** (or opening **[`/app`](https://oasisguard-ai-demo.onrender.com/app)** directly) launches the full 6-view decision-support workspace *(note: Render's free tier may take ~20–40 seconds to wake after 15 minutes of inactivity)*.
2. **Inspect Home Safety Guardrails & Spoken Voice (`Home`)**: Switch the top farm selector between **`Demo farm · Normal conditions`** (`127 L/palm/day` crop need vs. `8,000 L/day` current baseline), **`Demo farm · Excess irrigation`** (`12,000 L/day`), and **`Demo farm · High salinity`** (`ECw = 10.0 dS/m` → triggers the red **"High modeled salt risk — do not reduce irrigation"** lockout). Tap **`🔊 Listen to today's summary`** to hear `Charon` cloud voice.
3. **Test Seasonal Controls, ESP32 Telemetry & 365-Day Liwa Weather (`Simulation`)**: Tap **`Simulation`**, test the 1-click **Al Dhafra seasonal `ET₀` presets** (`Winter 4.05`, `Spring 8.26`, `Summer 9.35`, `Autumn 6.10 mm/d`), inspect the **Side-by-Side Scientific Comparison** table showing both deterministic **`Nominal ECe_ss`** and Monte Carlo **`MC p50 ECe`**, step the **ESP32-S3 Virtual Field Station** (`27.52 L/min × 60 × 5 h/day = 8,256 L/day`, `Bulk EC ≠ Lab ECe` blocked), and click **`Run full 2025 comparison`**.
4. **Verify Bilingual Grounded AI, Field Summary & Arabic RTL (`AI Assistant` · `Reports` · `العربية`)**: Ask a question in **`AI Assistant`**, toggle **`العربية`** in the top bar for native `dir="rtl"` layout, and visit **`Reports`** to export a **SHA-256 hash-stamped report**, copy a **1-tap WhatsApp / SMS Field Summary**, or screen pumping energy/cost deltas.

---

## Changes Since Milestone 3 (`15 December` → `19 December 2026`)

Milestone 3 (`v0.7.1`, preserved at rollback tag `rollback/v0.7.1-e7db926`) delivered the initial Streamlit prototype. Between 15 December and 19 December, the platform underwent major scientific, architectural, and usability upgrades into **`v0.8.4`**:

| Capability Area | Milestone 3 State (`v0.7.1`, 15 Dec) | Final Submission State (`v0.8.4`, 19 Dec) |
| :--- | :--- | :--- |
| **1. Frontend & Mobile Accessibility** | Desktop-oriented Streamlit prototype (`app.py`) | Unified **mobile-first bilingual (EN LTR / AR RTL) FastAPI Progressive Web App** (`390×844` phone, `768×1024` tablet, `1440×900` laptop to `5K` UHD) with one authoritative `state.activeSnapshot`, standalone mobile scroll fix, and versioned PWA shell revalidation (`2414738`). |
| **2. Agronomic, Crop-$K_c$ & Uncertainty Engine** | Coarse 20-point leaching grid screening | Added **Phase A exact 80-iteration monotone-bisection target inversion (`S2_target`)**, **FAO-56 Table 12 / Eq. 62 hyper-arid date palm $K_c$ & Al-Muaini (2019b) canopy light-interception helpers**, **Phase B vectorized Common-Random-Numbers Monte Carlo** (`p05–p95` `ECe_ss`, explicit deterministic `Nominal ECe_ss` vs. `MC p50 ECe` columns), and **Phase C counterfactual Measurement Intelligence**. |
| **3. 365-Day Liwa Simulation & Transient Preview** | Single-day weather snapshot evaluation | Added **Phase D 365-day multi-policy simulation** on verified **2025 Liwa Oasis (Mezaira'a) ERA5 reanalysis** (`2,540.6 mm` annual `ET₀`), reconciling `14.51%` (`ECw = 2.5 dS/m`) and `21.42%` (`ECw = 1.2 dS/m`) modeled reductions vs. a `4,380 m³/yr` baseline, plus an **opt-in 4-layer (`40-30-20-10`) daily transient salt-mass balance preview** (`field_calibrated = False`). |
| **4. Virtual Hardware & Longitudinal SQLite WAL** | Static `/api/v1/iot/contract` JSON placeholder & single-table farm config | Added **interactive ESP32-S3 Virtual Field Station** (`SIMULATED TELEMETRY`, USDA HB-60 `EC25`, exact `27.52 L/min` flow display, strict `EC_bulk ≠ lab ECe` quarantine, `EN ↔ AR` stale-telemetry retention) + **thread-safe WAL-mode SQLite `farm_measurements` longitudinal salinity tracking & 3-point `ECe` rising-trend alerts**. |
| **5. Grounded Copilot, Voice & Field Utilities** | Text-only assistant without cloud speech | Hardened **`gemini-2.5-flash` grounded Copilot** (`Practical Guidance` & `Scientific Analysis` + deterministic offline fallback), **`Charon` Gemini Cloud TTS** with math-context-only `"In"` symbol expansion and single state-aware playback controls (`U05`), sequential real-stage loading (`U04`), two-tier field validation with `EN ↔ AR` draft retention, and practical grower utilities (1-click seasonal `ET₀` presets, pumping energy/cost screening estimator, 1-tap WhatsApp/SMS field briefing). |
| **6. Verification, CI & Real-User Evidence** | `89`–`102` tests + `2` usability reviews (`U01`, `U02`) | **Full `234 / 234` automated release gate (`191` Pytest + `43` 3-browser Playwright)** + independent staging verification (`5bcb75c`) + GitHub Actions CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)), `U01`–`U05` user feedback traceability, 15-page Final Research Dossier PDF, 11-page Independent Numerical Verification Report PDF, and root [`JUDGES.md`](JUDGES.md) rubric guide. |

---

## Problem, Target Users & Al Dhafra Environment Track Fit

### The Al Dhafra Water–Salinity Dilemma
Date palm (*Phoenix dactylifera* L.) orchards in **Liwa and Al Dhafra** depend on brackish-to-saline groundwater atop non-renewable desert aquifers with near-zero natural recharge (Fragaszy & McDonnell, 2017, *IWMI Report 15*). Growers face an acute two-sided physical trap:
- **Fixed daily calendar schedules** over-extract scarce groundwater during cool winter months (`ET₀ ≈ 4.05 mm/day`) while risking under-irrigation during peak summer advection (`ET₀ ≈ 9.35 mm/day`).
- **Cutting water purely to match crop evapotranspiration (`ETc`, zero leaching)** leaves dissolved salts behind in the root zone, causing rapid osmotic stress and secondary soil salinization above the FAO-29 `4.0 dS/m` date palm threshold (Al-Muaini et al., 2019a,b).

**OasisGuard AI** is a **software-first, human-in-the-loop decision-support platform** built specifically for this trade-off:

> **Core Research Question**: *Can a transparent, low-cost application combine water-demand estimates, salinity physics, and uncertainty analysis to give growers more useful irrigation decisions than a fixed daily schedule, without increasing modeled salt risk?*

### Clear Target Users in Al Dhafra

| Target User Group | Primary Need on the Farm | How OasisGuard AI Serves Them |
| :--- | :--- | :--- |
| **1. Al Dhafra Date Palm Farm Owners** | Know when seasonal irrigation can be safely reduced—and when high well salinity forbids cutting water. | Plain-language daily farm vs. per-palm water KPIs, clear red/amber/green salt-risk guardrails, optional pumping energy/cost screening, and Measurement Intelligence ranking which single field check unlocks safer decisions. |
| **2. Arabic- & English-Speaking Farm Supervisors & Older Growers** | Accessible field guidance on mobile phones without scientific jargon or complex app store installs. | Native **Arabic RTL (`العربية`)** & English LTR browser PWA, thumb-friendly bottom navigation, 1-click seasonal `ET₀` presets, plain-language glossary, 1-tap WhatsApp/SMS summary copy, and **`Charon` spoken audio summaries**. |
| **3. Agricultural Extension Engineers & Advisors** | Auditable FAO-56 / FAO-29 physics, uncertainty bounds, longitudinal lab tracking, and protection against uncalibrated cheap soil sensors. | **Advanced Analytics** (`40-30-20-10` trade-off frontier, `p05–p95` CRN Monte Carlo bands, 365-day Liwa policy comparison), dated `farm_measurements` `ECe` trend screening, strict `EC_bulk ≠ lab ECe` quarantine, and **SHA-256 stamped HTML/MD/JSON/CSV reports**. |

---

## Live Multi-Device Responsive Showcase & Feature Walkthrough

All screenshots below were captured directly from the live deployed **OasisGuard AI** application ([https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)).

### Mobile · Tablet · Laptop Responsive Viewports

![OasisGuard AI Multi-Device Showcase — Mobile, Tablet, and Laptop](researches/docs/demo_screenshots/device_trio_showcase.png)

| Form Factor | Tested Viewport | Adaptive Layout Behavior | Raw Capture |
| :--- | :---: | :--- | :--- |
| **Mobile Phone (Left)** | `390 × 844` | Compact top bar (`EN \| العربية`), single-column stacked KPI cards (`127 L/palm/day`, `8,000 L/day`), prominent safety banner, and thumb-friendly bottom navigation dock (`Home`, `My Farm`, `Sim`, `AI`, `Reports`, `Analytics`). | [`mobile_home_en.png`](researches/docs/demo_screenshots/mobile_home_en.png) |
| **Tablet (Center)** | `768 × 1024` | Balanced 2-column touch metric grid, full advisory & next-measurement guidance cards (`Drip Application Efficiency & Uniformity`), oasis visual card, and bottom navigation bar. | [`tablet_home_en.png`](researches/docs/demo_screenshots/tablet_home_en.png) |
| **Laptop / Desktop (Right)** | `1440 × 900` | Full left navigation rail (`FastAPI connected`) paired with a dual-pane workspace combining live farm KPIs on the left and interactive irrigation simulation + inline Copilot prompt on the right. | [`laptop_home_en.png`](researches/docs/demo_screenshots/laptop_home_en.png) |

### Verified Live Feature Demo Walkthrough

| Demo Test 1 — High-Salinity Safety Lockout | Demo Test 2 — FAO-29 Water–Salinity Frontier |
| :---: | :---: |
| [![High Salinity Demo Test](researches/docs/demo_screenshots/demo_high_salinity.png)](researches/docs/demo_screenshots/demo_high_salinity.png) | [![FAO-29 Frontier Analytics Demo Test](researches/docs/demo_screenshots/demo_analytics_frontier.png)](researches/docs/demo_screenshots/demo_analytics_frontier.png) |
| Switching to **`Demo farm · High salinity`** elevates the status badge to **`High modeled risk`** and triggers the non-overridable safety lockout (*"High modeled salt risk — do not reduce irrigation"*), withholding water-reduction advice until lab soil `ECe` and specialist review are completed. | **`Advanced Analytics`** renders the FAO-29 `40-30-20-10` root-zone salinity frontier against `ECe_t = 4.0 dS/m` and `ECe_90 = 6.8 dS/m`, comparing `S0` (`8,000 L/day`, `ECe_ss = 3.27 dS/m`), `S1` (`6,352.9 L/day`, `0%` LF), `S2` (`6,611.2 L/day`, `9.67 dS/m`), and `S2_target` (`7,461.7 L/day`, `14.9%` LF, `4.0 dS/m`). |
| **Demo Test 3 — Interactive Farm Simulation & Root-Zone Profile** | **Demo Test 4 — ESP32 Virtual Field Station (`SIMULATED TELEMETRY`)** |
| [![Interactive Farm Simulation Demo](researches/docs/demo_screenshots/demo_farm_simulation.png)](researches/docs/demo_screenshots/demo_farm_simulation.png) | [![ESP32 Virtual Field Station Demo](researches/docs/demo_screenshots/demo_virtual_field_station.png)](researches/docs/demo_screenshots/demo_virtual_field_station.png) |
| **`Simulation`** compares `Current Watering (Baseline S0)` against the `Robust Modeled Alternative (Frontier LF=28%, 8,842.9 L/day, 86.8% assumed satisfaction)` across 4 conceptual `40-30-20-10` root-zone depth quarters with explicit `Nominal ECe_ss` (`2.70 dS/m`) and `MC p50 ECe` (`2.73 dS/m`) columns. | **`Virtual Field Station`** steps deterministic ESP32-S3 telemetry into FastAPI (`ECw → Engine: 2.45 dS/m`, `Applied → Engine: 7,845 L/day`, `Bulk EC as Lab ECe: No (Blocked)`, `Status: feasible_requires_review`) while preserving stale-telemetry snapshots across `EN ↔ AR` switches. |
| **Demo Test 5 — Grounded AI Assistant (`Gemini 2.5 Flash`)** | **Demo Test 6 — Full Arabic RTL Localization (`العربية`)** |
| [![AI Assistant Demo Test](researches/docs/demo_screenshots/demo_ai_assistant.png)](researches/docs/demo_screenshots/demo_ai_assistant.png) | [![Arabic RTL Demo Test](researches/docs/demo_screenshots/demo_arabic_rtl.png)](researches/docs/demo_screenshots/demo_arabic_rtl.png) |
| Querying *"What is the current farm water demand and salinity risk?"* in **`Practical Guidance`** mode (`AI Online`) returns deterministic engine-grounded figures (`8,000 L/day` baseline, `6,352.9 L/day` / `127.1 L/palm` crop-only demand, `ECw = 2.5 dS/m`, `ECe_ss = 3.3 dS/m`) with laboratory verification caveats. | Toggling **`العربية`** switches the entire application into native `dir="rtl"` layout with a right-anchored navigation rail (`الرئيسية`, `مزرعتي`, `المحاكاة`, `المساعد الذكي`, `التقارير`, `التحليلات المتقدمة`), localized safety warnings (`7,462 لتر/يوم`), and `Charon` Arabic cloud voice support. |

---

## Evidence from Real Users: What We Learned & What We Changed (`U01`–`U05`)

Full qualitative session records and our blank protocol live in [`docs/usability_results_template.md`](docs/usability_results_template.md) and [`docs/USABILITY_TESTING_TEMPLATE.md`](docs/USABILITY_TESTING_TEMPLATE.md) *(uncollected numerical SUS/task-timing scores are honestly marked **Not collected** rather than fabricated)*:

| Reviewer | Background & Session Method | What We Learned from Real Usage | Concrete Action Taken in OasisGuard AI |
| :---: | :--- | :--- | :--- |
| **`U01`** | **Environmental Engineer** *(Live Google Meet walkthrough, 15 Dec)* | Long prose explanations of the water–salinity trade-off slowed down comprehension on first view. | **✅ Shipped (`EN` & `AR`)**: Refactored Home & salinity trade-off guidance into scannable, concise bilingual bullet points (`en.json`, `ar.json`, `app.js`). |
| **`U02`** | **Engineering Student** *(Independent written review, 15 Dec)* | 1) Unclear why *Crop Water Need*, *Current Irrigation*, and *Salt-Safe Alternative* show three different daily numbers.<br>2) Unclear why specialist review is still requested when modeled salt risk is `Low`.<br>3) Terms like *"baseline irrigation"*, *"leaching"*, and `ECw` vs. `ECe` needed plain definitions; raw weather table keys felt technical. | **✅ All 4 Shipped (`EN` & `AR`)**:<br>1) Added **"Why do the daily water numbers differ?"** collapsible breakdown on Home.<br>2) Added automatic **"Why check with a specialist when salt risk looks low?"** callout explaining unconfirmed lab `ECe` & drainage.<br>3) Added bilingual **Simple Terms Guide** and clean localized weather-provenance labels. |
| **`U03`** | **External User with Practical Farming Experience** *(Qualitative app review, 18 Dec 2026 — **practical user feedback, not formal agronomic validation**)* | Confirmed the bilingual UI is visually clear, the per-palm vs. whole-farm breakdown resolved initial confusion, soil/drip checks before cutting water make practical sense, and **voice guidance + AI Assistant are especially helpful for older farmers**. Crucially questioned whether synthetic demo volumes reflect peak-summer/saline-well conditions—reinforcing site-specific field calibration—and suggested seasonal shortcuts, water/electricity cost screening, SMS/supervisor sharing, multi-plot support, and affordable physical sensors. | **✅ Lightweight Decision-Support Helpers Added on `badr` Branch + Future Hardware Roadmap Preserved**:<br>• Added **1-click Al Dhafra seasonal `ET₀` presets** (`Winter 4.05` → `Summer 9.35 mm/d`), a clearly badged **user-entered Pumping Energy & Cost Estimator** (`kWh/m³`, `AED/kWh` — *not verified field savings*), and a **1-tap WhatsApp / SMS Field Summary** copy tool.<br>• Multi-plot GIS management, automated carrier SMS push alerts, and physical ESP32 sensor construction remain transparently logged for future field pilots. |
| **`U04`** | **External Tester (Anonymous)** *(Qualitative usability review, 19 Dec 2026)* | 1) Generic loading text made it unclear whether the app was connecting, validating inputs, calculating water demand, or preparing guidance.<br>2) Farm input validation needed inline highlighting beside affected inputs, distinction between impossible values vs. unusual-but-valid values, and retention of entered values on error. | **✅ Shipped (`EN` & `AR` RTL, Desktop & Mobile)**:<br>1) Added **sequential actual-stage loading indicators** (`Connecting…` → `Validating…` → `Calculating…` → `Preparing…`, zero fake delays).<br>2) Added **two-tier inline field validation** (`.field-invalid` blocking errors vs. `.field-warning` amber advisories, `aria-invalid` / `aria-describedby`, entered values & validation state preserved across `EN ↔ AR`). |
| **`U05`** | **External Tester (Anonymous)** *(Qualitative usability review, 19 Dec 2026)* | Separate Listen, Pause, and Stop audio buttons felt redundant and made playback state unclear. | **✅ Shipped (`EN` & `AR` RTL, Home · AI Assistant · Previews)**:<br>Consolidated into **one state-aware playback button** (`Listen to today's summary` / `Preview voice` → `Preparing audio…` → `Stop audio` → Idle) while preserving `Charon`, caching, and rapid language-switch safety. |

### Anonymous External User Survey & Independent Live Validation (`19 December 2026`)

In addition to `U01`–`U05`, we collected **9 anonymous Google Forms submissions** on 19 December 2026 and documented an **independent live browser validation** on production `v0.8.4` (full report in **[`docs/external_user_evidence_and_independent_validation.md`](docs/external_user_evidence_and_independent_validation.md)** and survey summary in [`docs/external_user_survey_results.md`](docs/external_user_survey_results.md)):
- **Screening & Non-Double-Counting**: `1` submission was excluded (unrelated AI photo editing), leaving **`8` retained relevant responses** (`7` self-reported first-time respondents and `1` returning respondent — returning respondents are **not** double-counted with `U01`–`U05`, and `1` retained follow-up with vague task evidence is not treated as a verified detailed usability session).
- **Ease of Use & Backgrounds (`n = 8`)**: Mean ease-of-use rating **`4.75 / 5`** (`7/8` or `87.5%` rated `5/5`; `1/8` rated `3/5`) across `5` adult students, `2` agriculture/environment/engineering professionals, and `1` person with practical farming experience.
- **Self-Reported Features Tested**: My Farm custom inputs (`7/8`), Simulation / Virtual Field Station (`7/8`), AI Assistant (`7/8`), Home dashboard (`6/8`), Analytics / report download (`4/8`), and Arabic language or voice playback (`3/8`).
- **Qualitative Themes, Controlled Retest & Preserved Concern**: Respondents valued the visual irrigation comparison, consolidated dashboard, adjustable simulation inputs, drip-irrigation educational explanations, and water-saving recommendations, while requesting real-time data, additional visual polish, better organization, and clearer feedback when applying edited farm inputs. One professional respondent reported that irrigation calculations appeared unchanged after editing farm inputs; a targeted independent live browser retest on production `v0.8.4` (`ET₀` `6 → 3 mm/day`, baseline `8,000 → 6,000 L/day`, pressing **Update live calculations**) observed crop demand updating `127 → 64 L/palm/day` and modeled alternative updating `7,462 → 3,731 L/day` across Home, Simulation, Advanced Analytics, and the clipboard report (`PASS` for tested workflow; reported calculation defect not reproduced). This targeted independent live check is distinct from the previously recorded `234 / 234` automated QA release gate (`b275c26`), no runtime fix was made in frozen `v0.8.4`, and the user feedback is preserved as a **potential usability concern requiring further investigation** — not a confirmed bug and not a completed fix ([`docs/external_user_evidence_and_independent_validation.md`](docs/external_user_evidence_and_independent_validation.md)).
- **Limitations**: Small anonymous convenience sample of self-reported usability feedback; cannot independently verify identity/uniqueness and does **not** represent population research, scientific field validation, or measured water savings.

---

## Novelty & Comparison with Existing Irrigation & Salinity Tools

Rather than claiming uniqueness over established agronomic models or commercial IoT platforms, OasisGuard AI occupies a distinct **lightweight, zero-hardware-barrier, bilingual uncertainty-and-salinity screening niche**:

| System / Category | Primary Scope & Official Basis | Key Strengths | How OasisGuard AI Differs (Complementary Niche) |
| :--- | :--- | :--- | :--- |
| **Fixed Timers & Weather / `ET`-Only Smart Controllers** | Constant daily runtime or `ETc`-matching weather schedules | Low cognitive effort; reduces winter water when groundwater is fresh (`ECw < 0.7 dS/m`) | Fixed `8,000 L/d` fails `163` water / `204` salt days in our 2025 Liwa ERA5 benchmark; `ET`-only (`LF = 0`) fails **`365 / 365` salinity days** on brackish wells (`ECw = 2.5 dS/m`). OasisGuard couples `ETc` with exact FAO-29 `40-30-20-10` leaching & target inversion. |
| **[FAO CROPWAT 8.0](https://www.fao.org/land-water/databases-and-software/cropwat/en/)** | Desktop Windows program using `FAO-56` crop water & scheme scheduling | Globally established reference tool; pairs with `CLIMWAT` (>5,000 stations) | Desktop technical tool without Arabic RTL mobile PWA UX, Common-Random-Numbers Monte Carlo uncertainty bands, counterfactual next-measurement ranking, or `EC_bulk ≠ lab ECe` sensor guards. |
| **[FAO AquaCrop](https://www.fao.org/aquacrop/en/)** | Dynamic daily canopy-cover & crop-water productivity model | Simulates biomass/yield response under water-limiting deficit irrigation | Requires detailed soil/cultivar parameterization; OasisGuard provides rapid steady-state `FAO-29`/`FAO-56` screening (plus an opt-in exploratory 4-layer transient salt-balance preview) for instant grower/advisor trade-off checks. |
| **[CropX](https://cropx.com/) & Commercial Telemetry Suites** | Proprietary hardware probes + commercial digital agronomy SaaS | Real-time wireless VWC/temp/EC telemetry, satellite imagery, commercial farm management | High upfront hardware/subscription barrier (`$1,000–$8,000+`); OasisGuard starts at **`$0` hardware cost** using manual/lab inputs and strictly blocks uncalibrated `EC_bulk → lab ECe` conflation. |
| **[ICBA Palm Smart Management](https://www.biosaline.org/)** | Research-backed UAE date palm IoT, drone/GIS & salinity trials | Empirically validated UAE date palm water-use and 5–15 dS/m salinity field trials | OasisGuard translates published `FAO` and UAE date palm findings (Al-Muaini et al., 2019a,b) into an open, zero-install bilingual PWA with `Charon` spoken summaries and SHA-256 traceable reports. |

---

## Feasibility, Operations & Cost Plan: Who Runs It, What It Costs & Who Benefits

| Deployment Dimension | Practical Real-World Plan for Al Dhafra |
| :--- | :--- |
| **1. Who Runs It?** | • **On the Farm**: Date palm farm owners, Arabic/English field supervisors, and visiting extension engineers open the **zero-install Progressive Web App** on any smartphone, tablet, or laptop (cached app shell + deterministic offline fallback when connectivity drops).<br>• **Hosting & Governance**: Single Linux Docker container (`FastAPI + SQLite WAL`, [`Dockerfile`](Dockerfile) with lean `requirements-pwa.txt` default, [`render.yaml`](render.yaml)) operable by an agricultural extension office, farmers' cooperative, university team, or water authority without GPUs or proprietary licenses. |
| **2. What Does It Cost?** | • **Current Demo Tier (`$0 / month`)**: Render Hobby web service (`0.1 CPU / 512 MB RAM` — introduces ~30–60s cold starts after 15 min inactivity and ephemeral `/tmp` SQLite) + **`$0` on-farm hardware** (uses Open-Meteo `CC BY 4.0`, handheld `ECw` meters, and periodic lab `ECe`).<br>• **Small Production Software Pilot (`$7–$25 USD / month`, `~26–92 AED / month`)**: Render Starter (`$7/mo`, always-on) or Standard (`$25/mo`, `1 CPU / 2 GB RAM`) with persistent disk or managed PostgreSQL (`~$6+/mo`) + metered Gemini API (fractions of a cent per query, with free deterministic fallback).<br>• **Optional Phase 2 Read-Only Solar ESP32-S3 Node (`~$130–$220 USD` / `~480–810 AED` est. BOM per block)**: Off-the-shelf ESP32-S3 + solar/LiFePO4 + IP65 box + inline pipe `ECw`/flow + multi-depth soil moisture/`EC_bulk` probes ([`docs/iot_hardware_architecture.md`](docs/iot_hardware_architecture.md)), paired with mandatory site-specific lab `ECe` calibration *(estimated future pilot BOM — not yet physically built)*. |
| **3. Who Benefits?** | • **Date Palm Growers**: Protect palm yield potential from hidden root-zone salt buildup while avoiding unnecessary winter over-pumping.<br>• **Older & Arabic-Speaking Supervisors**: Receive native `العربية` RTL cards, 1-tap WhatsApp/SMS summaries, and `Charon` spoken briefings.<br>• **Extension Engineers & Al Dhafra Aquifers**: Gain SHA-256 traceable reports, longitudinal lab `ECe` trend alerts, and salinity-safe groundwater stewardship. |

---

## Implemented Platform Architecture (`v0.8.4`)

1. **6 Synchronized Bilingual Views (`backend/app/static/`)**:
   - **Home**, **My Farm**, **Simulation**, **AI Assistant**, **Reports**, and **Advanced Analytics**, backed by one authoritative `state.activeSnapshot` across `EN ↔ AR` toggles and versioned service-worker shell revalidation.
2. **Deterministic FAO-56 / FAO-29 Engine, Crop-$K_c$ Module & CRN Monte Carlo (`src/oasisguard/`)**:
   - Single-source version governance (`src/oasisguard/_version.py`), FAO-56 `ETc = Kc × ET₀`, FAO-56 Table 12 / Eq. 62 hyper-arid wind/RH $K_c$ adjustment & Al-Muaini (2019b) canopy light-interception helpers (`src/oasisguard/agronomy/crop_coefficients.py`), exact FAO-29 `40-30-20-10` root-zone profile, 80-iteration monotone bisection (`S2_target`), vectorized Common-Random-Numbers Monte Carlo (`p05–p95`), and Phase C counterfactual measurement-sensitivity ranking.
3. **365-Day Historical Liwa ERA5 Simulation & Exploratory 4-Layer Transient Salt Balance**:
   - Evaluates Fixed Baseline (`S0`), Crop-Only (`S1`), and Uncertainty-Aware (`Phase B`) across 365 consecutive days of 2025 Liwa Oasis ERA5 weather (`2,540.6 mm` annual `ET₀`, SHA-256 verified archive), reconciling **`14.51%`** (`ECw = 2.5 dS/m`, `3,744.4 m³/yr`) and **`21.42%`** (`ECw = 1.2 dS/m`, `3,441.8 m³/yr`) modeled reductions against a `4,380 m³/yr` excess baseline, plus an opt-in 4-layer (`40-30-20-10`) daily transient salt-mass balance preview (`mass_balance_closure_error < 1e-9`, `field_calibrated = False`).
4. **ESP32-S3 Virtual Field Station & Thread-Safe WAL SQLite Longitudinal Measurements**:
   - Deterministic hardware simulator (`backend/app/domain/virtual_station.py`) feeding only valid `ECw` (`EC25`) and flow (`27.52 L/min`) into FastAPI tagged `SIMULATED TELEMETRY` while blocking `EC_bulk → lab ECe` misuse and withholding outdated recommendations.
   - Thread-safe `WAL`-mode SQLite repository (`backend/app/db.py`) with longitudinal `farm_measurements` endpoints (`GET/POST /api/v1/farms/{id}/measurements`), automatic `EC25` temperature normalization, and 3-point laboratory `ECe` rising-trend screening.
5. **Grounded Gemini Copilot, `Charon` Cloud Voice & Cloud Security**:
   - `gemini-2.5-flash` → `gemini-3.1-flash-lite` → deterministic offline fallback; `Charon`/`Aoede`/`Sulafat` Cloud TTS with math-context-only `"In"` expansion; `HttpOnly; Secure` HMAC session cookies, CSRF validation, bounded rate-limit pruning, and SHA-256 report exports.

---

## Scientific Research, Figures & Master Execution Plan (`researches/`)

| Deliverable | Path | Description |
| :--- | :--- | :--- |
| **Research Overview & Rubric Matrix** | [`researches/README.md`](researches/README.md) | Validated summary of scientific findings, rubric traceability, and reproduction commands |
| **Scientific Research Dossier (Final 15-Page PDF)** | [`researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](researches/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) | Finalized 15-page `v0.8.1` scientific & empirical verification dossier with embedded 300-DPI figures |
| **Numerical Verification Report (11-Page PDF)** | [`researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](researches/docs/OasisGuard_AI_Numerical_Verification_Report.pdf) | Independent equation-by-equation numerical verification report (`FAO-56`, `FAO-29`, golden cases) |
| **Scientific Research Dossier (Markdown Source)** | [`researches/docs/scientific_research.md`](researches/docs/scientific_research.md) | Full Markdown source (`EQ-01`–`EQ-12`, 26 verified citations with DOIs/ISBNs) |
| **Multi-Agent Master Plan (`v3.0.1`)** | [`researches/spec/agent/plan.md`](researches/spec/agent/plan.md) | Architecture, guardrails (`G1`–`G7`), Pydantic contracts, `thresholds.yaml`, and TDD golden cases |
| **Multi-Device Live Demo Showcase** | [`researches/docs/demo_screenshots/`](researches/docs/demo_screenshots/) | Mobile · Tablet · Laptop composite (`device_trio_showcase.png`) + 6 live feature captures |

| Figure 1 — FAO-29 Salinity Physics & `EC25` | Figure 2 — Monotone Target Inversion & Frontier |
| :---: | :---: |
| [![Figure 1 Salinity Physics](researches/docs/figures/fig1_salinity_physics.png)](researches/docs/figures/fig1_salinity_physics.png) | [![Figure 2 Trade-Off Frontier](researches/docs/figures/fig2_tradeoff_frontier.png)](researches/docs/figures/fig2_tradeoff_frontier.png) |
| **Figure 3 — Phase B CRN Monte Carlo & Phase C Sensitivity** | **Figure 4 — 2025 Liwa ERA5 365-Day Policy Simulation** |
| [![Figure 3 Monte Carlo & Sensitivity](researches/docs/figures/fig3_mc_uncertainty_and_sensitivity.png)](researches/docs/figures/fig3_mc_uncertainty_and_sensitivity.png) | [![Figure 4 Liwa 2025 Simulation](researches/docs/figures/fig4_liwa_2025_historical_simulation.png)](researches/docs/figures/fig4_liwa_2025_historical_simulation.png) |

---

## Quick Start & Automated Quality Assurance

### 1. Run Locally (FastAPI Responsive PWA)
Optional: copy [`.env.example`](.env.example) to `.env` (gitignored) and add `OASISGUARD_GEMINI_API_KEY` for live Gemini Copilot/TTS (without a key, the app runs 100% cleanly in deterministic offline mode).

```bash
# Linux / macOS
PYTHONPATH=src:backend uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# Windows PowerShell
$env:PYTHONPATH="src;backend"; uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
- **Responsive PWA**: `http://127.0.0.1:8000/`
- **FastAPI OpenAPI Docs**: `http://127.0.0.1:8000/docs`

### 2. Run the Automated Test Suite & QA Gate
```bash
# Fast unit, scientific, numerical, SQLite WAL & API regression suite
PYTHONPATH=src:backend pytest -v tests backend/tests --ignore=tests/e2e

# Full release audit runner (including 3-browser Playwright E2E/WCAG/PWA checks)
python scripts/run_qa_audit.py
```
The full **`234 / 234` automated release gate** passed on **`v0.8.4`** (`191` Pytest unit/scientific/numerical/SQLite WAL/API/voice/VFS tests + `43` Chromium/Firefox/WebKit Playwright E2E/WCAG/PWA/landing/usability/judge-UX tests; `0` failures under headless emulation, `physical_device_tested = false`). See [`TEST_REPORT.md`](TEST_REPORT.md), [`JUDGES.md`](JUDGES.md), and [`DEPLOYMENT.md`](DEPLOYMENT.md) for full details.

---

## Repository Structure

```text
Oasisguard_AI/
├── README.md                                               # Unified submission overview, rubric evidence, video/live links & device showcase
├── .github/workflows/ci.yml                                # Automated GitHub Actions Pytest, archive SHA-256 & 3-browser Playwright CI gate
├── backend/                                                # FastAPI + SQLite WAL backend, Responsive PWA, Copilot, TTS, VFS & API tests
├── src/oasisguard/                                         # FAO-56/29 engine, crop Kc, CRN Monte Carlo, historical/transient sim, TTS & reports
├── config/thresholds.yaml                                  # Cited agronomic parameter & threshold registry
├── data/                                                   # Bundled offline weather cache & SHA-256 verified 2025 Liwa ERA5 archive
├── tests/                                                  # Core scientific, frontier, numerical, DB, voice/TTS, VFS & Playwright E2E suites
├── scripts/                                                # QA audit runner, staging smoke suite, cloud startup & TTS verification scripts
├── Dockerfile · requirements-pwa.txt · render.yaml         # Lean PWA default Docker build + isolated staging/production Render blueprints
├── SCIENTIFIC_VALIDATION.md · TEST_REPORT.md               # Scientific validation report & versioned QA checkpoint report
├── DEPLOYMENT.md · DEMO_GUIDE.md · CHANGELOG.md            # Deployment, demo workflow & full release history
├── docs/                                                   # Demo transcript/SRT/thumbnail, usability evidence, IoT architecture & docs/archive/
└── researches/                                             # Final 15-page Research Dossier PDF, 11-page Numerical Verification PDF, figures & plan
```

---

## Scientific Integrity & Attribution Notes

- **Decision Aid, Not Prescription**: Screening equations (`FAO-29` / `FAO-56`), transient previews, and user-entered pumping cost estimates are decision-support aids—never autonomous agronomic prescriptions or claims of empirically measured field water savings.
- **Usability & Practical User Feedback vs. Formal Agronomic Validation**: Qualitative feedback from five external reviewers ([`docs/usability_results_template.md`](docs/usability_results_template.md): `U01`, `U02`, `U04`, and `U05` usability sessions, plus `U03` providing **practical user feedback** from farming experience—explicitly **not** formal agronomic validation) and the separate 19 December 2026 anonymous external survey & independent live validation ([`docs/external_user_evidence_and_independent_validation.md`](docs/external_user_evidence_and_independent_validation.md) · [`docs/external_user_survey_results.md`](docs/external_user_survey_results.md), `8` retained relevant responses, not double-counted with `U01`–`U05`) inform usability and workflow clarity; formal empirical field trials and physical sensor calibration remain planned future work.
- **Data Licensing**: Weather integration uses Open-Meteo Forecast / ERA5 Reanalysis APIs (`et0_fao_evapotranspiration`, **CC BY 4.0** attribution).
