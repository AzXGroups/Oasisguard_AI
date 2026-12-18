# OasisGuard AI — Usability Testing Documentation Template

> **Integrity & Honesty Policy**: This file is a **blank, reusable template** for conducting and recording future external usability sessions. **Never fabricate participant identities, quotes, completion times, or System Usability Scale (SUS) scores.** Store any personally identifiable consent forms or raw notes strictly outside version control (e.g., `data/private/`, gitignored).
>
> **Scope Boundary**: Usability sessions measure **interface clarity, comprehension, navigation, and accessibility** — they are **not** scientific field validation of agronomic water savings, soil salinity dynamics, or hardware sensor calibration.
>
> **Previously Recorded Genuine Qualitative Sessions**: See [`docs/usability_results_template.md`](usability_results_template.md) for the three genuine qualitative external reviews (`U01`, `U02`, `U03`) collected to date, the UI improvements implemented from `U01`/`U02`, and the future-development roadmap notes recorded from `U03`.

---

## 1. Session Metadata

| Field | Value *(fill during real session — leave blank if not collected)* |
| :--- | :--- |
| **Session / Participant ID** | `U0X` *(anonymized code only — never real name or phone)* |
| **Date (YYYY-MM-DD)** | |
| **Facilitator** | |
| **App Release / Commit** | `v0.8.1` / `<git-commit>` |
| **Environment Tested** | `[ ] Production HTTPS` · `[ ] Staging HTTPS` · `[ ] Local` |
| **Device & Browser** | *(e.g., iPhone 15 Safari / Android Chrome / Desktop Edge)* |
| **Language Tested** | `[ ] English (LTR)` · `[ ] Arabic (RTL)` · `[ ] Both` |
| **Participant Background** | *(e.g., Date palm grower / Agricultural engineer / Environmental specialist)* |
| **Informed Consent Obtained** | `[ ] Yes` · `[ ] No (do not record session)` |

---

## 2. Structured Core Tasks

Mark completion status honestly (`Completed independently` / `Completed with hint` / `Not completed` / `Not attempted`). Leave timing blank (`Not collected`) if a stopwatch was not used.

| Task # | Task Description | Outcome | Time (s) | Observed Friction / Verbatim Notes |
| :---: | :--- | :--- | :---: | :--- |
| **T1** | Open Home under **Normal Conditions** and state the estimated daily palm water need, current irrigation volume, and modeled salinity status. | | | |
| **T2** | Explain in your own words why **Crop Water Need** and **Current Irrigation** differ, and why specialist review is requested before reducing water. | | | |
| **T3** | Open **My Farm**, change `ET₀` or `ECw`, submit the form, and confirm that the dashboard recalculates cleanly. | | | |
| **T4** | Open **Simulation**, inspect the **Virtual Field Station**, trigger **Sensor Failure**, and describe what the app communicates about outdated telemetry. | | | |
| **T5** | Switch between **English** and **Arabic (RTL)** (and optionally test **Listen / Voice Preview** or **AI Assistant**) and report any confusing terms or layout issues. | | | |

---

## 3. Scientific & Safety Comprehension Check

| Question | Participant Understanding *(Accurate / Partial / Misunderstood / Not asked)* | Notes |
| :--- | :--- | :--- |
| Did the participant understand that modeled outputs are advisory screening estimates rather than confirmed field savings? | | |
| Did the participant understand that the Virtual Field Station is a simulated prototype rather than live connected farm hardware? | | |
| Did the participant understand that bulk soil EC is not equivalent to laboratory saturated-paste `ECe` without calibration? | | |
| Did the participant understand why irrigation guidance is withheld during stale/invalid sensor telemetry? | | |

---

## 4. Qualitative Feedback & Improvement Log

- **What worked clearly and felt most helpful?**
  - *(Record verbatim or concise factual summary)*
- **What terminology, chart, or workflow felt confusing or overly technical?**
  - *(Record verbatim or concise factual summary)*
- **Accessibility / Mobile / Arabic RTL observations (font size, tap targets, voice clarity, RTL alignment):**
  - *(Record observed issues)*

### Actionable Follow-Up Mapping

| Priority | Observed Issue | Planned UI / Copy / Accessibility Improvement | Linked Commit / Status |
| :---: | :--- | :--- | :--- |
| | | | |

---

## 5. Optional System Usability Scale (SUS — Brooke, 1996)

*Only complete if the participant actually filled out the 10-item 1–5 Likert scale (`1 = Strongly disagree`, `5 = Strongly agree`). Otherwise write `Not collected`.*

| Item # | Statement | Rating (1–5) |
| :---: | :--- | :---: |
| 1 | I think that I would like to use this system frequently. | |
| 2 | I found the system unnecessarily complex. | |
| 3 | I thought the system was easy to use. | |
| 4 | I think that I would need technical support to be able to use this system. | |
| 5 | I found the various functions in this system were well integrated. | |
| 6 | I thought there was too much inconsistency in this system. | |
| 7 | I would imagine that most people would learn to use this system very quickly. | |
| 8 | I found the system very cumbersome to use. | |
| 9 | I felt very confident using the system. | |
| 10 | I needed to learn a lot of things before I could get going with this system. | |
| — | **Calculated SUS Score (`0–100`)** | *Not collected* |
