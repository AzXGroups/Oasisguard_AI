# OasisGuard AI v0.7.1 — Facilitator Usability Test Script

> **Milestone Target**: December 15, 2026 (2 genuine external sessions: `U01`, `U02`).  
> **Integrity Rule**: Do not fabricate participants, timings, or observations. Obtain informed consent before starting.

---

## 1. Pre-Session Setup (5 minutes)
1. Launch OasisGuard AI v0.7.1 (`.\launch.ps1 -StopExisting`) and confirm `http://127.0.0.1:8501` loads in the **Farm Dashboard** workspace (default).
2. Confirm the participant's preferred language (**English** or **العربية**).
3. Prepare a timer and open `docs/usability_feedback_form.md` (or printed copy) to record raw observations. Store any personally identifiable notes strictly outside git (`data/private/`).

## 2. Welcome & Informed Consent Script (2 minutes)
Read aloud:
> *"Thank you for helping us test OasisGuard AI. We are testing the software—not you—so there are no right or wrong answers. Please think aloud as you click and read. Participation is voluntary, your name will not appear in any report (we record you as `U01` or `U02`), and all default farm numbers shown today are clearly labeled demo simulations, not real farm measurements. Do you consent to participate?"*

- Confirm verbal/written consent before proceeding.

## 3. Five Structured Usability Tasks (15–20 minutes)
Do not guide the participant unless they are completely stuck for >90 seconds (note any assistance given).

| Task | Goal | Prompt to Read to Participant | Success Criteria |
| :---: | :--- | :--- | :--- |
| **T1** | **Farm Setup** | *"Open the Quick Guide on Home, then go to **My Farm** and create a new farm block with your own name, area, and palm count (or review the Demo Farm)."* | Participant locates onboarding + creates/views a farm in SQLite without help. |
| **T2** | **Irrigation Interpretation** | *"Return to **Home** and compare the Normal Conditions and Excess Irrigation demo scenarios. Tell me how many litres per palm are estimated today, and whether any modeled difference is verified field water savings."* | Participant reads daily & per-palm litres and correctly identifies that modeled savings are **not** verified field savings. |
| **T3** | **Salinity Interpretation** | *"Switch to the **High Salinity** scenario and open **Water & Soil**. What colour/status do you see, and what does OasisGuard advise you to do?"* | Participant identifies High Salt Risk and explains that the recommendation is withheld and a specialist review is required. |
| **T4** | **OasisGuard Copilot** | *"Open **AI Assistant** and ask a question (either using a suggested button or typing your own) about whether it is safe to reduce water."* | Participant gets a grounded answer and notes whether offline fallback or live Gemini was used. |
| **T5** | **Report Generation** | *"Open **Reports**, switch language to Arabic/English if you like, and download a Plain-Language Farm Summary report."* | Participant downloads HTML or Markdown summary and locates the verification hash/disclaimer. |

## 4. Debrief & Closing (3 minutes)
1. Complete the satisfaction rating and open-ended feedback questions in `docs/usability_feedback_form.md`.
2. Thank the participant and transfer anonymized summary rows into `docs/usability_results_template.md`.
