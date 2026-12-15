# OasisGuard AI — Genuine External Usability Testing Results (Tatweer Milestone 3)

> **Status**: **2 genuine external qualitative usability sessions recorded (`U01`, `U02`).**  
> **Integrity Notice**: Recorded strictly as received from real external participants. Numerical ratings and task completion times were **not collected** in these qualitative sessions and are explicitly marked *Not collected* (never fabricated).

---

## 1. Participant Summary

| Participant ID | Background | Feedback Channel | Numerical Ratings / Task Times | Summary of Genuine Feedback |
| :--- | :--- | :--- | :---: | :--- |
| `U01` | Environmental engineer | Verbal (Google Meet) | *Not collected (qualitative only)* | Improve the UI/UX and simplify the platform so farmers with limited technical knowledge can understand and use it more easily. |
| `U02` | Engineering student | Written feedback | *Not collected (qualitative only)* | *"The project is strong, but a few improvements would make it clearer and easier to use. Please explain the difference between the daily water-need figures, clarify why the system recommends consulting an agricultural specialist even when salinity risk is low, and define technical terms such as 'baseline irrigation' in simple language. Some explanations could also be shortened or organized into bullet points, and the sample weather data should be presented more clearly."* |

---

## 2. Prioritized Findings & Implemented Phase A Improvements (EN & AR)

| Priority | Participant | Genuine Feedback Item | Implemented Resolution (English & Arabic) | Status |
| :---: | :---: | :--- | :--- | :---: |
| 1 | `U01`, `U02` | Simplify UI/UX and shorten/organize explanations into bullet points | Converted Farm Dashboard guidance and salinity explanations into concise bullet points (`en.json`, `ar.json`, `app.py`). | ✅ Implemented |
| 2 | `U02` | Explain difference between daily water-need figures | Added bilingual **"Why do the daily water numbers differ?"** guide comparing Crop Water Need, Current Watering / Baseline Irrigation, and Salt-Safe Alternative (`app.py`, `en.json`, `ar.json`). | ✅ Implemented |
| 3 | `U02` | Clarify why specialist review is requested even when salinity risk is low | Added automatic bilingual callout **"Why is specialist review still requested when salinity risk looks low?"** whenever modeled baseline salinity is `low` and `recommendation_status == "feasible_requires_review"`. | ✅ Implemented |
| 4 | `U02` | Define technical terms such as "baseline irrigation" in simple language | Added bilingual **"Simple Terms Guide"** on Farm Dashboard Home defining Baseline Irrigation, Crop Water Need, Leaching (Salt-Rinsing Water), and Water Salt (`ECw`) vs. Soil Salt (`ECe`). | ✅ Implemented |
| 5 | `U02` | Present sample weather data more clearly | Added `format_weather_display_rows()` (`ui_helpers.py`) rendering clean localized Weather Snapshot tables (distinguishing Sample/Manual vs. Live Open-Meteo CC BY 4.0) instead of raw snake_case columns. | ✅ Implemented |
