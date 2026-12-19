# OasisGuard AI — Anonymous External User Survey Results (19 December 2026)

> **Release Scope Notice**: This is a **documentation-only** evidence record. The frozen OasisGuard AI **`v0.8.4`** software release remains unchanged at runtime commit **`b275c26`** (tag `v0.8.4`).  
> **Companion Independent Validation Report**: See **[`docs/external_user_evidence_and_independent_validation.md`](external_user_evidence_and_independent_validation.md)** for the full 19 December 2026 independent live production browser validation (distinct from the previously recorded `234 / 234` automated QA release gate on `b275c26`).  
> **Privacy Notice**: All findings below are reported in aggregated, anonymized form only. No personal information (PII) or unnecessary respondent-level records are published.  
> **Evidence Boundary**: This survey is a small convenience sample of self-reported usability feedback. It is **not** representative population research, **not** scientific field validation, and **not** proof of measured water savings.

---

## 1. Survey Methodology & Data Screening

- **Collection Date**: 19 December 2026
- **Collection Instrument**: Anonymous external Google Forms questionnaire
- **Total Submissions Received**: **9**
- **Self-Declared Eligibility & Consent**: All 9 respondents self-declared that they were adults, outside Team AzX, personally used the OasisGuard AI prototype, and consented to anonymized feedback sharing.
- **Screening & Exclusions**:
  - **1 submission excluded**: Described unrelated AI photograph editing and did not pertain to OasisGuard AI.
  - **8 relevant submissions retained**: Consisting of **7 self-reported first-time respondents** and **1 returning respondent**.
- **Deduplication & Evidence Hygiene**:
  - **No double-counting**: Returning survey respondents are **not** double-counted alongside the earlier qualitative usability records (`U01`–`U05` in [`docs/usability_results_template.md`](usability_results_template.md)). The anonymous survey is reported as a separate evidence stream.
  - **Vague follow-up caveat**: One retained follow-up submission provided vague task evidence and is **not** treated as a verified detailed usability session.

---

## 2. Quantitative Findings (`n = 8` Retained Relevant Responses)

### Ease-of-Use Ratings (1–5 Scale)

| Metric | Result |
| :--- | :--- |
| **Mean Ease-of-Use Rating** | **4.75 / 5** |
| **Rated 5 / 5** | **7 / 8** (`87.5%`) |
| **Rated 3 / 5** | **1 / 8** (`12.5%`) |
| **Rated 1, 2, or 4 / 5** | **0 / 8** (`0.0%`) |

### Self-Reported Participant Backgrounds (`n = 8`)

| Background Category | Count | Share (`n = 8`) |
| :--- | :---: | :---: |
| **Adult students** | **5** | `62.5%` |
| **Agriculture / environment / engineering professionals** | **2** | `25.0%` |
| **Person with practical farming experience** | **1** | `12.5%` |

### Self-Reported Features Tested (`n = 8`, Multi-Select)

| Feature / Area Tested | Respondents Reporting Use | Share (`n = 8`) |
| :--- | :---: | :---: |
| **My Farm custom inputs** | **7 / 8** | `87.5%` |
| **Simulation / Virtual Field Station** | **7 / 8** | `87.5%` |
| **AI Assistant** | **7 / 8** | `87.5%` |
| **Home dashboard** | **6 / 8** | `75.0%` |
| **Analytics or report download** | **4 / 8** | `50.0%` |
| **Arabic language or voice playback** | **3 / 8** | `37.5%` |

---

## 3. Qualitative Findings

### Aspects Respondents Valued
Respondents highlighted the following strengths of the working prototype:
- **Visual irrigation comparison** (comparing baseline irrigation against modeled alternatives).
- **Consolidated farm dashboard** bringing key water and salinity indicators together.
- **Adjustable simulation inputs** for exploring farm conditions and scenarios.
- **Educational explanations of drip irrigation** and water–salinity concepts.
- **Water-saving recommendations** paired with contextual guidance.

### Requested Improvements (Logged for Future Work)
Respondents identified the following opportunities for future refinement:
- **Real-time data** integration (connecting beyond manual inputs and simulated telemetry).
- **Additional visual polish** across the interface.
- **Better organization** of dashboard/page information.
- **Clearer feedback when applying changed farm inputs** so updates are immediately unmistakable.

---

## 4. User-Reported Calculation Concern & Independent Live Retest

> **Status: Potential Usability Concern Requiring Further Investigation — Not Reproduced in Controlled Live Retest (Not a Confirmed Bug; No Fix Claimed)**

- **Original Reported Observation (Preserved)**: One professional respondent specifically reported that **irrigation calculations appeared unchanged after editing farm inputs**.
- **Independent Controlled Live Browser Retest (`19 December 2026`, Production `v0.8.4`)**: ChatGPT independently retested this workflow on live production `v0.8.4` (`https://oasisguard-ai-demo.onrender.com/app`) using normal UI controls (full log in **[`docs/external_user_evidence_and_independent_validation.md`](external_user_evidence_and_independent_validation.md)**). After editing inputs and explicitly clicking **Update live calculations**:
  - `ET₀` changed from `6` to `3 mm/day`.
  - Baseline irrigation changed from `8,000` to `6,000 L/day`.
  - Crop water demand updated from `127` to `64 L/palm/day`.
  - Modeled alternative updated from `7,462` to `3,731 L/day`.
  - Updated values propagated correctly across **Home**, **Simulation**, **Advanced Analytics**, and the **clipboard report**.
- **Distinction from Automated QA**: This was a targeted independent live production acceptance check, **separate from and not a rerun of** the previously recorded `234 / 234` automated QA release gate (`191` Pytest + `43` Playwright E2E) run on `b275c26`.
- **Current Disposition**:
  - The reported calculation defect was **not reproduced** after explicitly clicking **Update live calculations**.
  - However, this does not establish that every possible occurrence is resolved. The original user feedback is preserved and classified as a **potential usability concern (update-feedback / discoverability) requiring further investigation** — **not a confirmed calculation bug and not a completed fix**.
  - No runtime change was made in the frozen `v0.8.4` (`b275c26`) release, and user error is not assumed.

---

## 5. Evidence Limitations & Scope Boundaries

1. **Convenience Sample**: With `8` retained relevant responses (`9` submitted), this is a small, non-random convenience sample of self-reported usability impressions rather than representative population research.
2. **Anonymous Self-Reporting**: Because the Google Form was anonymous, responses cannot independently verify participant identity, professional credentials, or respondent uniqueness across submissions or across prior qualitative sessions (`U01`–`U05`).
3. **Varying Depth of Evidence**: One retained follow-up response contained vague task evidence and is explicitly excluded from being counted as a verified detailed usability session.
4. **Not Agronomic or Field Validation**: Usability ratings and qualitative impressions reflect interface clarity and perceived usefulness only. They do **not** constitute scientific field validation, physical sensor calibration, or proof of empirically measured farm water savings.

---

## Related Evidence Documents

- **Independent Live Validation & External User Evidence Report (19 Dec)**: **[`docs/external_user_evidence_and_independent_validation.md`](external_user_evidence_and_independent_validation.md)**
- **Qualitative Usability Sessions (`U01`–`U05`)**: [`docs/usability_results_template.md`](usability_results_template.md)
- **Blank Usability Testing Protocol**: [`docs/USABILITY_TESTING_TEMPLATE.md`](USABILITY_TESTING_TEMPLATE.md)
- **Official Judges' Guide & Rubric Map**: [`JUDGES.md`](../JUDGES.md)
- **Project Overview**: [`README.md`](../README.md)
