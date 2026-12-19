# OasisGuard AI — Audit Report (v0.2 Recovery)

**Date**: 2026-12-12  
**Auditor**: Lead Software Engineer  
**Scope**: Codebase v0.2 Recovery vs. Master Execution Plan v2

## **1. Executive Summary**
The recovered OasisGuard AI v0.2 codebase provides a solid foundation for the FastAPI backend and core FAO-56 irrigation logic. However, there is a significant architectural discrepancy regarding the frontend, and the scientific assessment engine lacks the depth and rigor required by the latest research roadmap (`plan.md`). The project is currently a "walking skeleton" with a static HTML prototype, but missing the advanced salinity modeling and trade-off visualizations central to the Tatweer Hackathon value proposition.

## **2. Component Assessment**

### **Backend (FastAPI)**
- **Status**: Functional and well-structured.
- **Strengths**: Robust API design with OpenAPI tags, clean separation of concerns in `app/domain`, and basic SQLite repository implementation.
- **Weaknesses**: Limited database schema (only `farms` table). No persistence for salinity readings or irrigation events.

### **Frontend**
- **Status**: Fragmented / Incomplete.
- **Current state**: A basic `index.html` serves as a prototype. A `frontend/` directory exists with a boilerplate Next.js app that is completely empty.
- **Roadmap Discrepancy**: `plan.md` specifies **Streamlit** for the final UI to support rapid development, bilingual (en/ar) RTL support, and complex charting.
- **Recommendation**: Pivot immediately to Streamlit as per `plan.md` to meet the December 15 milestone.

### **Scientific Logic**
- **Status**: Partially implemented.
- **Irrigation**: Implements basic FAO-56 `ETc = Kc * ET0`.
- **Salinity**: Implements basic screening but lacks the deterministic 4-level risk rubric and temperature correction (EC25).
- **Gaps**: Missing the **Trade-off Frontier** logic (Daily Liters vs. Modeled ECe), Hargreaves-Samani ET0 fallback, and the Rhoades (1974) leaching requirement refinements.

### **Tests**
- **Status**: 38 tests passing (once dependencies were fixed).
- **Coverage**: Good coverage for existing `irrigation` and `salinity` modules.
- **Missing**: No tests for guardrail enforcement (G1-G7), i18n parity, or report hash reproducibility.

## **3. Discrepancy Analysis (Gap Analysis)**

| Feature | Current Implementation | Roadmap Requirement | Gap Status |
| :--- | :--- | :--- | :--- |
| **UI Framework** | Static HTML / Next.js Boilerplate | Streamlit (Bilingual, RTL) | **Critical** |
| **Salinity Model** | Basic threshold screening | Rhoades/FAO-29 + 4-level rubric | **High** |
| **Trade-off Chart** | Simple strategy bar chart | Visual Frontier (Liters vs. Salt) | **High** |
| **Data Storage** | Farms only (SQLite) | Readings, Events, Weather Cache | **Medium** |
| **ET0 Fallback** | None (API only) | Hargreaves-Samani (offline) | **Medium** |
| **Provenance** | Basic origin tags | Strict G6 badge enforcement | **Medium** |
| **Guardrails** | Implicit in code | Automated `test_guardrails.py` | **High** |

## **4. Technical Risks**
1. **Frontend Pivot**: Moving to Streamlit requires migrating the existing HTML/JS logic, though much of the backend remains compatible.
2. **Scientific Complexity**: The leaching and steady-state salt models must be verified against FAO-29 tables to avoid "unverified" status.
3. **ML GO/NO-GO**: The data audit is pending. Without real longitudinal data, the ML feature remains a risk to scientific credibility.
4. **Timeline**: The Dec 15 milestone is ~72 hours away. The "walking skeleton" must be stabilized by Dec 13.

## **5. Architecture Assessment**
The current modular architecture in `backend/app/domain` is excellent and should be preserved. The API-first approach allows for both the Streamlit UI and future IoT integration. The migration to a more comprehensive SQLite schema is the most urgent backend task.
