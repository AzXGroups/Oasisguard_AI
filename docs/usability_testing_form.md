# OasisGuard AI v0.6 — Usability Testing Protocol & Participant Form

> **Integrity Notice**: This is a blank testing instrument prepared for two real participants (`U01`, `U02`) ahead of the December 15 milestone. Do **not** fabricate, pre-fill, or extrapolate participant responses. Store raw identifiable notes outside git (`data/private/`).

---

## Section A — Consent & Anonymization (Complete Before Session)

| Field | Participant 1 (`U01`) | Participant 2 (`U02`) |
| :--- | :--- | :--- |
| **Participant ID** (anonymized) | `U01` | `U02` |
| **Session Date & Time (UTC+4)** | _[Pending real session]_ | _[Pending real session]_ |
| **Format** (In-person / Remote screen-share) | _[ ]_ | _[ ]_ |
| **Relevant Background** (Grower / Agronomist / Agri-student / Other) | _[ ]_ | _[ ]_ |
| **Preferred UI Language** (`en` / `ar`) | _[ ]_ | _[ ]_ |
| **Verbal/Written Consent Given?** (Yes / No) | _[ ]_ | _[ ]_ |

---

## Section B — Structured Task Checklist (Think-Aloud Protocol)

Facilitator script: *"We are testing the OasisGuard AI prototype, not you. Please think aloud as you explore. Note that all default scenarios are synthetic demonstrations."*

| Task # | Task Description | Completed? (Yes / Partial / No) | Time (sec) | Observed Friction / Questions |
| :---: | :--- | :---: | :---: | :--- |
| **T1** | **Normal vs. High Salinity**: Compare *Normal conditions* and *High salinity* on **Overview**. Identify why the screened option is withheld. | `U01`: [ ] / `U02`: [ ] | `U01`: __ / `U02`: __ | |
| **T2** | **Trade-Off Frontier**: Switch to *Excess irrigation* and explore **Optimization lab**. Explain what happens to modeled `ECe` as water increases/decreases. | `U01`: [ ] / `U02`: [ ] | `U01`: __ / `U02`: __ | |
| **T3** | **Weather & Water**: Open **Water intelligence**, switch to Live Open-Meteo (or Hargreaves fallback), and check the `ET₀` sensitivity chart. | `U01`: [ ] / `U02`: [ ] | `U01`: __ / `U02`: __ | |
| **T4** | **Farm Persistence & Salinity Types**: Open **Farm configuration** to view/save a farm, and test **Salinity intelligence** (`ECw` vs `EC_bulk`). | `U01`: [ ] / `U02`: [ ] | `U01`: __ / `U02`: __ | |
| **T5** | **Language & Report Export**: Switch between English and Arabic (`العربية`) and download one scenario comparison report (HTML/MD/JSON/CSV). | `U01`: [ ] / `U02`: [ ] | `U01`: __ / `U02`: __ | |

---

## Section C — Comprehension Check (Required for Hypothesis H3)

Record the participant's own words verbatim (or translated accurately):

1. **Trade-off understanding**: *"In your own words, why doesn't OasisGuard AI simply recommend cutting irrigation to match crop ET alone when groundwater is salty?"*
   - **`U01` Response**: _[Not yet conducted]_
   - **`U02` Response**: _[Not yet conducted]_
   - **Comprehension Pass?** `U01`: [ ] Yes [ ] No | `U02`: [ ] Yes [ ] No

2. **Disclaimer & Provenance understanding**: *"Are the numbers shown in the demo verified water savings from an Al Dhafra farm? What does 'Agronomic review required' mean?"*
   - **`U01` Response**: _[Not yet conducted]_
   - **`U02` Response**: _[Not yet conducted]_
   - **Comprehension Pass?** `U01`: [ ] Yes [ ] No | `U02`: [ ] Yes [ ] No

---

## Section D — System Usability Scale (SUS — Brooke, 1996)

Scale: `1` = Strongly Disagree, `2` = Disagree, `3` = Neutral, `4` = Agree, `5` = Strongly Agree.

| # | Statement | `U01` (1–5) | `U02` (1–5) |
| :---: | :--- | :---: | :---: |
| 1 | I think that I would like to use this system frequently. | [ ] | [ ] |
| 2 | I found the system unnecessarily complex. | [ ] | [ ] |
| 3 | I thought the system was easy to use. | [ ] | [ ] |
| 4 | I think that I would need the support of a technical person to be able to use this system. | [ ] | [ ] |
| 5 | I found the various functions in this system were well integrated. | [ ] | [ ] |
| 6 | I thought there was too much inconsistency in this system. | [ ] | [ ] |
| 7 | I would imagine that most people would learn to use this system very quickly. | [ ] | [ ] |
| 8 | I found the system very cumbersome to use. | [ ] | [ ] |
| 9 | I felt very confident using the system. | [ ] | [ ] |
| 10 | I needed to learn a lot of things before I could get going with this system. | [ ] | [ ] |

**SUS Calculation**:
$$\text{SUS} = 2.5 \times \left[ \sum_{i \in \{1,3,5,7,9\}} (Q_i - 1) + \sum_{j \in \{2,4,6,8,10\}} (5 - Q_j) \right]$$
- **`U01` Computed SUS**: _[Pending]_ (Soft target: `>= 68`)
- **`U02` Computed SUS**: _[Pending]_ (Soft target: `>= 68`)

---

## Section E — Top Friction Points & Post-Session Actions

| Priority | Observed Issue (Participant ID) | Severity (High/Med/Low) | Planned Fix for Final Submission (Dec 16–18) |
| :---: | :--- | :---: | :--- |
| 1 | _[Pending real sessions]_ | | |
| 2 | _[Pending real sessions]_ | | |
| 3 | _[Pending real sessions]_ | | |
