"""Generate all four 300-DPI publication figures for the OasisGuard AI Final Scientific
Research, System Modeling & Empirical Verification Report (v0.8.0 / Phase 9.1).

Figures 1 & 2 are computed from exact FAO-29, Maas-Hoffman, USDA HB-60, and Sheets-Hendrickx
equations; Figures 3 & 4 are computed directly by executing the implemented `oasisguard`
Phase B (Monte Carlo CRN), Phase C (Measurement Intelligence), and Phase D (365-day 2025 Liwa
ERA5 reanalysis multi-policy simulation) engines.
"""

from __future__ import annotations

from pathlib import Path
import sys
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime

BADR_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = BADR_ROOT.parent
OUT_DIR = BADR_ROOT / "docs" / "figures"

sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT / "backend"))

from oasisguard.config import load_thresholds  # noqa: E402
from oasisguard.models import IrrigationMethod  # noqa: E402
from oasisguard.agronomy.leaching import invert_steady_state_ece  # noqa: E402
from oasisguard.decision.uncertainty import (  # noqa: E402
    UncertaintyConfig,
    run_monte_carlo_uncertainty,
)
from oasisguard.decision.measurement_intelligence import (  # noqa: E402
    run_measurement_intelligence,
)
from oasisguard.decision.historical_simulation import (  # noqa: E402
    HistoricalSimulationConfig,
    run_historical_simulation,
)


def _apply_style() -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Noto Sans", "DejaVu Sans"],
        "font.size": 9.2,
        "axes.titlesize": 10.2,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.2,
    })


def fao29_concentration_factor(lf: np.ndarray | float) -> np.ndarray | float:
    """Exact FAO-29 Rev. 1 Table 3 40-30-20-10 five-point concentration factor X = ECe / ECw."""
    lf_arr = np.asarray(lf, dtype=float)
    f1 = 1.0 - 0.4 * (1.0 - lf_arr)
    f2 = 1.0 - 0.7 * (1.0 - lf_arr)
    f3 = 1.0 - 0.9 * (1.0 - lf_arr)
    f4 = lf_arr
    ec_sw_ratio = 0.2 * (1.0 + 1.0 / f1 + 1.0 / f2 + 1.0 / f3 + 1.0 / f4)
    return 0.5 * ec_sw_ratio


def rough_two_point_factor(lf: np.ndarray | float) -> np.ndarray | float:
    lf_arr = np.asarray(lf, dtype=float)
    return (1.0 + 1.0 / lf_arr) / 4.0


def sheets_hendrickx_ft(temp_c: np.ndarray | float) -> np.ndarray | float:
    t = np.asarray(temp_c, dtype=float)
    return 0.4470 + 1.4034 * np.exp(-t / 26.815)


def make_figure_1() -> Path:
    _apply_style()
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.55), dpi=300)
    fig.patch.set_facecolor("white")

    # Panel A: FAO-29 Concentration Factor X(LF)
    ax = axes[0]
    lf = np.linspace(0.05, 0.45, 220)
    ax.plot(lf, fao29_concentration_factor(lf), color="#0f5c6e", lw=2.2, label="FAO-29 40-30-20-10 exact")
    ax.plot(lf, rough_two_point_factor(lf), color="#b45309", lw=1.5, ls="--", label="2-point approx. (1+1/LF)/4")
    fao_pts_lf = np.array([0.05, 0.10, 0.15, 0.20, 0.30, 0.40])
    fao_pts_x = np.array([3.2, 2.1, 1.6, 1.3, 1.0, 0.9])
    ax.scatter(fao_pts_lf, fao_pts_x, color="#0f5c6e", zorder=5, s=26, label="FAO-29 Table 3 published")
    ax.set_title("(a) Root-Zone Concentration Factor")
    ax.set_xlabel("Leaching Fraction (LF)")
    ax.set_ylabel("Concentration Factor X = ECe / ECw")
    ax.set_xlim(0.04, 0.46)
    ax.set_ylim(0.5, 5.6)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=7.5, loc="upper right")

    # Panel B: Maas-Hoffman (1977) / FAO-29 Date Palm Salt Tolerance
    ax = axes[1]
    ece = np.linspace(0, 32, 300)
    rel_yield = np.where(ece <= 4.0, 100.0, np.maximum(0.0, 100.0 - 3.6 * (ece - 4.0)))
    ax.axvspan(0, 4.0, color="#dcfce7", alpha=0.65, label="Low (<4.0 dS/m)")
    ax.axvspan(4.0, 6.8, color="#fef3c7", alpha=0.7, label="Moderate (4.0–6.8)")
    ax.axvspan(6.8, 32.0, color="#fee2e2", alpha=0.55, label="High (>=6.8 dS/m)")
    ax.plot(ece, rel_yield, color="#1e3a5f", lw=2.3)

    benchmarks = [(4.0, 100, (-34, -18)), (6.8, 90, (5, 5)), (10.9, 75, (5, 5)), (17.9, 50, (5, 5))]
    for x_b, y_b, xy_off in benchmarks:
        ax.scatter([x_b], [y_b], color="#991b1b", s=26, zorder=5)
        ax.annotate(f"{y_b}%\n({x_b})", (x_b, y_b), textcoords="offset points",
                    xytext=xy_off, fontsize=7.4, color="#1f2937")

    ax.set_title("(b) Date Palm Tolerance (Maas-Hoffman)")
    ax.set_xlabel("Root-Zone Saturation Extract ECe (dS/m)")
    ax.set_ylabel("Theoretical Yield Potential (%)")
    ax.set_xlim(0, 26)
    ax.set_ylim(0, 108)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=7.4, loc="lower left")

    # Panel C: USDA HB-60 (implemented) vs Sheets & Hendrickx (1995) EC25 Factor
    ax = axes[2]
    temps = np.linspace(10, 50, 200)
    ft_hb60 = 1.0 / (1.0 + 0.02 * (temps - 25.0))
    ft_sh = sheets_hendrickx_ft(temps)
    ax.plot(temps, ft_hb60, color="#0f5c6e", lw=2.2, label="USDA HB-60 2%/°C (implemented)")
    ax.plot(temps, ft_sh, color="#b45309", lw=1.6, ls="--", label="Sheets & Hendrickx (1995)")
    ax.axvline(25.0, color="#374151", lw=0.9, ls=":")
    ax.axhline(1.0, color="#374151", lw=0.9, ls=":")
    f40 = 1.0 / (1.0 + 0.02 * 15.0)
    ax.scatter([25.0, 40.0], [1.0, f40], color="#991b1b", s=26, zorder=5)
    ax.annotate(f"40 °C topsoil\nf25 = {f40:.3f} (-23%)", (40.0, f40),
                textcoords="offset points", xytext=(-82, -26), fontsize=7.5,
                arrowprops=dict(arrowstyle="->", color="#991b1b", lw=0.8))
    ax.set_title("(c) EC25 Temperature Standardization")
    ax.set_xlabel("Water / Soil Temperature T (°C)")
    ax.set_ylabel("Factor fT (EC25 = ECt × fT)")
    ax.set_xlim(10, 50)
    ax.set_ylim(0.55, 1.45)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=7.3, loc="upper right")

    for a in axes:
        a.spines["top"].set_visible(False)
        a.spines["right"].set_visible(False)

    plt.tight_layout(pad=1.05)
    out_path = OUT_DIR / "fig1_salinity_physics.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def make_figure_2() -> Path:
    _apply_style()
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.7), dpi=300)
    fig.patch.set_facecolor("white")

    # Left panel: 50-palm block (1,000 m2, ET0=6.96, Kc=0.9 -> net=6,264 L/d, Ea=85%, ECw=2.5 dS/m)
    # showing exact S2_target monotone bisection inversion vs S1 & S0
    net_l = 6.96 * 0.9 * 1000.0
    ea = 0.85
    lf = np.linspace(0.05, 0.45, 250)
    gross_kl = (net_l / (ea * (1.0 - lf))) / 1000.0
    ecw_25 = 2.5
    ece_25 = fao29_concentration_factor(lf) * ecw_25

    ax = axes[0]
    ax.axhspan(0, 4.0, color="#dcfce7", alpha=0.6, label="Low (<4.0 dS/m)")
    ax.axhspan(4.0, 6.8, color="#fef3c7", alpha=0.7, label="Moderate (4.0–6.8 dS/m)")
    ax.axhspan(6.8, 12.0, color="#fee2e2", alpha=0.5, label="High (>=6.8 dS/m)")
    ax.plot(gross_kl, ece_25, color="#0f5c6e", lw=2.4, label="Frontier (ECw = 2.5 dS/m)")

    inv = invert_steady_state_ece(ecw=2.5, target_ece=4.0, min_lf=0.01, max_lf=0.45, min_required_lr=2.5/64.0, strict_below=True)
    lf_t = inv["lf_required"]
    kl_t = (net_l / (ea * (1.0 - lf_t))) / 1000.0
    ece_t_val = inv["modeled_ece_ss_ds_m"]

    kl_s0 = 8.0
    lf_s0 = 1.0 - (net_l / ea) / (kl_s0 * 1000.0)
    ece_s0 = float(fao29_concentration_factor(lf_s0) * ecw_25)

    kl_drip = (net_l / (ea * (1.0 - 0.05))) / 1000.0
    ece_drip = float(fao29_concentration_factor(0.05) * ecw_25)

    pts = [
        ("Low-LF Point\n(LF=5%, 8.12 dS/m)", kl_drip, ece_drip, "#b91c1c", (14, 6)),
        (f"S0 Baseline\n(8.0 kL/d, LF={lf_s0*100:.1f}%)", kl_s0, ece_s0, "#374151", (18, 2)),
        (f"S2_target Bisection\n(LF={lf_t*100:.1f}%, {kl_t:.2f} kL/d)", kl_t, ece_t_val, "#047857", (46, 4)),
    ]
    for lbl, xp, yp, col, off in pts:
        ax.scatter([xp], [yp], color=col, s=42, zorder=6)
        ax.annotate(lbl, (xp, yp), textcoords="offset points", xytext=off,
                    fontsize=7.5, fontweight="bold", color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.75, alpha=0.75))

    ax.set_title("(a) Phase A Exact Target Inversion (ECw = 2.5 dS/m)")
    ax.set_xlabel("Gross Daily Irrigation Volume (kL / day, 50-Palm Block)")
    ax.set_ylabel("Steady-State Root-Zone ECe_ss (dS/m)")
    ax.set_xlim(7.4, 13.8)
    ax.set_ylim(0, 10.5)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=7.4, loc="upper right")

    # Right panel: Operational Feasibility Across Groundwater Salinities (LF <= 0.45 cap)
    ax = axes[1]
    for ecw_val, col, lbl in [
        (2.5, "#047857", "ECw = 2.5 dS/m (Feasible @ LF=14.9%)"),
        (6.0, "#0f5c6e", "ECw = 6.0 dS/m (Min 4.87 > 4.0 @ LF=0.45)"),
        (10.0, "#b45309", "ECw = 10.0 dS/m (Min 8.11 > 6.8 @ LF=0.45)"),
        (15.0, "#991b1b", "ECw = 15.0 dS/m (Al-Muaini S3, >12.1 dS/m)"),
    ]:
        ax.plot(lf, fao29_concentration_factor(lf) * ecw_val, color=col, lw=2.1, label=lbl)

    ax.axhline(4.0, color="#047857", lw=1.1, ls="--")
    ax.axhline(6.8, color="#b45309", lw=1.1, ls="--")
    ax.axhline(10.9, color="#991b1b", lw=1.1, ls=":")
    ax.text(0.445, 2.7, "100% Target (4.0)", fontsize=7.3, ha="right", color="#047857")
    ax.text(0.445, 7.2, "90% Exploratory (6.8)", fontsize=7.3, ha="right", color="#b45309")
    ax.text(0.445, 11.3, "75% Exploratory (10.9)", fontsize=7.3, ha="right", color="#991b1b")

    ax.set_title("(b) Operational Cap Feasibility (LF_max = 0.45)")
    ax.set_xlabel("Achieved Leaching Fraction (LF)")
    ax.set_ylabel("Steady-State Root-Zone ECe_ss (dS/m)")
    ax.set_xlim(0.05, 0.45)
    ax.set_ylim(0, 34)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=7.3, loc="upper right")

    for a in axes:
        a.spines["top"].set_visible(False)
        a.spines["right"].set_visible(False)

    plt.tight_layout(pad=1.05)
    out_path = OUT_DIR / "fig2_tradeoff_frontier.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def make_figure_3() -> Path:
    """Live Phase B CRN Monte Carlo Uncertainty Bands & Phase C Sensitivity Ranking."""
    _apply_style()
    th = load_thresholds()
    net_l = 6.96 * 0.9 * 1000.0
    lf_grid = np.linspace(0.05, 0.45, 20)
    fixed = [
        {"option_id": f"Frontier (LF={int(round(lf * 100))}%)", "daily_liters": float(net_l / (0.85 * (1.0 - lf))), "kind": "frontier"}
        for lf in lf_grid
    ]
    det_sel = {"recommendation_status": "feasible_requires_review", "expert_review_required": True}
    base_ass = {"level": "low", "expert_review_required": True, "missing_evidence": ["missing_recent_soil_ece"]}
    cfg = UncertaintyConfig(n_samples=1000, seed=42)

    mc = run_monte_carlo_uncertainty(
        ecw=2.5, et0_mm=6.96, kc=0.9, effective_rain_mm=0.0, efficiency=85.0,
        area_m2=1000.0, method=IrrigationMethod.drip, thresholds=th,
        fixed_candidates=fixed, deterministic_selection=det_sel,
        baseline_assessment=base_ass, tree_count=50, baseline_liters=8000.0, config=cfg,
    )
    mi = run_measurement_intelligence(
        ecw=2.5, et0_mm=6.96, kc=0.9, effective_rain_mm=0.0, efficiency=85.0,
        area_m2=1000.0, method=IrrigationMethod.drip, thresholds=th,
        fixed_candidates=fixed, deterministic_selection=det_sel,
        baseline_assessment=base_ass, baseline_mc=mc, tree_count=50, baseline_liters=8000.0, config=cfg,
    )

    vols_kl = np.array([c["daily_liters"] / 1000.0 for c in mc["candidates"]])
    p05 = np.array([c["ece_ss_finite_only_p05_ds_m"] for c in mc["candidates"]], dtype=float)
    p50 = np.array([c["ece_ss_finite_only_p50_ds_m"] for c in mc["candidates"]], dtype=float)
    p95 = np.array([c["ece_ss_finite_only_p95_ds_m"] for c in mc["candidates"]], dtype=float)
    sat = np.array([c["constraint_satisfaction_fraction"] * 100.0 for c in mc["candidates"]], dtype=float)

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.75), dpi=300)
    fig.patch.set_facecolor("white")

    # Panel A: MC Uncertainty Band & Satisfaction Rate
    ax = axes[0]
    ax.fill_between(vols_kl, p05, p95, color="#0f5c6e", alpha=0.18, label="Assumed p05–p95 ECe_ss band")
    ax.plot(vols_kl, p50, color="#0f5c6e", lw=2.3, label="Median p50 ECe_ss (CRN, N=1,000)")
    ax.axhline(4.0, color="#b91c1c", lw=1.2, ls="--", label="4.0 dS/m threshold")

    rob = mc["min_water_robust_alternative"]
    r_kl = rob["daily_liters"] / 1000.0
    r_p50 = rob["ece_ss_p50_ds_m"]
    ax.scatter([r_kl], [r_p50], color="#047857", s=48, zorder=6)
    ax.annotate(
        f"Min-Water Robust\n({rob['option_id']}, {r_kl:.2f} kL/d,\n{rob['constraint_satisfaction_fraction']*100:.1f}% satisfaction)",
        (r_kl, r_p50), textcoords="offset points", xytext=(10, 26),
        fontsize=7.4, fontweight="bold", color="#047857",
        arrowprops=dict(arrowstyle="->", color="#047857", lw=0.8),
    )

    ax.set_title("(a) Phase B CRN Monte Carlo Screening Envelope")
    ax.set_xlabel("Candidate Daily Irrigation Volume (kL / day)")
    ax.set_ylabel("Modeled Steady-State ECe_ss (dS/m)")
    ax.set_ylim(1.0, 11.5)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=7.3, loc="upper right")

    # Panel B: Phase C Counterfactual Decision-Sensitivity Ranking
    ax = axes[1]
    ranking = list(reversed(mi["parameter_sensitivity_ranking"]))
    short_labels = {
        "et0_mm_per_day": "Reference ET0\n(±12% SD)",
        "application_efficiency_percent": "Drip Efficiency Ea\n(-7.5% / +5.0%)",
        "kc": "Crop Coeff. Kc\n(±0.10 Uniform)",
        "ecw_ds_m": "Water ECw\n(±15% SD)",
    }
    ylabels = [short_labels.get(r["parameter"], r["parameter"]) for r in ranking]
    scores = [r["decision_sensitivity_score"] for r in ranking]
    vol_red = [r["robust_volume_reduction_l"] for r in ranking]
    band_red = [r["ece_band_width_reduction_ds_m"] for r in ranking]

    y_pos = np.arange(len(ranking))
    bars = ax.barh(y_pos, scores, color=["#94a3b8", "#64748b", "#0284c7", "#0f5c6e"][-len(ranking):], height=0.55)
    for idx, bar in enumerate(bars):
        ax.text(
            bar.get_width() + 0.8,
            bar.get_y() + bar.get_height() / 2.0,
            f"Score {scores[idx]:.1f} (-{vol_red[idx]:.0f} L/d, -{band_red[idx]:.2f} dS/m band)",
            va="center", fontsize=7.3, color="#1e293b",
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(ylabels, fontsize=8.0)
    ax.set_xlim(0, max(scores) * 1.62)
    ax.set_title("(b) Phase C CRN Decision-Sensitivity Ranking (Non-EVPI)")
    ax.set_xlabel("Calculated Decision-Sensitivity Score (Shared CRN Counterfactuals)")
    ax.grid(True, axis="x", alpha=0.25, linestyle=":")

    for a in axes:
        a.spines["top"].set_visible(False)
        a.spines["right"].set_visible(False)

    plt.tight_layout(pad=1.05)
    out_path = OUT_DIR / "fig3_mc_uncertainty_and_sensitivity.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def make_figure_4() -> Path:
    """Live Phase D 365-Day Historical Al Dhafra (Liwa 2025 ERA5) Multi-Policy Simulation."""
    _apply_style()
    res_8k = run_historical_simulation(
        config=HistoricalSimulationConfig(
            baseline_daily_liters=8000.0, ecw_ds_m=2.5, mc_samples=400, seed=42, include_daily_timeline=True
        )
    )
    res_12k_25 = run_historical_simulation(
        config=HistoricalSimulationConfig(
            baseline_daily_liters=12000.0, ecw_ds_m=2.5, mc_samples=400, seed=42, include_daily_timeline=False
        )
    )
    res_12k_12 = run_historical_simulation(
        config=HistoricalSimulationConfig(
            baseline_daily_liters=12000.0, ecw_ds_m=1.2, mc_samples=400, seed=42, include_daily_timeline=True
        )
    )

    tl_25 = res_8k["daily_timeline"]
    tl_12 = res_12k_12["daily_timeline"]
    dates = [datetime.strptime(d["date"], "%Y-%m-%d") for d in tl_25]
    s1_kl = [d["policies"]["crop_only"]["daily_liters"] / 1000.0 for d in tl_25]
    rob_25_kl = [d["policies"]["uncertainty_aware"]["daily_liters"] / 1000.0 for d in tl_25]
    rob_12_kl = [d["policies"]["uncertainty_aware"]["daily_liters"] / 1000.0 for d in tl_12]

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 3.85), dpi=300, gridspec_kw={"width_ratios": [1.35, 1.0]})
    fig.patch.set_facecolor("white")

    # Panel A: 365-day daily irrigation policy trajectories
    ax = axes[0]
    ax.plot(dates, rob_25_kl, color="#0f5c6e", lw=1.45, label="Robust @ ECw=2.5 (3,744.4 m³/yr, -14.51% vs 12 kL/d)")
    ax.plot(dates, rob_12_kl, color="#047857", lw=1.25, ls="-.", label="Robust @ ECw=1.2 (3,441.8 m³/yr, -21.42% vs 12 kL/d)")
    ax.plot(dates, s1_kl, color="#d97706", lw=1.1, alpha=0.9, label="Crop-Only S1 (2,690.0 m³/yr, 365 salt failures)")
    ax.axhline(12.0, color="#6b7280", lw=1.25, ls="--", label="Excess Fixed S0 (12 kL/d = 4,380.0 m³/yr)")
    ax.axhline(8.0, color="#b91c1c", lw=1.25, ls=":", label="Flat Fixed S0 (8 kL/d = 2,920.0 m³/yr, 163 wf / 204 sf)")

    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_title("(a) 2025 Liwa ERA5 Daily Multi-Policy Trajectory (50 Palms)")
    ax.set_xlabel("2025 Calendar Month (Liwa Oasis, 23.16°N 53.81°E, 365 Days)")
    ax.set_ylabel("Daily Applied Volume (kL / day)")
    ax.set_ylim(1.5, 27.8)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=6.7, loc="upper left")

    # Panel B: Seasonal Volume Comparison (Excess Fixed 12 kL/d vs Robust ECw=2.5 vs Robust ECw=1.2 vs Flat 8 kL/d)
    ax = axes[1]
    seasons = ["winter", "spring", "summer", "autumn"]
    s_labels = ["Winter\n(Dec–Feb)", "Spring\n(Mar–May)", "Summer\n(Jun–Aug)", "Autumn\n(Sep–Nov)"]
    v_12k = [res_12k_25["policies"]["fixed_baseline"]["seasonal"][s]["volume_l"] / 1000.0 for s in seasons]
    v_8k = [res_8k["policies"]["fixed_baseline"]["seasonal"][s]["volume_l"] / 1000.0 for s in seasons]
    v_rob_25 = [res_8k["policies"]["uncertainty_aware"]["seasonal"][s]["volume_l"] / 1000.0 for s in seasons]
    v_rob_12 = [res_12k_12["policies"]["uncertainty_aware"]["seasonal"][s]["volume_l"] / 1000.0 for s in seasons]

    x = np.arange(len(seasons))
    w = 0.20
    ax.bar(x - 1.5 * w, v_12k, width=w, color="#94a3b8", label="Excess Fixed (4,380.0 m³)")
    ax.bar(x - 0.5 * w, v_rob_25, width=w, color="#0f5c6e", label="Robust ECw=2.5 (3,744.4 m³)")
    ax.bar(x + 0.5 * w, v_rob_12, width=w, color="#10b981", label="Robust ECw=1.2 (3,441.8 m³)")
    ax.bar(x + 1.5 * w, v_8k, width=w, color="#fca5a5", label="Flat Fixed (2,920.0 m³, fails)")

    ax.set_xticks(x)
    ax.set_xticklabels(s_labels, fontsize=8.0)
    ax.set_title("(b) Seasonal Modeled Volume Allocation (m³ / season)")
    ax.set_ylabel("Seasonal Irrigation Volume (m³)")
    ax.set_ylim(0, 1780)
    ax.grid(True, axis="y", alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=6.8, loc="upper right")

    for a in axes:
        a.spines["top"].set_visible(False)
        a.spines["right"].set_visible(False)

    plt.tight_layout(pad=1.05)
    out_path = OUT_DIR / "fig4_liwa_2025_historical_simulation.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for fn in (make_figure_1, make_figure_2, make_figure_3, make_figure_4):
        p = fn()
        print(f"Generated: {p}")


if __name__ == "__main__":
    main()
