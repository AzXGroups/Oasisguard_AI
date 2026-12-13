# OasisGuard AI — Multi-Agent Master Execution Plan (v2)

> **Project**: OasisGuard AI: Salinity-Aware Irrigation Decision Support for Date Palm Farms in Al Dhafra  
> **Event**: Tatweer Hackathon 2026 (Edition 2) — Environment Track  
> **Source of Truth**: Research Proposal & Technical Concept (11 December 2026)  
> **Status**: Planning / Pre-Implementation (Current Date: 12 December 2026, ~15:30 UTC+4)  
> **Last Updated**: 2026-12-12 — v2 (see [Change Log](#14-change-log))

> **How to use this document**: Section 0 is the one-screen summary. Agents should read Sections 2 (guardrails), 4–5 (contracts + interfaces), and their own rows in Sections 6–7 before writing code. Update checkboxes in Section 7 and the status board in Section 12 as you go.

---

## 0. TL;DR — What Changed in v2 and Why

| # | Optimization | Why It Matters |
| :--- | :--- | :--- |
| 1 | **Walking skeleton by end of 13 Dec**, then deepen. UI is built against stubs in parallel with the engines. | The original plan serialized engines → UI → user testing, leaving user testing on the same day as the 15 Dec milestone. Any slip would have broken the milestone. |
| 2 | **User testing pulled forward**: pilot on 14 Dec, real sessions 14 Dec PM – 15 Dec AM, submission with ≥4 h buffer. | Gate 3 is the highest-risk deliverable (depends on external humans). |
| 3 | **Explicit salt model + leaching requirement** (FAO-29 / Rhoades) added to the science spec. | The original plan referenced "modeled salt risk" but never defined the model. Without it, the core water–salinity trade-off claim cannot be demonstrated. |
| 4 | **Threshold Registry** (`config/thresholds.yaml`): every agronomic constant is data, with a citation, unit, and a "verified" flag. | Makes guardrail #2 and #4 enforceable, auditable, and editable without code changes. |
| 5 | **Module interface signatures** (Section 5) so agents can stub and work in parallel on day 1. | Removes the hidden dependency of Agent B on Agent A. |
| 6 | **Agent load rebalanced**: Agent C (idle in Phase 1 in v1) now owns `validation/` + writes tests TDD-style from golden fixtures from day 1. | Agent A was a single point of failure with 6 modules + the data audit. |
| 7 | **Guardrails as code**: `tests/test_guardrails.py`, i18n parity test, Streamlit `AppTest` smoke test, CI on every push. | Converts the integrity rules from "agents must remember" into "CI fails if violated." |
| 8 | **Quantified ML GO/NO-GO criteria**, offline ET0 fallback (Hargreaves), per-palm liters view, water–salt trade-off frontier chart, traceable report hash. | Sharper decisions, stronger demo, stronger scientific credibility. |
| 9 | **MoSCoW cut list + hour-level timeline + critical path diagram**. | Pre-decided what to drop when behind, so no time is lost negotiating scope under pressure. |

---

## 1. Mission, Research Question & Scope

### Research Question
> *Can a transparent, low-cost application combine water-demand estimates and salinity observations to give growers more useful irrigation decisions than a fixed daily schedule, without increasing modeled salt risk?*

### Testable Hypotheses (derived from the research question)
- **H1 (Water)**: For the demo/reference farm profiles, the ET-matched and salinity-aware schedules differ from the fixed grower schedule by a quantified, reproducible liter delta with all assumptions exposed.
- **H2 (Salt)**: The salinity-aware schedule never yields a *higher* modeled root-zone `ECe` than the fixed schedule under the same inputs — and the tool explicitly warns whenever a water-saving candidate does.
- **H3 (Usefulness)**: ≥2 real users can complete the full workflow and correctly explain the water–salinity trade-off and the disclaimer in their own words (comprehension check), with SUS ≥ 68 as a soft target.
- **H4 (ML, conditional)**: *Only if* the data audit returns `GO`, a supervised model beats the persistence baseline on held-out measured `ECe` (MAE/RMSE). A `NO-GO` result is a valid, reported outcome — not a failure.

### Core Value Proposition
Date palm cultivation in Liwa / Al Dhafra relies on saline groundwater in a hyper-arid climate. Reducing irrigation without accounting for root-zone salt accumulation damages soil and crops. **OasisGuard AI** is a **software-first, human-in-the-loop decision-support system** (not an autonomous irrigation controller) that:
1. Estimates crop water demand (`ETc`) from weather inputs and farm-specific parameters, shown both **per farm** and **per palm** (the unit growers think in).
2. Flags measured or modeled salinity concerns while strictly distinguishing `ECw`, `EC_bulk`, and `ECe`.
3. Computes the **leaching requirement** and compares candidate irrigation schedules, explaining the **water–salinity trade-off** with a visual frontier.
4. Provides a simple, bilingual (`en` / `ar`, RTL) interface with traceable inputs, data provenance, and exportable, hash-stamped rationale reports.
5. Uses **conditional ML** only when verified, longitudinal, labeled data exist; otherwise defaults to a transparent, physics-informed rules engine with experimental labels.

### Explicit Out-of-Scope (Until Core Software MVP Passes All Gates)
- Autonomous hardware actuation / valve control.
- ESP32 sensor node firmware & live hardware integration (stretch goal **only** after software MVP is complete and tested).
- Unverified claims of real-world water savings, yield improvements, or long-term soil remediation.
- Multi-user accounts, authentication, cloud hosting beyond an optional free Streamlit Community Cloud demo deployment.

---

## 2. Non-Negotiable Scientific & Integrity Guardrails

Every agent **must** enforce these invariants in code, UI copy, tests, and documentation. Each guardrail now has an **enforcement mechanism** so it is checked automatically rather than by memory.

| # | Guardrail | Enforcement Mechanism |
| :--- | :--- | :--- |
| G1 | **Strict EC separation** — never mix, average, or compare raw values across `ECw`, `ECe`, `EC_bulk`. Every reading records `ec_type`, `unit`, `timestamp`, `provenance`, `temperature_corrected`, `calibration_note`. Conversions between types (e.g., `EC_bulk → ECe`) are allowed **only** through an explicitly calibrated function whose output is tagged `modeled_rule`. | Pydantic validators; `test_guardrails.py::test_no_cross_type_aggregation`; charts take a single `ECType` argument. |
| G2 | **Honest validation, zero fabricated claims** — no unvalidated forecast presented as a prescription; no claimed savings/crop safety from simulations; always show assumptions, limitations, missing evidence, and an "Expert Agronomic Review Recommended" trigger. | `ScenarioComparison` cannot be constructed without non-empty `assumptions` and `limitations`; banned-phrase scan of `i18n/*.json` and docs (e.g., "saves water", "guaranteed", "proven") in CI. |
| G3 | **Strict ML gating & anti-leakage** — weather alone cannot train a salinity predictor; supervised ML only with audited `GO` data; chronological (preferably farm-grouped) splits vs. persistence baseline using MAE/RMSE. | `ml/forecaster.py` refuses to run unless `docs/data_audit.md` decision file `data/audit_decision.json` says `GO`; split-integrity tests assert `max(train.timestamp) < min(test.timestamp)` and disjoint farm IDs. |
| G4 | **Locally calibrated physics** — `ETc = Kc × ET0`; `1 mm × A m² = A L`; account for rainfall, efficiency, leaching; `Kc` configurable by season/cultivar with visible calibration caveat. | All constants live in `config/thresholds.yaml` with `source`, `verified: bool`; UI shows a "⚠ unverified constant" badge for any `verified: false` value used. |
| G5 | **Graceful degradation** — missing readings flagged, never coerced to `0`; invalid units/out-of-range values rejected with bilingual messages; offline operation via cache, manual entry, or Hargreaves ET0 fallback. | `test_robustness.py`; network calls wrapped with timeout + cache; validation returns i18n message keys, not raw strings. |
| G6 *(new)* | **Provenance always visible** — every number displayed in the UI or report carries a provenance badge (`measured_lab`, `open_meteo_api`, `demo_synthetic`, …). Synthetic data is never shown without the `Demo / Simulated` badge. | `ui/components.metric_card()` requires a `provenance` argument (no default); `AppTest` smoke test asserts the demo badge is rendered when demo data is loaded. |
| G7 *(new)* | **Data licensing & privacy** — only licensed datasets committed; Open-Meteo attribution (CC BY 4.0) shown in UI and README; user-testing data anonymized (participant IDs `U01…`, no names/phone numbers in repo). | Data audit records license per dataset; P5.2 compliance checklist; `.gitignore` covers `data/private/`. |

---

## 3. Science Specification (New — the Model the Tool Actually Runs)

> All formulas below are **screening-level** approximations for decision support. All constants come from the Threshold Registry and must be verified against the cited source tables before Gate 1 (`verified: true`). Until verified, the UI shows the unverified-constant badge.

### 3.1 Water Demand
| Quantity | Formula | Notes |
| :--- | :--- | :--- |
| Reference ET | `ET0` from Open-Meteo `et0_fao_evapotranspiration` (daily, mm) | Primary source, provenance `open_meteo_api`. |
| Offline ET0 fallback | Hargreaves–Samani: `ET0 = 0.0023 × Ra × (Tmean + 17.8) × √(Tmax − Tmin)` (Ra in mm/day equivalent, computed from latitude + day-of-year per FAO-56 Eq. 21) | Used only when API and cache unavailable; tagged `modeled_rule`; UI notes reduced accuracy. |
| Crop ET | `ETc = Kc(season, cultivar) × ET0` | `Kc` presets from registry; user-editable override. |
| Effective rainfall | `Pe = max(0, P − threshold)` with a conservative threshold (registry) | Rain is rare in Liwa; keep simple and explicit. |
| Net irrigation (mm) | `In = max(0, ETc − Pe − ΔS)` | `ΔS` root-zone storage change; default 0 for daily schedules, documented as an assumption. |
| Gross irrigation (mm) | `Ig = In / (Ea × (1 − LR))` | `Ea` = application efficiency (profile); `LR` from 3.2. |
| Liters | `L = Ig × A_m2`; per palm `L / tree_count` | The `1 mm × A m² = A L` identity is unit-tested. |

### 3.2 Salinity & Leaching
| Quantity | Formula | Source / Notes |
| :--- | :--- | :--- |
| Temperature correction | `EC25 = ECt / (1 + 0.02 × (t − 25))` | Applied only when sensor temperature is known; sets `temperature_corrected = True`. |
| Unit normalization | `1 dS/m = 1 mS/cm = 1000 µS/cm` | Validation layer. |
| Leaching requirement (surface/sprinkler) | `LR = ECw / (5 × ECe_t − ECw)` | Rhoades (1974), FAO-29. `ECe_t` = crop threshold. |
| Leaching requirement (drip/high-frequency) | `LR = ECw / (2 × max ECe)` | FAO-29; `max ECe` = ECe at 100 % yield loss. Method chosen from `irrigation_method`. |
| Achieved leaching fraction | `LF ≈ (Applied − ETc_consumed) / Applied` (screening; assumes losses percolate) | Labeled as an assumption; drainage condition can cap it. |
| Steady-state root-zone ECe (screening) | `ECe_ss ≈ ECw × (1 + 1/LF) / 4` | Derived from average of inflow and drainage concentration, halved for saturated-paste conversion. Verify against FAO-29 concentration-factor table; tag `modeled_rule`. |
| Yield-impact context | Maas–Hoffman: `Y% = 100 − b × (ECe − ECe_t)` for `ECe > ECe_t` | Displayed as *context only*, never as a yield prediction. |

**Date palm reference thresholds (FAO-29 / Maas–Hoffman — verify before freezing registry):**
`ECe` at 100/90/75/50 % relative yield ≈ 4.0 / 6.8 / 10.9 / 17.9 dS/m; max ≈ 32 dS/m. `ECw` ≈ 2.7 / 4.5 / 7.3 / 12.0 dS/m. Slope `b` ≈ 3.6 %/dS/m.

### 3.3 Salt Risk Rubric (deterministic, explainable)
Evaluate in order; the first matching row wins. Each fired rule appends a human-readable reason (i18n key) to the assessment.

| Level | Condition (any) |
| :--- | :--- |
| `insufficient_evidence` | No `ECw` available **and** no `ECe` within the registry's recency window; or only `EC_bulk` without calibration. |
| `high` | Projected `ECe_ss ≥ ECe_90%` (≈6.8); or candidate `LF < LR` while `ECw > ECw_threshold`; or latest measured `ECe` rising > registry trend limit across ≥3 compatible readings. |
| `moderate` | `ECe_t ≤ ECe_ss < ECe_90%`; or `LF` within 20 % below `LR`; or `EC_bulk` rising trend (same sensor, same depth). |
| `low` | `ECe_ss < ECe_t` and `LF ≥ LR`. |

**Expert review triggers** (`expert_review_required = True`): level `high` or `insufficient_evidence`; any unverified constant used; any candidate that reduces water **and** raises modeled `ECe` vs. baseline (the trade-off warning — H2).

### 3.4 Candidate Schedules
| ID | Name | Definition |
| :--- | :--- | :--- |
| S0 | Grower baseline | Fixed daily liters from profile. |
| S1 | ET-matched | `Ig` with `LR = 0`. |
| S2 | Salinity-aware | `Ig` with `LR` from 3.2 (the recommended candidate). |
| S3 | Deficit illustration *(optional)* | `0.85 × S1` — shown **only** to illustrate the salt cost of cutting water, always with a `high`-risk or warning banner. |

**Trade-off frontier chart**: sweep `LF` from 0.05 → 0.40, plot daily liters (x) vs. modeled `ECe_ss` (y), mark S0–S3 and the `ECe_t` line. This single chart is the core "aha" of the demo.

### 3.5 Golden Worked Example (test fixture `tests/fixtures/golden_case_01.json`)
Placeholder inputs (for math verification only — **not** agronomic claims): `A = 10,000 m²`, `ET0 = 8 mm/day`, `Kc = 0.9`, `P = 0`, `Ea = 0.9`, `ECw = 6 dS/m`, `ECe_t = 4.0`, `max ECe = 32`.
- `ETc = 7.2 mm` → net `72,000 L`; with `Ea` → `80,000 L`.
- Surface-method `LR = 6 / (20 − 6) = 0.4286` → gross `140,000 L/day`.
- Drip-method `LR = 6 / 64 = 0.0938` → gross `≈ 88,276 L/day`.
- Screening `ECe_ss` at `LF = 0.10` → `16.5 dS/m` (`high`); at `LF = 0.20` → `9.0 dS/m` (`high`, but lower).
- Expected flags: `ECw > ECw_threshold` warning; `expert_review_required = True`.

> This example also demonstrates *why* the tool exists: with saline groundwater, the method choice and leaching assumptions swing water needs by >50 %, which a fixed schedule hides.

---

## 4. Target Tech Stack & Repository Blueprint

- **Language**: Python 3.11+ via `uv` (lockfile committed) — fallback `venv` + pinned `requirements.txt`.
- **UI**: Streamlit (bilingual `en` / `ar`, RTL via scoped CSS, Arabic-capable font e.g. Noto Sans Arabic / Cairo).
- **Storage**: SQLite (`oasisguard.db`, created on first run, gitignored) + CSV import/export.
- **Weather**: Open-Meteo Forecast + Historical Forecast APIs (disk cache + manual + Hargreaves fallback). Attribution required (CC BY 4.0).
- **Data / ML**: `pandas`, `numpy`, `pydantic` v2, `pyyaml`, `scikit-learn` (conditional), `plotly`.
- **Reports**: Markdown + HTML (Jinja2) + JSON; optional PDF only if time permits (cut-list item).
- **Quality**: `pytest`, `pytest-cov`, `ruff` (lint + format), `pre-commit`, GitHub Actions CI, Streamlit `AppTest` for UI smoke tests.
- **Task runner**: `Makefile` targets: `make setup | test | lint | run | demo | check` (`check` = lint + tests + guardrail scan).

### Repository Layout (additions vs. v1 marked `NEW`)
```text
tatweerhackathon/
├── spec/agent/plan.md                  # This master plan & live status tracker
├── config/
│   └── thresholds.yaml                 # NEW Threshold Registry (value, unit, source, verified)
├── docs/
│   ├── data_audit.md                   # Open-Meteo & ICBA dataset/license audit + GO/NO-GO
│   ├── science_notes.md                # NEW Derivations, source tables, verification log for Section 3
│   ├── competitor_review.md
│   ├── user_testing_protocol.md        # Consent, tasks, comprehension rubric, SUS
│   ├── user_testing_results.md         # Anonymized results & feedback actions
│   ├── evidence_table.md               # NEW Evaluation & Evidence Table (proposal Section 9)
│   ├── judging_alignment.md            # NEW Official judging criteria → features/evidence map
│   └── pitch_and_demo_script.md
├── data/
│   ├── demo/                           # Seeded synthetic demo CSVs (badged, non-validation)
│   ├── cache/                          # Open-Meteo cache (gitignored) + one committed demo snapshot
│   ├── private/                        # NEW gitignored (raw user-testing notes, unlicensed data)
│   └── audit_decision.json             # NEW Machine-readable GO/NO-GO consumed by ml/
├── scripts/
│   ├── make_demo_data.py               # NEW Deterministic (seeded) demo farm generator
│   └── snapshot_weather.py             # NEW Saves an offline weather snapshot for the demo venue
├── src/oasisguard/
│   ├── __init__.py                     # __version__
│   ├── models.py                       # Shared Pydantic contracts (schema_version)
│   ├── config.py                       # NEW Loads/validates thresholds.yaml
│   ├── i18n/ (en.json, ar.json, __init__.py → t(key, lang))
│   ├── io/ (open_meteo.py, csv_loader.py, storage.py)
│   ├── validation/processor.py
│   ├── agronomy/ (demand.py, et0_fallback.py NEW, salinity_rules.py, leaching.py NEW)
│   ├── ml/ (baseline.py, forecaster.py)
│   ├── decision/ (scenarios.py, frontier.py NEW, report.py, templates/)
│   └── ui/ (state.py, components.py, charts.py NEW, pages/)
├── app.py
├── tests/
│   ├── fixtures/ (golden_case_01.json, malformed_*.csv, open_meteo_sample.json)
│   ├── test_models.py                  # NEW contract validators
│   ├── test_validation.py
│   ├── test_agronomy.py
│   ├── test_leaching.py                # NEW LR, LF, ECe_ss, golden case
│   ├── test_ml_pipeline.py
│   ├── test_scenarios.py
│   ├── test_report.py                  # NEW report contents + hash reproducibility
│   ├── test_robustness.py
│   ├── test_guardrails.py              # NEW G1/G2/G6 automated checks, banned phrases
│   ├── test_i18n.py                    # NEW en/ar key parity, no empty strings
│   └── test_app_smoke.py               # NEW Streamlit AppTest golden demo path
├── .github/workflows/ci.yml            # NEW ruff + pytest on push/PR
├── .github/pull_request_template.md    # NEW guardrail checklist
├── .pre-commit-config.yaml             # NEW
├── Makefile                            # NEW
├── pyproject.toml
├── LICENSE
└── README.md
```

---

## 5. Shared Domain Contracts & Module Interfaces (Single Source of Truth)

### 5.1 Contracts (`src/oasisguard/models.py`, `SCHEMA_VERSION = "1.0"`)
Original v1 contracts are retained; additions are marked **NEW**.

- **`ProvenanceTag` (Enum)**: `measured_lab`, `measured_sensor`, `grower_manual`, `open_meteo_api`, `open_meteo_cache` **NEW**, `demo_synthetic`, `modeled_rule`, `modeled_ml_experimental`, `modeled_ml_validated`
- **`ECType` (Enum)**: `ECw`, `ECe`, `EC_bulk`
- **`IrrigationMethod` (Enum) NEW**: `drip`, `bubbler`, `flood_basin`, `sprinkler` → selects LR formula.
- **`FarmProfile`**: `farm_id`, `name`, `region` (default `Al Dhafra / Liwa`), `latitude`, `longitude`, `cultivar`, `area_m2`, `tree_count`, `soil_texture`, `irrigation_method: IrrigationMethod`, `irrigation_efficiency` (0–1), `drainage_condition`, `baseline_daily_liters`, `kc_profile` (seasonal map + calibration note), `is_demo: bool` **NEW**
- **`WeatherRecord`**: `date`, `et0_mm`, `rainfall_mm`, `temp_max_c`, `temp_min_c`, `provenance`, `fetched_at`
- **`SalinityReading`**: `reading_id`, `farm_id`, `timestamp` (tz-aware, UTC+4), `ec_value_ds_m`, `ec_type`, `depth_cm` **NEW** (optional; required for `EC_bulk` trends), `sensor_id` **NEW** (optional), `moisture_pct`, `temperature_c` **NEW**, `temperature_corrected`, `calibration_note`, `provenance`, `is_simulated`
- **`IrrigationEvent`**: `event_id`, `farm_id`, `timestamp`, `volume_liters`, `ecw_ds_m`, `provenance`, `is_simulated`
- **`ThresholdEntry` NEW**: `key`, `value`, `unit`, `source_ref` (reference ID in Section 13), `verified: bool`, `note`
- **`ValidationIssue` NEW**: `row`, `field`, `severity` (`error` | `warning`), `message_key` (i18n), `raw_value`
- **`Schedule` NEW**: `schedule_id` (`S0`–`S3`), `name_key`, `daily_liters: list[float]`, `lr_used`, `lf_assumed`, `method`, `provenance`
- **`SaltRiskAssessment` NEW**: `level`, `ece_projected_ds_m | None`, `lr`, `lf`, `fired_rules: list[str]`, `evidence_used: list[reading_id]`, `missing_evidence: list[str]`
- **`ScenarioComparison`**: v1 fields + `baseline_id`, `candidate_id`, `risk: SaltRiskAssessment`, `per_palm_liters`, `unverified_constants: list[str]` **NEW**
- **`ReportBundle` NEW**: `generated_at`, `app_version`, `schema_version`, `thresholds_version`, `input_hash` (SHA-256 of canonical JSON inputs), `comparisons`, `provenance_table`, `disclaimers`

### 5.2 Module Interfaces (stub these on day 1 so all agents can work in parallel)
```python
# config.py
def load_thresholds(path="config/thresholds.yaml") -> dict[str, ThresholdEntry]

# validation/processor.py                         (Agent C)
def to_ds_per_m(value: float, unit: str) -> float
def temp_correct_ec25(ec: float, temp_c: float, alpha: float = 0.02) -> float
def validate_readings(df: pd.DataFrame) -> tuple[list[SalinityReading], list[ValidationIssue]]
def validate_events(df: pd.DataFrame) -> tuple[list[IrrigationEvent], list[ValidationIssue]]

# io/open_meteo.py                                (Agent A)
def get_weather(lat: float, lon: float, start: date, end: date,
                mode: Literal["auto", "cache_only", "manual"] = "auto") -> list[WeatherRecord]
# agronomy/et0_fallback.py                        (Agent A)
def hargreaves_et0(tmax_c: float, tmin_c: float, lat_deg: float, doy: int) -> float

# agronomy/demand.py                              (Agent A)
def etc_mm(et0_mm: float, kc: float) -> float
def effective_rain_mm(rain_mm: float, threshold_mm: float) -> float
def gross_irrigation_mm(etc: float, pe: float, efficiency: float, lr: float) -> float
def mm_to_liters(mm: float, area_m2: float) -> float

# agronomy/leaching.py + salinity_rules.py        (Agent A)
def leaching_requirement(ecw: float, method: IrrigationMethod, th: dict) -> float
def steady_state_ece(ecw: float, lf: float) -> float
def assess_salt_risk(profile, readings, events, schedule, th) -> SaltRiskAssessment

# decision/scenarios.py + frontier.py             (Agent B)
def build_candidates(profile, weather, readings, th) -> list[Schedule]
def compare(baseline: Schedule, candidate: Schedule, profile, readings, th) -> ScenarioComparison
def tradeoff_frontier(profile, weather, ecw, th, lf_grid=(0.05, 0.40, 0.01)) -> pd.DataFrame
# decision/report.py                              (Agent B)
def build_report(profile, comparisons, inputs) -> ReportBundle
def render(bundle: ReportBundle, fmt: Literal["md", "html", "json"], lang: str) -> bytes

# ml/                                             (Agent A)
def persistence_forecast(readings: list[SalinityReading]) -> pd.Series
def train_and_evaluate(df, split: Literal["chronological", "farm_grouped"]) -> dict  # raises if audit != GO
```

**Contract change protocol**: bump `SCHEMA_VERSION` minor for additive changes, major for breaking; update 5.1 in the same commit; post in the coordination channel; Coordinator approves via CODEOWNERS.

---

## 6. Multi-Agent Roster & File Ownership (Rebalanced)

| Agent Role | Human Mapping | Primary Responsibilities | Exclusive Write Paths |
| :--- | :--- | :--- | :--- |
| **Coordinator / Architect** | Shared / Lead | Plan, contracts, config loader, Threshold Registry structure, CI/tooling, merges, scope control (cut list), judging alignment | `spec/agent/plan.md`, `src/oasisguard/models.py`, `src/oasisguard/config.py`, `pyproject.toml`, `Makefile`, `.github/`, `.pre-commit-config.yaml`, `docs/judging_alignment.md` |
| **Agent A: Science & ML** | Member A | Data audit, Open-Meteo + Hargreaves fallback, demand engine, leaching + salinity rules, **registry values + citations**, science notes, conditional ML | `src/oasisguard/io/open_meteo.py`, `src/oasisguard/agronomy/`, `src/oasisguard/ml/`, `config/thresholds.yaml` (values), `docs/data_audit.md`, `docs/science_notes.md`, `data/audit_decision.json`, `scripts/snapshot_weather.py` |
| **Agent B: Product & UI** | Member B | Storage, CSV I/O, scenarios, frontier, reports, bilingual Streamlit UI, demo data generator | `src/oasisguard/io/storage.py`, `src/oasisguard/io/csv_loader.py`, `src/oasisguard/decision/`, `src/oasisguard/ui/`, `src/oasisguard/i18n/`, `app.py`, `data/demo/`, `scripts/make_demo_data.py` |
| **Agent C: Quality, Validation & Evidence** | Member C | **Validation layer (moved from A)**, all tests incl. golden fixtures & guardrail tests (TDD from day 1), competitor review, user testing kit & results, evidence table, README, pitch script | `src/oasisguard/validation/`, `tests/`, `docs/competitor_review.md`, `docs/user_testing_*.md`, `docs/evidence_table.md`, `docs/pitch_and_demo_script.md`, `README.md`, `LICENSE` |

> Module owners may add tests for their own modules under `tests/` via PR, but Agent C reviews and merges all test changes.

### Agent Coordination Protocol
1. **Contract-first**: No change to `models.py` without the contract change protocol (5.2).
2. **Stub-first**: On day 1, each owner commits interface stubs (raising `NotImplementedError`) matching 5.2, so dependents can code against them immediately.
3. **Branch-per-agent**: `agent-a/<task>`, `agent-b/<task>`, `agent-c/<task>`; small PRs (< ~400 lines); squash-merge to `main` only when CI is green.
4. **PR template** contains the guardrail checklist (G1–G7) and a "user-visible copy changed? → `en` + `ar` updated?" box.
5. **Evidence before claims**: before any ML output is tagged `modeled_ml_validated`, Agent A records dataset URL, license, row count, farm count, and schema match in `docs/data_audit.md`.
6. **Sync cadence**: 3 short syncs/day (09:00, 14:00, 20:00 UTC+4) — each agent posts: done / next / blocked. Blockers go to Section 11 immediately.
7. **Definition of Done (every task)**: code + tests merged, CI green, `ruff` clean, user-visible strings in both languages, provenance badges on any new number, checkbox ticked in Section 7.

---

## 7. Phased Execution Plan & Schedule (12–19 December 2026)

### 7.1 Critical Path
```mermaid
flowchart LR
    P0["P0 Contracts + stubs + registry"] --> A1["Engines: demand, leaching, rules"]
    P0 --> C1["Validation + golden tests"]
    P0 --> B1["UI skeleton on stubs"]
    A1 --> WS["Walking skeleton 13 Dec 20:00"]
    C1 --> WS
    B1 --> WS
    WS --> UI2["Full UI en/ar + frontier + report"]
    UI2 --> PILOT["Pilot test 14 Dec"]
    PILOT --> UT["Real user tests 14 PM - 15 AM"]
    UT --> MS["Milestone submit 15 Dec"]
    MS --> POL["Polish + evidence 16-18 Dec"]
    POL --> FINAL["Final submit 19 Dec"]
    R2["User recruitment starts 12 Dec"] --> UT
```

**Critical path = contracts → engines/validation → walking skeleton → UI → user tests → milestone.** User recruitment (R2) is a parallel critical dependency and starts **today**.

---

### Phase 0 — Bootstrap & Alignment (12 Dec, 15:30–22:00)
- [ ] **P0.1** (Coordinator): Repo init, `LICENSE`, `pyproject.toml` + `uv` lock, `Makefile`, `pre-commit`, CI workflow, PR template, `.gitignore` (`*.db`, `data/cache/*`, `data/private/`). Confirm dashboard + Check-in 2 status. **Extract official milestone deadline hour and judging criteria** from the Tatweer terms/schedule pages into `docs/judging_alignment.md`.
- [ ] **P0.2** (Coordinator): Implement contracts (5.1) and `config.py`; create `config/thresholds.yaml` skeleton.
- [ ] **P0.3** (All owners): Commit interface stubs per 5.2.
- [ ] **P0.4** (Agent A): Start **Data Audit** — Open-Meteo for Liwa (~23.13°N, 53.78°E): confirm `et0_fao_evapotranspiration`, rainfall, Tmax/Tmin availability for forecast + historical ranges; inspect ICBA portal for longitudinal soil-salinity + irrigation datasets and licenses. Apply the **GO criteria** below. Fill registry values with citations (`verified: false` until checked against source tables).
- [ ] **P0.5** (Agent C): Write `tests/fixtures/golden_case_01.json` (Section 3.5) + failing tests for demand/leaching/validation (TDD). Draft competitor review outline.
- [ ] **P0.6** (Human team / Agent C): **Send user-testing outreach today** (ICBA contacts, Liwa growers' networks, agri-engineering students/faculty, family networks). Target 4 confirmed slots to secure ≥2 completed sessions; allow remote (screen-share) sessions.

**ML GO criteria (all required)**: (a) license permits use & derivative work; (b) ≥ 3 sites/farms, or ≥ 1 site with ≥ 20 chronological `ECe` measurements; (c) ≥ 8 repeated compatible measurements per site (same EC type, method, depth); (d) aligned irrigation volumes and `ECw` for the same periods; (e) timestamps at ≤ monthly resolution. Otherwise `NO-GO`. Record the decision in `docs/data_audit.md` **and** `data/audit_decision.json`.

**Gate 0 Exit**: contracts + stubs merged; CI green on an empty test run; `make setup` works on a fresh clone; preliminary GO/NO-GO recorded (final by 13 Dec 12:00); outreach sent.

---

### Phase 1 — Engines + Walking Skeleton (13 Dec)
- [ ] **P1.1** (Agent C): `validation/processor.py` — unit normalization, EC25 temperature correction, missing-value flags, tz normalization (UTC+4), rejection of unlabeled/mixed EC types, i18n message keys.
- [ ] **P1.2** (Agent A): `io/open_meteo.py` (timeouts, retry, disk cache, `cache_only` mode) + `agronomy/et0_fallback.py`; run `scripts/snapshot_weather.py` to commit one offline demo snapshot.
- [ ] **P1.3** (Agent A): `agronomy/demand.py` + `agronomy/leaching.py` per Section 3.1–3.2; golden case passes.
- [ ] **P1.4** (Agent A): `agronomy/salinity_rules.py` — rubric 3.3 with fired-rule reasons and expert triggers.
- [ ] **P1.5** (Agent B): `io/storage.py`, `io/csv_loader.py` (templates downloadable), `scripts/make_demo_data.py` (seeded, every row `is_simulated=True`, `demo_synthetic`).
- [ ] **P1.6** (Agent B): `decision/scenarios.py` (S0–S3), `decision/frontier.py`, minimal `decision/report.py` (Markdown + JSON with `input_hash`).
- [ ] **P1.7** (Agent B): **UI skeleton** — single-page Streamlit flow (Profile → Inputs → Compare → Export) wired to stubs early, swapped to real engines as they land.
- [ ] **P1.8** (Agent C): `test_guardrails.py`, `test_i18n.py`, `test_report.py` (hash reproducibility: same inputs → same hash).

**Gate 1 Exit (13 Dec 20:00)**: **Walking skeleton** — `make demo` launches the app, loads the demo farm, shows S0 vs S2 with liters, risk level, reasons, and downloads a report; headless pipeline test passes; golden case passes; all constants used are in the registry.

---

### Phase 2 — Full Experience, Pilot & ML Gate (14 Dec)
- [ ] **P2.1** (Agent B): `i18n/en.json` + `ar.json`, language toggle, RTL CSS, Arabic font; numbers/units kept LTR inside RTL text.
- [ ] **P2.2** (Agent B): Full dashboard: separate cards/charts per EC type; per-farm + per-palm liters; **trade-off frontier chart**; provenance table; limitations banner; unverified-constant badges; expert-review callout; offline indicator; HTML report.
- [ ] **P2.3** (Agent A — Conditional ML Gate): `ml/baseline.py` + `ml/forecaster.py` with chronological/farm-grouped split. `GO` → train LR & RF vs persistence, log honest MAE/RMSE. `NO-GO` → module visible only as `Experimental (Insufficient Real Longitudinal Data)`; UI + report explain why. *Time-box: 4 h; if `NO-GO`, ≤ 1 h.*
- [ ] **P2.4** (Agent C): `test_ml_pipeline.py`, `test_robustness.py` (missing readings, invalid units, extreme heat 50 °C+/rare rain events, offline, malformed/BOM/Arabic-header CSVs), `test_app_smoke.py` (AppTest golden path in `en` and `ar`).
- [ ] **P2.5** (Agent C + teammate): **Pilot user test** (internal, ~13:00) with the draft protocol; fix top-3 friction points before real sessions.
- [ ] **P2.6** (Agent C): Finalize `docs/user_testing_protocol.md` (consent, 5 tasks, think-aloud, comprehension questions, SUS 10-item, timing sheet).

**Gate 2 Exit (14 Dec 18:00 — feature freeze for milestone)**: app works online + offline, `en` + `ar`; all suites green; zero unbadged simulated values; pilot completed.

---

### Phase 3 — Real User Testing & Milestone (14 Dec PM – 15 Dec)
- [ ] **P3.1** (Human team + Agent C): ≥ 2 real user sessions (target 3–4), 14 Dec evening and 15 Dec morning. Record consent, task completion, time on task, friction, comprehension answers, SUS score — anonymized as `U01…` in `docs/user_testing_results.md`; raw notes in `data/private/`.
- [ ] **P3.2** (Agent B): Hotfix only blocking issues (no new features).
- [ ] **P3.3** (Coordinator): Tag `v0.5-milestone`; assemble milestone package; **submit ≥ 4 h before the official deadline**.

**Gate 3 Exit**: core MVP verified; ≥ 2 documented, consented user tests; milestone submitted with buffer.

---

### Phase 4 — Refinement, Evidence Pack & Demo Prep (16–18 Dec)
- [ ] **P4.1** (Agents A + B): Address user-testing feedback, prioritized by severity × frequency (tracked as a table in `user_testing_results.md`).
- [ ] **P4.2** (Agent A): Mark registry constants `verified: true` after checking source tables; complete `docs/science_notes.md`.
- [ ] **P4.3** (Agent C): `docs/evidence_table.md` mapping to proposal Section 9 (see Section 8 below) with links to test runs, screenshots, and data.
- [ ] **P4.4** (Agent C): Production-grade `README.md` (quick start in 3 commands, architecture diagram, methodology, limitations, attribution, references).
- [ ] **P4.5** (Agent C + Coordinator): `docs/pitch_and_demo_script.md` — 3-minute story: problem → fixed schedule hides salt risk → OasisGuard frontier "aha" → honest evidence → next steps. Rehearse ≥ 2 times; **record backup demo video on 18 Dec**.
- [ ] **P4.6** (Coordinator, optional): Deploy to Streamlit Community Cloud as a shareable link (demo data only).
- [ ] **P4.7** (*Stretch — only if P4.1–P4.5 complete*): ESP32 CSV/serial ingestion schema adapter (documentation + parser), no hardware coupling.

**Code freeze: 18 Dec 18:00.** After freeze: docs, video, and critical bug fixes only.

---

### Phase 5 — Final QA & Official Submission (19 Dec)
- [ ] **P5.1** (Agent C): `make check`, fresh-clone install test on a second machine, offline-mode demo run, guardrail audit checklist.
- [ ] **P5.2** (Coordinator): Git history review, license/attribution compliance, no secrets/PII/unlicensed data, tag `v1.0-final`.
- [ ] **P5.3** (Human team): Submit MVP, repo link, demo video, evidence pack via the official dashboard — **in the morning**, not at the deadline.

---

## 8. Evaluation & Success Criteria Matrix (Proposal Section 9)

| Metric | Verification Method | Acceptance Bar | Evidence Artifact | Owner |
| :--- | :--- | :--- | :--- | :--- |
| **Forecast Performance** | MAE & RMSE on held-out measured `ECe` vs persistence (chronological / farm-grouped) | Only if `GO`; report honestly whether ML beats persistence. `NO-GO` documented with reasons. | `docs/data_audit.md`, metrics JSON | Agent A |
| **Water Demand** | Liters per schedule (farm + per palm), % delta, assumptions | Golden case exact to ±0.1 %; `1 mm × A m² = A L` unit-tested; zero hidden constants (all in registry) | `test_agronomy.py`, `test_leaching.py`, report | Agent A / B |
| **Salt Risk** | Rubric 3.3 per EC type; frontier chart | Separate EC handling; warning fires on every water-saving candidate that raises modeled `ECe` (H2) — verified by test | `test_guardrails.py`, `test_scenarios.py` | Agent A / B |
| **User Testing** | ≥ 2 real users, full workflow, comprehension check, SUS | Consent logged; ≥ 80 % task completion; comprehension answers correct for trade-off + disclaimer; SUS reported (target ≥ 68) | `docs/user_testing_results.md` | Agent C |
| **Robustness** | Automated tests: missing readings, invalid units, extreme weather, offline, malformed CSV | 100 % pass; every failure path shows a bilingual message | `test_robustness.py` | Agent C |
| **Traceability** *(new)* | Report hash reproducibility; provenance table completeness | Same inputs → identical `input_hash`; 100 % of displayed numbers carry provenance | `test_report.py`, `test_app_smoke.py` | Agent B / C |
| **Accessibility & Language** *(new)* | i18n parity test, RTL visual check | 0 missing `ar` keys; screenshots of both languages in evidence pack | `test_i18n.py`, screenshots | Agent B / C |

---

## 9. Scope Control — MoSCoW Cut List

| Priority | Items |
| :--- | :--- |
| **Must** (milestone) | Contracts, validation, demand + LR engine, salt rubric, S0/S1/S2 comparison, provenance badges, limitations banner, Markdown/JSON report, demo farm, offline cache, `en` UI, ≥ 2 user tests |
| **Should** (by 15 Dec if possible, else 16–17 Dec) | Full `ar` RTL UI, trade-off frontier chart, HTML report, per-palm view, Hargreaves fallback, SQLite persistence across sessions, AppTest smoke |
| **Could** | S3 deficit illustration, Streamlit Cloud deployment, PDF report, ML experimental panel visuals, EC_bulk trend charts per depth |
| **Won't** (this hackathon) | Hardware actuation, ESP32 firmware, accounts/auth, mobile app, yield prediction |

**Trigger rule**: if Gate 1 slips past 13 Dec 23:00, immediately drop all *Could* items and move *Should* items after the milestone.

---

## 10. Demo Resilience Plan
- Offline-first demo: committed weather snapshot + seeded demo farm → `make demo` works with Wi-Fi off.
- Backup recorded video (18 Dec) + static screenshots in the evidence pack.
- Two laptops with fresh installs verified on 19 Dec morning.
- Demo script follows the exact path covered by `test_app_smoke.py`, so the live path is CI-tested.

---

## 11. Risks, Open Questions & Blockers Log

| ID | Risk / Open Question | Likelihood / Impact | Mitigation / Action | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| R1 | No licensed longitudinal Al Dhafra `ECe` + irrigation dataset on ICBA portal | High / High (ML scope) | Quantified GO criteria; `NO-GO` path is first-class; rules engine primary | A | Open (P0.4) |
| R2 | Recruiting real users before 15 Dec | Medium / High | Outreach 12 Dec; 4 slots for 2 completions; remote sessions allowed; specialists/students as fallback with documented background | C + team | Open |
| R3 | Date palm `Kc` varies by cultivar, canopy, season | High / Medium | Cited presets in registry, user override, visible caveat | A | Planned |
| R4 | Open-Meteo rate limit / offline venue | Medium / Medium | Cache + committed snapshot + manual entry + Hargreaves fallback | A | Planned |
| R5 | Arabic RTL rendering quirks in Streamlit | Medium / Low | Test `ar` on 13 Dec in the skeleton; scoped CSS; Arabic font | B | Planned |
| R6 *(new)* | Screening salt model mis-states real root-zone behavior | Medium / High (credibility) | Label `modeled_rule`; cite FAO-29; show assumptions; expert-review trigger; never present as prediction | A | Planned |
| R7 *(new)* | Agent A overload / single point of failure | Medium / High | Validation moved to C; time-boxed ML; stubs let B proceed | Coord | Mitigated |
| R8 *(new)* | Scope creep (hardware, ML polish) threatens milestone | High / High | MoSCoW cut list + trigger rule; Coordinator veto | Coord | Active |
| R9 *(new)* | Merge conflicts / contract drift between parallel agents | Medium / Medium | Exclusive paths, CODEOWNERS, schema versioning, small PRs, CI | Coord | Planned |
| R10 *(new)* | Missing the milestone deadline hour (time-zone / portal issues) | Low / Critical | Confirm exact deadline + time zone in P0.1; submit ≥ 4 h early | Coord | Open |
| R11 *(new)* | Licensing/attribution non-compliance (Open-Meteo CC BY 4.0, ICBA terms) | Low / Medium | Attribution in UI footer + README; license column in data audit | A / C | Planned |

---

## 12. Live Status Board

| Gate | Target | Status | Notes |
| :--- | :--- | :--- | :--- |
| Gate 0 — Contracts, stubs, audit started, outreach sent | 12 Dec 22:00 | ⬜ Not started | |
| Gate 1 — Walking skeleton | 13 Dec 20:00 | ⬜ | |
| Gate 2 — Feature freeze (milestone) | 14 Dec 18:00 | ⬜ | |
| Gate 3 — User tests + milestone submitted | 15 Dec (≥ 4 h before deadline) | ⬜ | |
| Code freeze | 18 Dec 18:00 | ⬜ | |
| Final submission | 19 Dec (morning) | ⬜ | |

Legend: ⬜ not started · 🟨 in progress · ✅ done · 🟥 blocked

---

## 13. Key Scientific & Platform References

1. IWMI (2017), *Oasis at a Crossroads: Agriculture and Groundwater in Liwa*.
2. Al-Muaini et al. (2019), *Irrigation management with saline groundwater of a date palm cultivar in the hyper-arid UAE*, Agricultural Water Management 211: 123–131.
3. FAO, *Agricultural drainage water management in arid and semi-arid areas*, Ch. 4 (Water quality concerns).
4. *Water use and irrigation requirements for date palms on commercial farms in the hyper-arid UAE*, Agricultural Water Management (2019).
5. Allen et al. (1998), *FAO Irrigation and Drainage Paper 56 (Crop Evapotranspiration)*.
6. Open-Meteo Historical Forecast API: `https://open-meteo.com/en/docs/historical-forecast-api` (data licensed CC BY 4.0 — attribution required).
7. ICBA Open Data Portal: `https://data.biosaline.org/`
8. Tatweer Hackathon Edition 2 Schedule & Terms: `https://tatweerhackathon.com/schedule` & `https://tatweerhackathon.com/terms`
9. *(new)* Ayers, R.S. & Westcot, D.W. (1985), *Water Quality for Agriculture*, FAO Irrigation and Drainage Paper 29 Rev. 1 — LR equations, crop salt-tolerance tables, concentration factors.
10. *(new)* Maas, E.V. & Hoffman, G.J. (1977), *Crop salt tolerance — current assessment*, J. Irrigation and Drainage Division ASCE 103: 115–134.
11. *(new)* Rhoades, J.D. (1974), *Drainage for salinity control*, in *Drainage for Agriculture*, ASA Monograph 17.
12. *(new)* Hargreaves, G.H. & Samani, Z.A. (1985), *Reference crop evapotranspiration from temperature*, Applied Engineering in Agriculture 1(2): 96–99.
13. *(new)* Brooke, J. (1996), *SUS: A "quick and dirty" usability scale*, in *Usability Evaluation in Industry*.

---

## 14. Change Log
- **v2 — 2026-12-12**: Added TL;DR, testable hypotheses, guardrail enforcement mechanisms (G6–G7 new), Science Specification (water demand, leaching requirement, steady-state salt model, risk rubric, candidate schedules, trade-off frontier, golden example), Threshold Registry, module interface signatures, rebalanced ownership (validation → Agent C), walking-skeleton schedule with critical path, earlier user testing, quantified ML GO criteria, MoSCoW cut list, demo resilience plan, expanded risk log (R6–R11), live status board, new references. Original v1 preserved outside the repo as a backup.
- **v1 — 2026-12-12**: Initial master plan.
