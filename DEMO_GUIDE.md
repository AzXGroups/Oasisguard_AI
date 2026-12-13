# OasisGuard AI v0.7.1 — Reproducible Demonstration Workflow

## Step 1: Launch Services
From PowerShell in the project root:
```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\launch.ps1 -StopExisting
```
Open **http://127.0.0.1:8501**. The application opens directly in the **Farm Dashboard** workspace.

## Step 2: Farm Dashboard Walkthrough (Daily Operational Flow)
1. **Home & Quick Guide**: Expand **Quick Guide: How to Use OasisGuard AI** to show the 5-step onboarding and the clearly labeled **Demo Mode** banner.
2. **Daily Water & Salt Summary**: Show the 4 KPI cards (Estimated Daily Water Need `6,353 L`, Per Palm `127 L`, Salinity Status `Low Risk`, Potential Modeled Difference labeled *not verified field savings*) and the amber **Agricultural Specialist Review Required** banner.
3. **Demo Scenarios**: Switch between **Normal conditions**, **Excess irrigation**, and **High salinity** to show how OasisGuard withholds recommendations when salt risk is high or review is required.
4. **My Farm**: Show how a grower can save their own palm block locally in SQLite without losing the labeled Demo Farm.
5. **Water & Soil**: Show plain-language water & salt status and explain why irrigation water salt, lab soil salt, and raw sensor probes are never mixed.
6. **AI Assistant**: Click a plain-language suggested question (live Gemini when API key is configured, or deterministic offline fallback otherwise).
7. **Reports**: Download the **Plain-Language Farm Summary (HTML or Markdown)** and point out the SHA-256 verification hash and advisory disclaimer.
8. **Arabic RTL**: Switch **Language / اللغة** to **العربية** to show full RTL Farm Dashboard (`لوحة المزرعة`).

## Step 3: Advanced Analytics Walkthrough (Scientific & Technical Review)
1. Switch **Workspace** to **Advanced Analytics** in the sidebar.
2. Show that **Overview**, **Optimization lab**, **Salinity intelligence**, **Water intelligence**, **Scientific evidence**, and **OasisGuard Copilot** display the exact same deterministic analysis with the full FAO-29 `40-30-20-10` trade-off frontier chart, `S0`/`S1`/`S2`/`F*` markers, threshold registry (`config/thresholds.yaml`), and ML/IoT honesty boundaries.

## Step 4: Genuine Usability Testing (Dec 15 Milestone)
Use [docs/usability_test_script.md](docs/usability_test_script.md), [docs/usability_feedback_form.md](docs/usability_feedback_form.md), and [docs/usability_results_template.md](docs/usability_results_template.md) for two real external sessions (`U01`, `U02`) with informed consent. Do not fabricate responses.
