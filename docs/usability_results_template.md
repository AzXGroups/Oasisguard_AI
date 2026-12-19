# OasisGuard AI — Genuine External Usability Testing Results

> **Status**: **5 genuine external qualitative usability sessions recorded (`U01`, `U02`, `U03`, `U04`, `U05`).**  
> **Integrity Notice**: Recorded strictly as received from real external participants. Numerical ratings and task completion times were **not collected** in these qualitative sessions and are explicitly marked *Not collected* (never fabricated).  
> **Scope Boundary**: These qualitative reviews provide evidence of usability, accessibility, and improvement opportunities — they do **not** constitute scientific field validation or evidence of measured water savings.

---

## 1. Participant Summary

| Participant ID | Date | Background | Feedback Channel | Numerical Ratings / Task Times | Summary of Genuine Feedback |
| :--- | :---: | :--- | :--- | :---: | :--- |
| `U01` | 2026-12-15 | Environmental engineer | Verbal (Google Meet) | *Not collected (qualitative only)* | Improve the UI/UX and simplify the platform so farmers with limited technical knowledge can understand and use it more easily. |
| `U02` | 2026-12-15 | Engineering student | Written feedback | *Not collected (qualitative only)* | *"The project is strong, but a few improvements would make it clearer and easier to use. Please explain the difference between the daily water-need figures, clarify why the system recommends consulting an agricultural specialist even when salinity risk is low, and define technical terms such as 'baseline irrigation' in simple language. Some explanations could also be shortened or organized into bullet points, and the sample weather data should be presented more clearly."* |
| `U03` | 2026-12-18 | External user with practical farming experience *(specific role and experience to be confirmed)* | Qualitative review of working application | *Not collected (qualitative only)* | Found the bilingual interface visually appealing and irrigation figures generally understandable (initial per-palm vs. whole-farm confusion resolved by the app's existing explanation feature). Appreciated soil/drip checks before reducing water, voice-assisted guidance (especially for older farmers), and AI Assistant clarification. Questioned whether synthetic demo volumes reflect real summer/saline-groundwater conditions, reinforcing the need for site-specific field calibration. Suggested future enhancements (recorded below; **not claimed as implemented**). |
| `U04` | 2026-12-19 | External tester *(anonymous)* | Qualitative usability review | *Not collected (qualitative only)* | Noted uncertainty during loading/calculation stages without stage-specific progress text, and requested clearer field-level input validation highlighting invalid fields beside the input, distinguishing impossible values from unusual-but-valid values, and retaining entered values on error. |
| `U05` | 2026-12-19 | External tester *(anonymous)* | Qualitative usability review | *Not collected (qualitative only)* | Found separate Listen / Pause / Stop audio buttons redundant and confusing; requested a single state-aware playback button (`Listen to today's summary` → `Preparing audio…` → `Stop audio` → idle) across Home, AI Assistant, and voice previews in English and Arabic. |

---

## 2. Prioritized Findings & Implemented Phase A Improvements (`U01`, `U02` — EN & AR)

| Priority | Participant | Genuine Feedback Item | Implemented Resolution (English & Arabic) | Status |
| :---: | :---: | :--- | :--- | :---: |
| 1 | `U01`, `U02` | Simplify UI/UX and shorten/organize explanations into bullet points | Converted Farm Dashboard guidance and salinity explanations into concise bullet points (`en.json`, `ar.json`, `app.py`, `app.js`). | ✅ Implemented |
| 2 | `U02` | Explain difference between daily water-need figures | Added bilingual **"Why do the daily water numbers differ?"** guide comparing Crop Water Need, Current Watering / Baseline Irrigation, and Salt-Safe Alternative (`app.py`, `app.js`, `en.json`, `ar.json`). | ✅ Implemented |
| 3 | `U02` | Clarify why specialist review is requested even when salinity risk is low | Added automatic bilingual callout **"Why is specialist review still requested when salinity risk looks low?"** whenever modeled baseline salinity is `low` and `recommendation_status == "feasible_requires_review"`. | ✅ Implemented |
| 4 | `U02` | Define technical terms such as "baseline irrigation" in simple language | Added bilingual **"Simple Terms Guide"** on Farm Dashboard Home defining Baseline Irrigation, Crop Water Need, Leaching (Salt-Rinsing Water), and Water Salt (`ECw`) vs. Soil Salt (`ECe`). | ✅ Implemented |
| 5 | `U02` | Present sample weather data more clearly | Added `format_weather_display_rows()` (`ui_helpers.py`) and clear weather provenance/age labeling in the PWA (`#weather-note`) distinguishing Sample/Manual vs. Live Open-Meteo CC BY 4.0. | ✅ Implemented |

---

## 3. `U03` — External Usability Review: Reviewer with Practical Farming Experience

- **Date**: 18 December 2026
- **Reviewer**: External user with practical farming experience; specific role and experience to be confirmed.
- **Method**: Qualitative review of the working OasisGuard AI application.
- **Observed Strengths**:
  - Found the bilingual interface visually appealing and the irrigation figures generally understandable.
  - Initial confusion about the difference between per-palm and whole-farm water requirements was resolved using the application's existing explanation feature.
  - Appreciated that OasisGuard recommends checking soil conditions and drip irrigation performance before reducing water application.
  - Identified voice-assisted guidance as particularly valuable for older farmers, with the AI Assistant providing helpful additional clarification.
- **Critical Reality Check on Synthetic Demo Figures**:
  - Questioned whether synthetic demonstration irrigation volumes accurately reflect real agricultural conditions, particularly during summer and when using saline groundwater.
  - This directly reinforces OasisGuard AI's scientific honesty boundary and the requirement for site-specific farm measurements and agricultural field calibration before operational deployment.
- **Suggested Future Improvements (Recorded for Roadmap — NOT Claimed as Implemented)**:
  1. Simplified seasonal controls
  2. Water and electricity cost estimates
  3. SMS notifications
  4. Multi-plot management
  5. Easier simulation onboarding
  6. Affordable physical sensor integration
- **Outcome**: Provides qualitative evidence of usability, accessibility, potential agricultural relevance, and opportunities for improvement. It does **not** constitute scientific field validation or evidence of measured water savings.
- **Status**: **Feedback recorded for future development. No implementation of the newly suggested features is claimed.**

---

## 4. `U04` — External Usability Review: Loading Clarity & Input Validation Refinement

- **Date**: 19 December 2026
- **Reviewer**: Anonymous external tester (identity omitted).
- **Method**: Qualitative usability review of the working OasisGuard AI application.
- **Genuine Observations**:
  1. Generic loading text made it unclear whether the app was connecting, validating inputs, calculating water demand, or preparing guidance.
  2. Farm input validation needed clearer inline field highlighting and error messages beside the affected inputs, distinction between impossible values and unusual-but-valid values, and retention of entered values when validation fails.
- **Implemented Changes (`v0.8.3` development branch — EN & AR RTL, Desktop & Mobile)**:
  - **Sequential Actual-Stage Loading Indicators (`backend/app/static/app.js`, `styles.css`, `index.html`)**: Replaced static loading text with real-time stage updates (`Connecting to OasisGuard…` → `Validating farm inputs…` → `Calculating water requirements…` → `Preparing irrigation guidance…`, plus Arabic equivalents) reflecting only the active processing stage with zero artificial delays or fake progress bars.
  - **Two-Tier Field Validation (`backend/app/static/app.js`, `styles.css`)**: Added inline field highlighting (`.field-invalid` / `.field-warning`), `aria-invalid`, `aria-describedby` messages directly beside affected inputs, and a form summary banner distinguishing impossible values (blocked with entered values retained) from unusual-but-valid values (amber warning allowing calculation). Preserved `step="any"` decimal inputs (`ET₀=3.77`, custom irrigation), scientific bounds, and Android PWA scrolling.
- **Verification**: Covered by targeted Playwright regression tests (`tests/e2e/test_v083_usability_refinement.py`) and the full QA release gate (`scripts/run_qa_audit.py`) across English/Arabic RTL, desktop, and mobile emulation.
- **Scope Boundary**: This review provides qualitative usability evidence only; it does **not** constitute scientific field validation or evidence of measured field water savings.

---

## 5. `U05` — External Usability Review: Single State-Aware Audio Playback Control

- **Date**: 19 December 2026
- **Reviewer**: Anonymous external tester (identity omitted).
- **Method**: Qualitative usability review of voice playback controls on Home and AI Assistant.
- **Genuine Observation**: Having separate Listen, Pause, and Stop buttons felt cluttered and made it unclear whether audio was still preparing, actively playing, or finished.
- **Implemented Changes (`v0.8.3` development branch — EN & AR RTL, Home, AI Assistant, Voice Previews)**:
  - Replaced separate Listen / Pause / Stop buttons with **one state-aware playback button** per surface (`#btn-home-speak`, `#btn-home-voice-preview`, `#btn-chat-voice-preview`, `[data-speak-msg]`):
    - **Idle:** `Listen to today's summary` / `Preview voice` / `Listen` (Arabic: `استمع لملخص اليوم` / `معاينة الصوت` / `استمع`)
    - **Loading:** `Preparing audio…` (Arabic: `جارٍ تجهيز الصوت…`)
    - **Playing:** `Stop audio` (Arabic: `إيقاف الصوت`)
    - **Finished or Stopped:** Automatically returns to **Idle** (both on manual stop click and on `audio.onended` / `SpeechSynthesisUtterance.onend`).
  - Preserved `Charon` voice selection, server/client TTS caching, browser speech fallback with strict Arabic non-English blocking, and rapid language-switch abort safety (`stopSpeaking()`).
- **Verification**: Covered by `tests/e2e/test_v083_usability_refinement.py` and `tests/e2e/test_phase8_voice_natural.py`.
- **Scope Boundary**: Qualitative usability evidence only; does **not** constitute scientific field validation.
