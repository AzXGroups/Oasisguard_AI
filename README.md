# OasisGuard AI (`v0.8.1`)

**Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra**  
*Tatweer Hackathon 2026 (Edition 2) — Environment Track*

> **Advisory Decision-Support Only**: OasisGuard AI does not perform autonomous pump or valve actuation, does not deploy trained ML forecasts (`predictions_served = false`), does not connect to physical farm hardware (`iot_connected = false`), and does not claim empirically verified field water savings. All irrigation and salinity outputs are modeled screening estimates requiring specialist confirmation before field changes.

---

## Quick Submission Links

| Resource | Link | Details |
| :--- | :--- | :--- |
| **Live Production MVP** | **[https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)** | Deployed FastAPI Responsive PWA (English LTR & Arabic RTL, Desktop, Tablet & Mobile, Cloud Voice; Staging mirror: [oasisguard-ai-staging.onrender.com](https://oasisguard-ai-staging.onrender.com/) — *note: if container was idle on cloud hosting, initial wake-up takes ~30–45s and `<0.5s` once warm*) |
| **Final Demonstration Video (`1080p`)** | **[YouTube — Watch Instant Stream (`3m 46s`)](https://www.youtube.com/watch?v=G0EWEUMcWp0)** · **[GitHub Release `v0.8.1` MP4](https://github.com/AzXGroups/Oasisguard_AI/releases/tag/v0.8.1)** | Genuine `1080p` live production footage (Desktop + Mobile AR RTL, `Charon` cloud narration, synced subtitles) |
| **Demo Transcript, Subtitles & Verification** | [`docs/demo/OasisGuard_Final_Narration_Transcript.md`](docs/demo/OasisGuard_Final_Narration_Transcript.md) · [`OasisGuard_Final_Subtitles.srt`](docs/demo/OasisGuard_Final_Subtitles.srt) · [`VERIFICATION_SUMMARY.md`](docs/demo/VERIFICATION_SUMMARY.md) | Timestamped 9-scene narration, 36-cue SRT, and `ffprobe` / listening verification summary |
| **Scientific Methodology & Research PDFs** | [`SCIENTIFIC_VALIDATION.md`](SCIENTIFIC_VALIDATION.md) · [`badr/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](badr/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) · [`badr/docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](badr/docs/OasisGuard_AI_Numerical_Verification_Report.pdf) | 15-page typeset `v0.8.1` scientific dossier (`EQ-01`–`EQ-12`, 26 verified references, 4 300-DPI figures, `14.51%` vs. `21.42%` reconciliation) + 11-page independent numerical verification report |
| **Automated QA & Test Evidence** | [`TEST_REPORT.md`](TEST_REPORT.md) | **Full `222 / 222` automated test gate passed on `9505f8c`** (`184` Pytest + `38` 3-browser Playwright), **followed by `7` targeted tests for production hotfix `2414738`**, + `19 / 19` live HTTPS staging checks |
| **Real-User Testing Evidence & Template** | [`docs/usability_results_template.md`](docs/usability_results_template.md) · [`docs/USABILITY_TESTING_TEMPLATE.md`](docs/USABILITY_TESTING_TEMPLATE.md) | 3 genuine qualitative external reviews (`U01`, `U02` engineering backgrounds; `U03` practical user feedback from farming experience — **not** formal agronomic validation; roadmap items not claimed as implemented) + blank template |
| **Virtual Hardware Integration Concept** | [`docs/iot_hardware_architecture.md`](docs/iot_hardware_architecture.md) | Deterministic ESP32-S3 simulation prototype architecture (not physically constructed; no valve actuation) |
| **Release History** | [`CHANGELOG.md`](CHANGELOG.md) | Full changelog from `v0.1` through `v0.8.0` (`992079a`), `v0.8.1` (`9505f8c` / `20840f9`), and production PWA hotfix `2414738` |

### Final Demonstration Video (`1080p` — Click to Watch on YouTube)

[![OasisGuard AI Final Demonstration Video — Watch on YouTube](docs/demo/OasisGuard_Final_Demo_Thumbnail.png)](https://www.youtube.com/watch?v=G0EWEUMcWp0)

### How Judges Can Try the Working MVP in 60 Seconds
1. **Open the Live App**: Visit **[https://oasisguard-ai-demo.onrender.com/](https://oasisguard-ai-demo.onrender.com/)** on desktop, tablet, or smartphone (no login or installation required).
2. **Switch Scenarios & Language**: Use the top-right selector to switch between **`Demo farm · Normal conditions`**, **`Demo farm · Excess irrigation`**, and **`Demo farm · High salinity`** (watch the non-overridable red salinity safety lockout trigger), then toggle **`العربية`** for full Arabic RTL + **`Listen to today's summary`** (`Charon` cloud voice).
3. **Run the 365-Day Liwa Simulation & ESP32 Telemetry Prototype**: Open **`Simulation`** → click **`Run full 2025 comparison`** (evaluates 365 days of verified 2025 Liwa ERA5 weather in `<0.4s`), then step the **Virtual Field Station** (`▶ Start` / `⏭ Step +15m` → `Analyze Simulated Telemetry` → test `Sensor Failure` to observe stale-telemetry withholding).
4. **Inspect Physics, Uncertainty & Grounded AI**: Open **`Advanced Analytics`** to inspect the FAO-29 `40-30-20-10` frontier, Common-Random-Numbers Monte Carlo `p05–p95` bands, and counterfactual Measurement Intelligence ranking, or ask **`AI Assistant`** a farm question and export a SHA-256 stamped report under **`Reports`**.

---

## Changes Since Milestone 3 (`15 December` → `19 December 2026`)

| Capability Area | Milestone 3 State (`v0.7.1`, 15 Dec) | Final Submission State (`v0.8.1`, 19 Dec) |
| :--- | :--- | :--- |
| **1. Frontend & Mobile Accessibility** | Desktop-oriented Streamlit prototype (`app.py`) | Unified **mobile-first bilingual (EN LTR / AR RTL) FastAPI Progressive Web App** (`390×844` phone, `768×1024` tablet, `1440×900` laptop to `5K` UHD) backed by one authoritative `state.activeSnapshot` and versioned PWA cache revalidation (`2414738`). |
| **2. Agronomic & Uncertainty Engine** | Coarse 20-point leaching grid screening | Added **Phase A exact 80-iteration monotone-bisection target inversion (`S2_target`)**, **Phase B vectorized Common-Random-Numbers Monte Carlo screening** (`p05–p95` `ECe_ss`, honest unbounded `LF = 0` handling), and **Phase C counterfactual decision-sensitivity Measurement Intelligence**. |
| **3. Regional Historical Evaluation** | Single-day weather snapshot evaluation | Added **Phase D 365-day multi-policy simulation** on verified **2025 Liwa Oasis (Mezaira'a) ERA5 reanalysis** (`2,540.6 mm` annual `ET₀`), reconciling `14.51%` (`ECw = 2.5 dS/m`) and `21.42%` (`ECw = 1.2 dS/m`) modeled reductions against a `4,380 m³/yr` excess baseline. |
| **4. Virtual Hardware Integration** | Static `/api/v1/iot/contract` JSON placeholder | Added **Phase 9 / 9.1 interactive ESP32-S3 Virtual Field Station simulator** (`SIMULATED TELEMETRY` pipeline bridge, USDA HB-60 `EC25` compensation, strict `EC_bulk ≠ lab ECe` quarantine, and `EN ↔ AR` stale-telemetry withholding). |
| **5. Grounded Copilot & Cloud Voice** | Text-only assistant without cloud speech | Hardened **`gemini-2.5-flash` grounded Copilot** (`Practical Guidance` & `Scientific Analysis` modes + offline deterministic fallback) and added **`Charon` Gemini Cloud TTS** bilingual audio summaries with math-context-only `"In"` symbol expansion and zero prompt leakage. |
| **6. Verification & Real-User Evidence** | `89` automated tests + `2` usability reviews (`U01`, `U02`) | **Full `222 / 222` automated gate passed on `9505f8c`** (`184` Pytest + `38` 3-browser Playwright) + **`7` targeted hotfix tests on `2414738`** + **`19 / 19` live HTTPS staging checks**, `5` shipped EN/AR UX improvements from `U01`/`U02`, practical farming feedback **`U03`**, 15-page Final Research Dossier PDF, and 11-page Independent Numerical Verification Report PDF. |

---

## Problem, Target Users & Al Dhafra Environment Track Fit

### The Al Dhafra Water–Salinity Dilemma
Date palm (*Phoenix dactylifera* L.) orchards in **Liwa and Al Dhafra** depend on brackish-to-saline groundwater atop non-renewable desert aquifers with near-zero natural recharge (Fragaszy & McDonnell, 2017, *IWMI Report 15*). Growers face an acute two-sided physical trap:
- **Fixed daily calendar schedules** severely over-extract scarce groundwater during cool winter months (`ET₀ ≈ 4.05 mm/day`) while under-irrigating during peak summer advection (`ET₀ ≈ 9.35 mm/day`).
- **Cutting water purely to match crop evapotranspiration (`ETc`, zero leaching)** leaves dissolved salts behind in the root zone, causing rapid osmotic stress and secondary soil salinization above the FAO-29 `4.0 dS/m` date palm threshold (Al-Muaini et al., 2019a,b).

**OasisGuard AI** is a **software-first, human-in-the-loop decision-support platform** built specifically for this trade-off:

> **Core Research Question**: *Can a transparent, low-cost application combine water-demand estimates, salinity physics, and uncertainty analysis to give growers more useful irrigation decisions than a fixed daily schedule, without increasing modeled salt risk?*

### Clear Target Users in Al Dhafra

| Target User Group | Primary Need on the Farm | How OasisGuard AI Serves Them |
| :--- | :--- | :--- |
| **1. Al Dhafra Date Palm Farm Owners** | Know when seasonal irrigation can be safely reduced—and when high well salinity forbids cutting water. | Plain-language daily farm vs. per-palm water KPIs, clear red/amber/green salt-risk guardrails, and Measurement Intelligence showing which single field check (drip uniformity, `ET₀`, `ECw`, or lab `ECe`) unlocks safer decisions. |
| **2. Arabic- & English-Speaking Farm Supervisors & Older Growers** | Accessible field guidance on mobile phones without scientific jargon or complex app store installs. | Native **Arabic RTL (`العربية`)** & English LTR browser PWA, thumb-friendly bottom navigation, plain-language glossary, and 1-tap **`Charon` spoken audio summaries**. |
| **3. Agricultural Extension Engineers & Advisors** | Auditable FAO-56 / FAO-29 physics, uncertainty bounds, and protection against uncalibrated cheap soil sensors. | **Advanced Analytics** (`40-30-20-10` trade-off frontier, `p05–p95` CRN Monte Carlo bands, 365-day Liwa policy comparison), strict `EC_bulk ≠ lab ECe` quarantine, and **SHA-256 stamped HTML/MD/JSON/CSV reports**. |

---

## Live Multi-Device Responsive Showcase & Feature Walkthrough

All screenshots below were captured directly from the live deployed **OasisGuard AI** application ([production](https://oasisguard-ai-demo.onrender.com/) & [staging](https://oasisguard-ai-staging.onrender.com/)).

### Mobile · Tablet · Laptop Responsive Viewports

![OasisGuard AI Multi-Device Showcase — Mobile, Tablet, and Laptop](badr/docs/demo_screenshots/device_trio_showcase.png)

| Form Factor | Tested Viewport | Adaptive Layout Behavior | Raw Capture |
| :--- | :--- | :--- | :--- |
| **Mobile Phone (Left)** | `390 × 844` | Compact top bar (`EN \| العربية`), single-column stacked KPI cards (`127 L/palm/day`, `8,000 L/day`), prominent safety banner, and thumb-friendly bottom navigation dock (`Home`, `My Farm`, `Sim`, `AI`, `Reports`, `Analytics`). | [`mobile_home_en.png`](badr/docs/demo_screenshots/mobile_home_en.png) |
| **Tablet (Center)** | `768 × 1024` | Balanced 2-column touch metric grid, full advisory & next-measurement guidance cards (`Drip Application Efficiency & Uniformity`), oasis visual card, and bottom navigation bar. | [`tablet_home_en.png`](badr/docs/demo_screenshots/tablet_home_en.png) |
| **Laptop / Desktop (Right)** | `1440 × 900` | Full left navigation rail (`FastAPI connected`) paired with a dual-pane workspace combining live farm KPIs on the left and interactive irrigation simulation + inline Copilot prompt on the right. | [`laptop_home_en.png`](badr/docs/demo_screenshots/laptop_home_en.png) |

### Verified Live Feature Demo Walkthrough

| Demo Test 1 — High-Salinity Safety Lockout | Demo Test 2 — FAO-29 Water–Salinity Frontier |
| :---: | :---: |
| [![High Salinity Demo Test](badr/docs/demo_screenshots/demo_high_salinity.png)](badr/docs/demo_screenshots/demo_high_salinity.png) | [![FAO-29 Frontier Analytics Demo Test](badr/docs/demo_screenshots/demo_analytics_frontier.png)](badr/docs/demo_screenshots/demo_analytics_frontier.png) |
| Switching to **`Demo farm · High salinity`** elevates the status badge to **`High modeled risk`** and triggers the non-overridable safety lockout (*"High modeled salt risk — do not reduce irrigation"*), withholding water-reduction advice until lab soil `ECe` and specialist review are completed. | **`Advanced Analytics`** renders the FAO-29 `40-30-20-10` root-zone salinity frontier against `ECe_t = 4.0 dS/m` and `ECe_90 = 6.8 dS/m`, comparing `S0` (`8,000 L/day`, `ECe_ss = 3.27 dS/m`), `S1` (`6,352.9 L/day`, `0%` LF), `S2` (`6,611.2 L/day`, `9.67 dS/m`), and `S2_target` (`7,461.7 L/day`, `14.9%` LF, `4.0 dS/m`). |
| **Demo Test 3 — Interactive Farm Simulation & Root-Zone Profile** | **Demo Test 4 — ESP32 Virtual Field Station (`SIMULATED TELEMETRY`)** |
| [![Interactive Farm Simulation Demo](badr/docs/demo_screenshots/demo_farm_simulation.png)](badr/docs/demo_screenshots/demo_farm_simulation.png) | [![ESP32 Virtual Field Station Demo](badr/docs/demo_screenshots/demo_virtual_field_station.png)](badr/docs/demo_screenshots/demo_virtual_field_station.png) |
| **`Simulation`** compares `Current Watering (Baseline S0)` against the `Robust Modeled Alternative (Frontier LF=28%, 8,842.9 L/day, 86.8% assumed satisfaction)` across 4 conceptual `40-30-20-10` root-zone depth quarters with explicit non-transient steady-state disclosure. | **`Virtual Field Station`** steps deterministic ESP32-S3 telemetry into FastAPI (`ECw → Engine: 2.45 dS/m`, `Applied → Engine: 7,845 L/day`, `Bulk EC as Lab ECe: No (Blocked)`, `Status: feasible_requires_review`) while preserving stale-telemetry snapshots across `EN ↔ AR` switches. |
| **Demo Test 5 — Grounded AI Assistant (`Gemini 2.5 Flash`)** | **Demo Test 6 — Full Arabic RTL Localization (`العربية`)** |
| [![AI Assistant Demo Test](badr/docs/demo_screenshots/demo_ai_assistant.png)](badr/docs/demo_screenshots/demo_ai_assistant.png) | [![Arabic RTL Demo Test](badr/docs/demo_screenshots/demo_arabic_rtl.png)](badr/docs/demo_screenshots/demo_arabic_rtl.png) |
| Querying *"What is the current farm water demand and salinity risk?"* in **`Practical Guidance`** mode (`AI Online`) returns deterministic engine-grounded figures (`8,000 L/day` baseline, `6,352.9 L/day` / `127.1 L/palm` crop-only demand, `ECw = 2.5 dS/m`, `ECe_ss = 3.3 dS/m`) with laboratory verification caveats. | Toggling **`العربية`** switches the entire application into native `dir="rtl"` layout with a right-anchored navigation rail (`الرئيسية`, `مزرعتي`, `المحاكاة`, `المساعد الذكي`, `التقارير`, `التحليلات المتقدمة`), localized safety warnings (`7,462 لتر/يوم`), and `Charon` Arabic cloud voice support. |

---

## Evidence from Real Users: What We Learned & What We Changed (`U01`–`U03`)

Full qualitative session records and our blank protocol live in [`docs/usability_results_template.md`](docs/usability_results_template.md) and [`docs/USABILITY_TESTING_TEMPLATE.md`](docs/USABILITY_TESTING_TEMPLATE.md) *(uncollected numerical SUS/task-timing scores are honestly marked **Not collected** rather than fabricated)*:

| Reviewer | Background & Session Method | What We Learned from Real Usage | Concrete Action Taken in OasisGuard AI |
| :---: | :--- | :--- | :--- |
| **`U01`** | **Environmental Engineer** *(Live Google Meet walkthrough, M3)* | Long prose explanations of the water–salinity trade-off slowed down comprehension on first view. | **✅ Shipped (`EN` & `AR`)**: Refactored Home & salinity trade-off guidance into scannable, concise bilingual bullet points (`en.json`, `ar.json`, `app.js`). |
| **`U02`** | **Engineering Student** *(Independent written review, M3)* | 1) Unclear why *Crop Water Need*, *Current Irrigation*, and *Salt-Safe Alternative* show three different daily numbers.<br>2) Unclear why specialist review is still requested when modeled salt risk is `Low`.<br>3) Terms like *"baseline irrigation"*, *"leaching"*, and `ECw` vs. `ECe` needed plain definitions; raw weather table keys felt technical. | **✅ All 4 Shipped (`EN` & `AR`)**:<br>1) Added **"Why do the daily water numbers differ?"** collapsible breakdown on Home.<br>2) Added automatic **"Why check with a specialist when salt risk looks low?"** callout explaining unconfirmed lab `ECe` & drainage.<br>3) Added bilingual **Simple Terms Guide** and clean localized weather-provenance labels. |
| **`U03`** | **External User with Practical Farming Experience** *(Qualitative app review, 18 Dec 2026 — **practical user feedback, not formal agronomic validation**)* | Confirmed the bilingual UI is visually clear, the per-palm vs. whole-farm breakdown resolved initial confusion, soil/drip checks before cutting water make practical sense, and **voice guidance + AI Assistant are especially helpful for older farmers**. Crucially questioned whether synthetic demo volumes reflect peak-summer/saline-well conditions—reinforcing the need for site-specific field calibration—and suggested 6 future enhancements. | **📋 Recorded Transparently for Future Roadmap (No Implementation Claimed)**: Logged simplified seasonal controls, water/electricity cost estimates, SMS alerts, multi-plot management, easier simulation onboarding, and affordable physical sensor integration as future priorities while reinforcing non-prescription disclosures. |

---

## Novelty & Differentiation: Why Existing Solutions Do Not Already Do This

| Capability / Safety Dimension | Fixed Calendar Timers | Weather / `ET`-Only Smart Controllers | Desktop Research Models *(FAO CropWat / AquaCrop)* | Generic AI / LLM Chatbots | **OasisGuard AI (`v0.8.1`)** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Couples FAO-56 Water Demand with Exact FAO-29 `40-30-20-10` Salinity & Monotone Target Inversion** | ❌ Fixed volume all year (`163` water / `204` salt fail days in 2025 Liwa sim) | ❌ Cuts water to `ETc` (`LF = 0`), causing **`365/365` salt failures** on brackish wells | 🟡 Simulates forward runs, but lacks instant monotone-bisection target inversion + live web advisory gates | ❌ Cannot execute verified numerical physics reliably | **✅ Exact `40-30-20-10` closure + 80-step bisection `S2_target` + 365-day Liwa ERA5 comparison** |
| **CRN Monte Carlo Uncertainty + Counterfactual Next-Measurement Ranking** | ❌ None | ❌ None | ❌ Manual desktop sensitivity runs only | ❌ Uncalibrated text guesses | **✅ Shared-draw CRN `p05–p95` bands + dynamic ranking of which single field check reduces uncertainty most** |
| **Physicochemical Quarantine (`ECw` vs. Lab `ECe` vs. Raw `EC_bulk`) & Stale-Telemetry Lockout** | ❌ None | ❌ Often treats cheap bulk EC probes as soil salinity thresholds | 🟡 Assumes pre-cleaned expert inputs | ❌ Frequently conflates `EC_bulk` with lab `ECe` | **✅ Structurally blocks `EC_bulk → ECe` misuse and withholds advice when telemetry is stale (`EN ↔ AR`)** |
| **Zero-Install Mobile Arabic RTL PWA + Domain-Safe Cloud Voice (`Charon`)** | ❌ Hardware timer panel | 🟡 Proprietary vendor apps, rarely Arabic RTL + voice | ❌ Windows desktop software, English-centric | 🟡 Unconstrained chat UI without deterministic engine lock | **✅ Installable EN/AR RTL mobile PWA + `Charon` voice with math-aware symbol speech & offline fallback** |
| **Upfront On-Farm Hardware Barrier** | Low | High (`$1,000–$8,000+` proprietary controllers/probes) | `$0` (expert desktop tool) | `$0` (unsafe for direct farm prescriptions) | **`$0` hardware required to start** (works today with manual/lab readings; optional low-cost ESP32 roadmap) |

---

## Feasibility, Cost & Operational Model: Who Runs It, What It Costs & Who Benefits

| Deployment Dimension | Practical Real-World Answer for Al Dhafra |
| :--- | :--- |
| **1. Who Runs It?** | • **On the Farm**: Farm owners, Arabic/English field supervisors, and visiting agricultural extension engineers open the **zero-install Progressive Web App** on any existing smartphone, tablet, or laptop (works offline for cached shell + deterministic fallback when connectivity drops).<br>• **Hosting & Governance**: Deployed as **one lightweight Linux Docker container** (`FastAPI + SQLite`, [`Dockerfile`](Dockerfile) / [`render.yaml`](render.yaml)) operable by an agricultural extension office, farmers' cooperative, university research team, or regional water program with zero GPU or proprietary license dependencies. |
| **2. What Does It Cost?** | • **Phase 1 — Software-Only Advisory Mode (Operational Today)**: **`~$0–$7 USD / month` (`~0–26 AED / month`)** for single-container cloud hosting + **`$0` on-farm hardware cost** (operates immediately using Open-Meteo `CC BY 4.0` weather, existing pump flow/runtime estimates, handheld water `ECw` meters, and periodic laboratory saturated-paste `ECe` checks; optional Gemini API usage costs fractions of a cent per query with free deterministic offline fallback).<br>• **Phase 2 — Optional Read-Only Solar ESP32-S3 Telemetry Node (Future Phase 10–11 Pilot)**: **`~$130–$220 USD` (`~480–810 AED`) estimated off-the-shelf component BOM per block** (ESP32-S3 + solar/LiFePO4 enclosure + industrial RS-485 `ECw` probe + DS18B20 temperature + inline flow meter + multi-depth moisture/`EC_bulk` probe in [`docs/iot_hardware_architecture.md`](docs/iot_hardware_architecture.md)), compared with **`$2,500–$8,000+` (`9,000–29,000+ AED`)** proprietary commercial telemetry stations *(disclosed transparently as an estimated future BOM — not yet physically constructed)*. |
| **3. Who Benefits?** | • **Date Palm Growers**: Avoid both hidden root-zone salt accumulation (protecting fruit yield potential) and unnecessary winter over-pumping.<br>• **Older & Arabic-Speaking Farm Workers**: Receive clear `العربية` RTL visual cards and `Charon` spoken summaries instead of dense agronomic equations.<br>• **Extension Specialists & Researchers**: Gain SHA-256 traceable reports, explicit evidence-gating (`missing_recent_soil_ece`, `missing_drainage_evidence`), and prioritized field-measurement checklists.<br>• **Al Dhafra Groundwater Sustainability**: Supports responsible stewardship of Liwa and Al Dhafra's non-renewable aquifers without risking secondary soil salinization. |

---

## Implemented Platform Architecture (`v0.8.0` / `v0.8.1`)

Built on a **FastAPI + SQLite** backend serving a responsive **Progressive Web App (PWA)** in **English (LTR)** and **Arabic (RTL)** across mobile (`390×844`), tablet (`768×1024`), desktop (`1440×900`), 4K, and 5K displays (legacy Streamlit interface retained in `app.py`):

1. **Farmer-Friendly & Scientific Views (6 Synchronized Pages)**:
   - **Home**, **My Farm**, **Simulation**, **AI Assistant**, **Reports**, and **Advanced Analytics**, backed by one authoritative active analysis snapshot (`state.activeSnapshot`) so every screen, assistant reply, spoken summary, and exported report stays strictly consistent—including across `EN ↔ AR` localization toggles when retained stale telemetry is active.
2. **Deterministic FAO-56 / FAO-29 Engine & Monte Carlo Uncertainty (`src/oasisguard/decision/`)**:
   - Computes `ETc = Kc × ET₀` (per farm & per palm) using live Open-Meteo `ET₀` (CC BY 4.0) with bundled disk cache and offline Hargreaves–Samani fallback.
   - Enforces strict physicochemical separation of `ECw`, laboratory saturated-paste `ECe`, and raw `EC_bulk`, with 25°C USDA HB-60 temperature compensation (`EC25`).
   - Evaluates the full `LF = 0.05..0.45` water–salinity trade-off frontier, exact monotone bisection target inversion (`S2_target`), vectorized Common-Random-Numbers Monte Carlo screening (`p05–p95` `ECe_ss`), and counterfactual decision-sensitivity Measurement Intelligence (`formal_evpi_claimed = false`).
3. **365-Day Historical Al Dhafra Multi-Policy Simulation (`2025 Liwa ERA5`)**:
   - Compares Fixed Baseline (`S0`), Crop-Only (`S1`), and Uncertainty-Aware (`Phase B`) policies across 365 consecutive days (`2025-01-01` to `2025-12-31`) of Liwa Oasis ERA5 weather (`2,540.6 mm` annual `ET₀`, `CC BY 4.0`).
   - Against an over-irrigated **`4,380.0 m³/yr` (`12,000 L/day`)** fixed baseline, modeled annual application moves to **`3,441.8 m³/yr` (`-21.42%`)** in the `Demo farm · Excess irrigation` preset (`ECw = 1.2 dS/m`, shown in Scene 4 of the Final Demo Video) and **`3,744.4 m³/yr` (`-14.51%`)** under moderately brackish groundwater (`ECw = 2.5 dS/m`) with `0` nominal water or salinity constraint failures *(modeled steady-state screening outcomes, not verified field savings)*.
4. **Virtual Field Station — Simulated ESP32 Integration Prototype**:
   - Interactive deterministic ESP32-style telemetry simulator inside **Simulation** (`backend/app/domain/virtual_station.py`, `/api/v1/iot/virtual-station/*`) covering **Normal Conditions**, **Excess Irrigation**, **High Salinity**, and **Sensor Failure** with Start, Pause, Step, and Reset controls.
   - Feeds ONLY valid, non-stale simulated irrigation-water `ECw` (`EC25`) and delivered volume (`L/day`) into the FastAPI analysis pipeline tagged **`SIMULATED TELEMETRY`**, never treats bulk soil EC as laboratory `ECe`, preserves the last valid analysis labeled **`Last valid analysis — outdated telemetry`** on sensor failure across language and view changes, and withholds current irrigation recommendations until valid measurements are restored.
   - **Honesty Disclosure**: Simulated hardware integration prototype only — not a physically constructed or field-validated device, with zero pump/valve actuation.
5. **Bilingual AI Assistant & Cloud Voice Accessibility (`Charon`)**:
   - Grounded Google Gemini assistant (`gemini-2.5-flash` with bounded failover to `gemini-3.1-flash-lite` and deterministic offline fallback) supporting **Practical Guidance** and **Scientific Analysis** modes in English and Arabic.
   - Verified Gemini Cloud TTS (`Charon`, `Aoede`, `Sulafat` via `gemini-3.8-flash-lite-tts` with `gemini-3.1-flash-tts-preview` failover) sending minimal text-only transcripts with zero prompt bleed and context-aware mathematical symbol expansion (preventing ordinary `"In"` prepositions from expanding while preserving formulas such as `Ig = In / Ea`).
6. **Traceable Reports, Versioned PWA Shell & Cloud Security**:
   - Exports SHA-256 hash-stamped HTML, Markdown, JSON, and CSV reports embedding provenance and stale-telemetry warnings when applicable.
   - Hardened Linux Docker / Render deployment (`render.yaml`, `render.staging.yaml`) with `HttpOnly; Secure` session cookies, CSRF tokens, cross-session farm isolation, per-client rate limiting, `Cache-Control: no-store` on `/api/*`, and versioned `/static/app.js?v=...` / `/static/styles.css?v=...` shell revalidation (`no-cache, must-revalidate`).

---

## Quick Start (Local Development)

1. Optional: copy [`.env.example`](.env.example) to `.env` or `backend/.env` (gitignored) and add `OASISGUARD_GEMINI_API_KEY` for live Gemini Copilot/TTS. Without a key, the platform runs cleanly in deterministic offline mode.
2. Run the FastAPI PWA locally:
```powershell
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
- **Responsive PWA**: `http://127.0.0.1:8000/`
- **FastAPI OpenAPI Docs**: `http://127.0.0.1:8000/docs`

### Cloud Deployment (Linux / Render / Docker)
See [`DEPLOYMENT.md`](DEPLOYMENT.md) for deployment instructions using [`Dockerfile`](Dockerfile), [`render.yaml`](render.yaml), [`render.staging.yaml`](render.staging.yaml), or [`docker-compose.yml`](docker-compose.yml).

### Automated Quality Assurance Gate (**`222 / 222` on `9505f8c` + `7` Targeted Hotfix Tests on `2414738`**)
```powershell
python scripts/run_qa_audit.py
```
The full **`222 / 222` automated release gate** passed on commit `9505f8c` (**`184` Pytest unit/scientific/API/security/voice/VFS tests** plus **`38` cross-browser Playwright E2E/WCAG/performance/PWA/VFS tests** across Chromium, Firefox, and WebKit with `0` failures), followed by **`7` targeted verification tests** for production PWA cache-versioning and revalidation hotfix `2414738`. See [`TEST_REPORT.md`](TEST_REPORT.md) for the full checkpoint history (`102 → 214 → 216 → 219 → 222`) and measured matrices.

---

## Badr — Scientific Research, System Modeling & Empirical Verification (`v0.8.1`)

All peer-reviewed scientific verification (26 academic & institutional sources with verified DOIs/ISBNs), equation specifications (`EQ-01`–`EQ-12`), reproducible 300-DPI figures, typeset 15-page final `v0.8.1` research PDF, 11-page independent numerical verification PDF, live multi-device demo showcase, and the multi-agent execution plan are organized under [`badr/`](badr/):

| Deliverable | Path | Description |
| :--- | :--- | :--- |
| **Section Overview & Key Points** | [`badr/README.md`](badr/README.md) | Validated summary of `v0.8.1` scientific findings, rubric alignment, video & live-demo links, feature gallery, and build commands |
| **Scientific Research Dossier (Final PDF)** | [`badr/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf`](badr/docs/OasisGuard_AI_Scientific_Research_Dossier_Final.pdf) | Typeset 15-page `v0.8.1` scientific & verification report (`14.51%` vs. `21.42%` scenario reconciliation, FAO-29 Table 3 verification, `U01`–`U03` practical user feedback, `9505f8c` 222-test gate + `2414738` hotfix verification) |
| **Numerical Verification Report (PDF)** | [`badr/docs/OasisGuard_AI_Numerical_Verification_Report.pdf`](badr/docs/OasisGuard_AI_Numerical_Verification_Report.pdf) | 11-page independent numerical verification & test-gap assessment of displayed staging calculations, FAO-29 `40-30-20-10` salinity, Monte Carlo median interpretation, and telemetry flow conversions |
| **Scientific Research Dossier (MD)** | [`badr/docs/scientific_research.md`](badr/docs/scientific_research.md) | Full Markdown source (`EQ-01`–`EQ-12`, 26 verified citations, Phases A–D, Virtual Field Station, Cloud TTS/PWA hardening) |
| **Multi-Device Live Demo Showcase** | [`badr/docs/demo_screenshots/`](badr/docs/demo_screenshots/) | Phone · Tablet · Laptop hardware composite (`device_trio_showcase.png`) + 9 verified responsive & feature captures |
| **Figure 1 — Salinity Physics** | [`badr/docs/figures/fig1_salinity_physics.png`](badr/docs/figures/fig1_salinity_physics.png) | Exact FAO-29 5-point concentration factor (`LF = 0.15 → 1.59 vs. 1.6`), Maas–Hoffman tolerance curve, and HB-60 vs. SH95 `EC25` |
| **Figure 2 — Trade-Off Frontier** | [`badr/docs/figures/fig2_tradeoff_frontier.png`](badr/docs/figures/fig2_tradeoff_frontier.png) | Phase A monotone bisection target inversion (`S2_target`) and steady-state feasibility curves across `2.5–15.0 dS/m` groundwater |
| **Figure 3 — Uncertainty & Sensitivity** | [`badr/docs/figures/fig3_mc_uncertainty_and_sensitivity.png`](badr/docs/figures/fig3_mc_uncertainty_and_sensitivity.png) | Live Phase B Common-Random-Numbers Monte Carlo `p05–p95` `ECe_ss` envelope and Phase C counterfactual sensitivity ranking |
| **Figure 4 — 2025 Liwa Simulation** | [`badr/docs/figures/fig4_liwa_2025_historical_simulation.png`](badr/docs/figures/fig4_liwa_2025_historical_simulation.png) | Live Phase D 365-day simulation on 2025 Liwa ERA5 weather comparing both `ECw = 2.5 dS/m` (`-14.51%`) and `ECw = 1.2 dS/m` (`-21.42%`) |
| **Multi-Agent Master Plan (v3.0.1)** | [`badr/spec/agent/plan.md`](badr/spec/agent/plan.md) | Foundational architecture, guardrails (`G1`–`G7`), Pydantic contracts, and TDD golden benchmarks |
| **Reproducible Build Scripts** | [`badr/scripts/generate_research_figures.py`](badr/scripts/generate_research_figures.py) · [`badr/scripts/build_research_pdf.py`](badr/scripts/build_research_pdf.py) · [`badr/scripts/build_device_showcase.py`](badr/scripts/build_device_showcase.py) | Deterministic Matplotlib figure generator, offline WeasyPrint PDF compiler, and Pillow multi-device mockup builder |

![2025 Liwa ERA5 Multi-Policy Historical Simulation](badr/docs/figures/fig4_liwa_2025_historical_simulation.png)

---

## Repository Structure

```text
Oasisguard_AI/
├── README.md                                               # Unified submission overview, rubric evidence, video/live links & device showcase
├── backend/                                                # FastAPI + SQLite backend, Responsive PWA, Copilot, TTS, Virtual Field Station & API tests
├── src/oasisguard/                                         # Deterministic FAO-56/29 engine, Monte Carlo, historical sim, voice expansion, i18n & reports
├── config/thresholds.yaml                                  # Cited agronomic parameter & threshold registry
├── data/                                                   # Bundled offline weather cache & 2025 Liwa ERA5 historical weather archive
├── tests/                                                  # Core scientific, frontier, voice/TTS, Virtual Field Station & 3-browser Playwright E2E suites
├── scripts/                                                # QA audit runner, staging smoke suite, cloud startup & TTS verification scripts
├── Dockerfile · docker-compose.yml · render.yaml           # Production & isolated staging container/Render blueprints
├── SCIENTIFIC_VALIDATION.md · TEST_REPORT.md               # Scientific validation report & versioned QA checkpoint report (222/222 + 7 hotfix)
├── DEPLOYMENT.md · DEMO_GUIDE.md · CHANGELOG.md            # Deployment, demo workflow & full release history through v0.8.1
├── docs/                                                   # Demo transcript/SRT/thumbnail/verification, usability evidence (U01–U03) & hardware architecture
└── badr/                                                   # Scientific research dossier (15-page Final PDF/MD), numerical verification PDF, 4 figures & plan
```

---

## Scientific Integrity & Attribution Notes

- **Decision Aid, Not Prescription**: Example parameters and screening equations (`FAO-29` / `FAO-56`) are decision-support estimates, never autonomous agronomic prescriptions or claims of verified field water savings.
- **Usability & Practical User Feedback vs. Formal Agronomic Validation**: Qualitative feedback from three external reviewers ([`docs/usability_results_template.md`](docs/usability_results_template.md): `U01` and `U02` from engineering backgrounds whose UI clarity improvements were implemented, plus `U03` providing **practical user feedback** from farming experience—explicitly **not** formal agronomic validation, with future suggestions recorded for the roadmap and no implementation claimed) informs usability and roadmap priorities; formal empirical agronomic field validation and physical sensor deployment remain planned future work.
- **Data Licensing**: Weather integration uses Open-Meteo Forecast / ERA5 Reanalysis APIs (`et0_fao_evapotranspiration`, **CC BY 4.0** attribution).
