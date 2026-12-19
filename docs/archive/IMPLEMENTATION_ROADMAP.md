# OasisGuard AI — Implementation Roadmap (Dec 12 – Dec 19)

**Priority**: High-Speed Evolution toward December 15 Milestone.

## **Phase 1: Foundation & Data (COMPLETED)**
*Objective: Establish the "Walking Skeleton" with scientific guardrails.*
- [x] Architecture Realignment: Streamlit UI + FastAPI Backend.
- [x] Scientific Registry: `config/thresholds.yaml` + `config.py`.
- [x] Expanded Persistence: SQLite schema for readings and events.
- [x] Resilient Weather: Hargreaves-Samani ET0 fallback.

## **Phase 2: Scientific Core & Visualization (NEXT)**
*Objective: Implement the core value proposition and trade-off logic.*
- [ ] Salinity Engine v2: Fully wire the 4-level rubric to the UI.
- [ ] Trade-off Frontier: Visual Frontier (Liters vs. Salt) chart.
- [ ] Bilingual UI: Complete Arabic translation of all alert keys.
- [ ] Automated Guardrails: `test_guardrails.py` for G1-G7.

## **Phase 3: User Testing & Milestone (Target: Dec 15)**
*Objective: Validate with real users and submit the milestone.*

1.  **User Testing Kit**:
    *   Prepare anonymized testing protocol and SUS rubric.
    *   Conduct pilot test with internal team.
2.  **Milestone Submission**:
    *   Stabilize `v0.5-milestone`.
    *   Ensure "Offline Mode" is fully functional for the demo.

## **Phase 4: Refinement & Final Submission (Target: Dec 19)**
*Objective: Polish, Evidence Pack, and Final Presentation.*

1.  **Feedback Integration**: Address friction points identified in user testing.
2.  **Scientific Documentation**: Complete `docs/science_notes.md` with full derivations.
3.  **Evidence Pack**: Generate `docs/evidence_table.md` mapping features to judging criteria.
4.  **Pitch Prep**: Record backup demo video and finalize the 3-minute pitch script.

---

## **Technical Debt / Cut List (MoSCoW)**
- **Must**: Streamlit UI, 4-level risk rubric, Trade-off chart, Bilingual support, SQLite persistence.
- **Should**: Hargreaves fallback, CSV export, Report hash reproducibility.
- **Could**: ML experimental panel, PDF export, ESP32 serial ingestion.
- **Won't**: Hardware control, multi-user authentication.

## v0.5 recovery status
API-backed dashboard and three synthetic presets implemented; independent unit/API tests and Linux startup checks passed. Remaining: Windows launch verification, complete Arabic technical translations, live weather interface, agronomic review, two real-user tests and evidence packaging.
