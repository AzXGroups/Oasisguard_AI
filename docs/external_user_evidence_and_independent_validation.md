# OasisGuard AI — External User Evidence and Independent Validation

**Team:** AzX | **Track:** Environment | **Date:** 19 December 2026 (UAE)

**Software release:** v0.8.4 — `b275c26` (release commit reported by the team's freeze verification; live UI displayed v0.8.4).

**MVP:** https://oasisguard-ai-demo.onrender.com/app  
**Repository:** https://github.com/AzXGroups/Oasisguard_AI

## 1. Executive summary

Nine anonymous Google Forms submissions were received. Eight relevant responses were retained for analysis, with a mean ease-of-use rating of 4.75/5. Seven of eight rated ease of use 5/5. One unrelated image-editing response was excluded. Seven retained responses self-identified as first-time feedback; one was a follow-up. The primary reported calculation concern was investigated through a controlled live browser test: after explicitly applying changed inputs, calculations updated correctly across core views. This does not establish that every possible occurrence of the reported issue has been resolved. No runtime fix was made.

## 2. Survey methodology and integrity

- Source: team-provided Google Forms CSV export, containing 9 submissions dated 19 December 2026, 21:02–22:39 as recorded in the export (timezone not independently verified).
- All nine selected the eligibility statement that they were adults, outside Team AzX, had personally used the prototype and consented to sharing anonymized feedback.
- One response described photo editing unrelated to OasisGuard. Excluded from all retained-response statistics.
- One retained follow-up response offered vague task evidence. Its rating and selected feature are included, but it is not counted as a detailed verified testing session.
- Responses are self-reported. Anonymous records cannot independently establish identity, uniqueness or role credentials. Returning respondents must not be added to the earlier U01–U05 records as new individuals.
- No personal identifiers, exact individual timestamps or raw survey records are reproduced here. This is a small convenience sample, not representative market research or field validation.

## 3. Survey findings

| Metric | Result |
|---|---:|
| Raw submissions | 9 |
| Excluded unrelated response | 1 |
| Retained relevant responses | 8 |
| Self-reported first-time feedback | 7 |
| Relevant follow-up | 1 |
| Mean perceived ease of use | 4.75/5 |
| Rated ease of use 5/5 | 7/8 (87.5%) |
| Rated ease of use 3/5 | 1/8 (12.5%) |

The mean is (7 × 5 + 1 × 3) / 8 = 4.75. The rating measures ease of use, not verified scientific correctness or general satisfaction.

| Self-reported background | Count |
|---|---:|
| Adult student | 5 |
| Agriculture, environment or engineering professional | 2 |
| Farmer or practical farming experience | 1 |

| Feature selected (multiple selections allowed) | Count among 8 retained |
|---|---:|
| My Farm / custom inputs | 7 |
| Simulation / virtual field station | 7 |
| AI Assistant / chat | 7 |
| Home dashboard / daily summary | 6 |
| Analytics / report download | 4 |
| Arabic language or voice playback | 3 |

### Qualitative feedback and actions

| Finding | Evidence / interpretation | Action status |
|---|---|---|
| Irrigation comparison is useful | Farming-experienced respondent said the visual comparison helped illustrate potential water reductions. | Existing functionality retained; not measured savings. |
| Integrated farm guidance is useful | Respondents described entering farm data, viewing recommendations, and understanding drip irrigation. | Existing functionality retained. |
| Central dashboard is understandable | Professional respondent appreciated seeing farm data, requirements and recommendations together. | Existing functionality retained. |
| Calculations appeared unchanged after input edits | Professional respondent could not tell whether changes were saved or recalculated. | Controlled retest completed; issue not reproduced with explicit update. Improve feedback/discoverability in a future release; no fix claimed. |
| More real-time data | User requested richer real-time inputs. | Future field pilot; no connected sensor claim. |
| More visual polish and better organization | Users requested more color/design and organization. | Future usability refinement; frozen release unchanged. |

## 4. Independent live acceptance checks on 19 December

Method: remote Chromium browser, production dashboard, synthetic demo scenarios only. Tested via normal UI controls. This was a targeted independent acceptance check, not a rerun of the entire automated test suite.

### 4.1 Controlled recalculation retest

Initial scenario: Normal Conditions; area 1,000 m², 50 palms, crop coefficient 0.9, application efficiency 85%, effective rain 0 mm/day, water ECw 2.5 dS/m. Only ET₀ and applied baseline were changed. Pressed **Update live calculations** and waited for analysis to complete before navigating to Home.

| Value | Before | After |
|---|---:|---:|
| ET₀ (mm/day) | 6 | 3 |
| Entered baseline (L/day) | 8,000 | 6,000 |
| Home crop demand (rounded L/palm/day) | 127 | 64 |
| Home modeled alternative (rounded L/day) | 7,462 | 3,731 |

Independent arithmetic check: 3 × 0.9 × 1,000 / 0.85 = 3,176.47 L/day, or 63.529 L/palm/day. The Analytics crop-only row showed 3,176.5 L/day and the clipboard report showed 3,176 L/day (63.5 L/palm), consistent with rounding. The modeled alternative remained subject to lab soil salinity, drainage and specialist review.

Cross-view propagation:
- Home: 6,000 L/day and 64 L/palm/day, candidate 3,731 L/day.
- Advanced Analytics: baseline 6,000; crop-only 3,176.5; target-inverted 3,730.8 L/day.
- Simulation: active baseline 6,000 L/day and ET₀ 3 mm/day; robust alternative 4,421.5 L/day, separate from the target-inverted alternative.
- Reports clipboard: baseline 6,000, crop-only 3,176, modeled salt-safe candidate 3,731 L/day, with review warning.

**Result: PASS for tested workflow; reported calculation defect not reproduced.** The tester's report remains valid evidence of a potential discoverability or update-feedback issue. Automatic calculation immediately on typing was not tested as an expected feature. Further investigation of alternative paths and user/device-specific behavior is appropriate after the submission period.

### 4.2 Additional live checks

| Check | Result | Observed evidence |
|---|---|---|
| Dashboard / navigation | PASS | v0.8.4; all six sections opened during this check. |
| Cross-view data consistency | PASS | Updated input values reached Home, Simulation, Analytics and clipboard report. |
| Historical 2025 benchmark | PASS | Home one-click comparison computed 365-day results: fixed 4,380, crop-only 2,690, uncertainty-aware 3,441.8 m³/year; 21.42% modeled reduction. |
| Crop-only salinity comparison | PASS | 365 nominal salt-failure days for crop-only; uncertainty-aware policy displayed 0 nominal water-demand and salt-failure days under benchmark assumptions. |
| Virtual telemetry integration | PASS | Valid simulated ECw 2.48 dS/m and delivered volume 8,256 L/day passed into analysis, explicitly labeled simulated. |
| Sensor failure / stale data | PASS | Stale telemetry 5,400 s exceeded 3,600 s limit; previous analysis retained with outdated warning and excluded from current analysis. |
| Sensor recovery | PASS | Switching to Normal Conditions and analyzing valid measurements restored valid telemetry status. |
| High-salinity AI advice | PASS | AI Online response for ECw 10.0 dS/m and modeled ECe 13.1 dS/m withheld water reduction and requested lab soil measurements, drainage confirmation and specialist review. One assistant request was made in this retest. |
| Arabic mode | PASS (layout scope) | Document direction RTL; measured desktop horizontal overflow 0 px. Returned to English. Translation completeness was not newly audited. |
| Reports | PASS (clipboard scope) | Actual copied field briefing verified against changed inputs. Download contents not newly verified. |
| Browser error review | LIMITED PASS | Sampled error log showed browser-extension metadata errors, not application-origin errors. Not an exhaustive server/log audit. |

Normal demo scenario selected again at the end of testing. No repository, deployment configuration, scientific formulas, source files or persistent farm profiles were changed. No new TTS synthesis requests were made.

## 5. Prior evidence (not newly executed in this validation)

- Team-reported full release gate: 234/234 passing (191 Pytest and 43 Playwright E2E tests), recorded for release b275c26. Prior freeze report confirms versioned assets and public repository/research links.
- Earlier independent live checks covered report download events, input validation, bilingual draft retention, audio playback controls and offline weather fallback. Actual audio listening, physical device testing, full downloaded report content inspection and actual YouTube playback were not confirmed in that audit.
- Previously observed limitations include cached weather being clearly labeled, a potentially misleading assistant wording about baseline demand in a normal scenario, and minor slider rounding. No new claim of fixes is made.

## 6. Scientific and operational boundaries

The 21.42% figure is a modeled reduction under the synthetic 2025 Liwa benchmark, not measured water savings. No physical ESP32 station, farm sensor deployment, autonomous valves, calibrated field trials or confirmed local partnership are claimed. User feedback establishes perceived usability and usefulness, not agronomic efficacy. The live application requires connectivity for calculations; cloud AI and hosting quotas may affect availability.

## 7. Release recommendation

**Keep the software release frozen.** The specific reported recalculation issue did not reproduce in the tested workflow. No release-blocking defect was observed in the targeted live checks, but this does not guarantee a defect-free application. Preserve the genuine concern and future usability improvements in the review record.

This report may be incorporated as documentation-only evidence before the official submission deadline (19 December 2026, 23:59 UAE time). Do not change runtime code or rewrite release tags, and do not modify the submission repository after the deadline. No repository publication has been performed by this report's author.
