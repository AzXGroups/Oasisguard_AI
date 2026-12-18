# OasisGuard AI — Genuine External Usability Testing Results

> **Status**: **3 genuine external qualitative usability sessions recorded (`U01`, `U02`, `U03`).**  
> **Integrity Notice**: Recorded strictly as received from real external participants. Numerical ratings and task completion times were **not collected** in these qualitative sessions and are explicitly marked *Not collected* (never fabricated).  
> **Scope Boundary**: These qualitative reviews provide evidence of usability, accessibility, and improvement opportunities — they do **not** constitute scientific field validation or evidence of measured water savings.

---

## 1. Participant Summary

| Participant ID | Date | Background | Feedback Channel | Numerical Ratings / Task Times | Summary of Genuine Feedback |
| :--- | :---: | :--- | :--- | :---: | :--- |
| `U01` | 2026-12-15 | Environmental engineer | Verbal (Google Meet) | *Not collected (qualitative only)* | Improve the UI/UX and simplify the platform so farmers with limited technical knowledge can understand and use it more easily. |
| `U02` | 2026-12-15 | Engineering student | Written feedback | *Not collected (qualitative only)* | *"The project is strong, but a few improvements would make it clearer and easier to use. Please explain the difference between the daily water-need figures, clarify why the system recommends consulting an agricultural specialist even when salinity risk is low, and define technical terms such as 'baseline irrigation' in simple language. Some explanations could also be shortened or organized into bullet points, and the sample weather data should be presented more clearly."* |
| `U03` | 2026-12-18 | External user with practical farming experience *(specific role and experience to be confirmed)* | Qualitative review of working application | *Not collected (qualitative only)* | Found the bilingual interface visually appealing and irrigation figures generally understandable (initial per-palm vs. whole-farm confusion resolved by the app's existing explanation feature). Appreciated soil/drip checks before reducing water, voice-assisted guidance (especially for older farmers), and AI Assistant clarification. Questioned whether synthetic demo volumes reflect real summer/saline-groundwater conditions, reinforcing the need for site-specific field calibration. Suggested future enhancements (recorded below; **not claimed as implemented**). |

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
