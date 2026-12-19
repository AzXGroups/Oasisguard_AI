"""Generate publication-grade figures from verified FAO-29, FAO-56, Maas-Hoffman,
and Sheets-Hendrickx equations for the OasisGuard AI Scientific Research Dossier.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


OUT_DIR = Path(__file__).resolve().parent.parent / "docs" / "figures"


def fao29_concentration_factor(lf: np.ndarray | float) -> np.ndarray | float:
    """Exact FAO-29 40-30-20-10 five-point root-zone concentration factor X = ECe / ECw."""
    lf_arr = np.asarray(lf, dtype=float)
    f1 = 1.0 - 0.4 * (1.0 - lf_arr)
    f2 = 1.0 - 0.7 * (1.0 - lf_arr)
    f3 = 1.0 - 0.9 * (1.0 - lf_arr)
    f4 = lf_arr
    ec_sw_ratio = 0.2 * (1.0 + 1.0 / f1 + 1.0 / f2 + 1.0 / f3 + 1.0 / f4)
    return 0.5 * ec_sw_ratio


def rough_two_point_factor(lf: np.ndarray | float) -> np.ndarray | float:
    """Unverified two-point approximation (1 + 1/LF)/4 replaced in v2.1/v3."""
    lf_arr = np.asarray(lf, dtype=float)
    return (1.0 + 1.0 / lf_arr) / 4.0


def sheets_hendrickx_ft(temp_c: np.ndarray | float) -> np.ndarray | float:
    """Sheets & Hendrickx (1995) temperature correction factor to 25 C."""
    t = np.asarray(temp_c, dtype=float)
    return 0.4470 + 1.4034 * np.exp(-t / 26.815)


def make_figure_1() -> Path:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Noto Sans", "DejaVu Sans"],
        "font.size": 9.5,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.5,
    })

    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.6), dpi=300)
    fig.patch.set_facecolor("white")

    # Panel A: FAO-29 Concentration Factor X(LF)
    ax = axes[0]
    lf = np.linspace(0.05, 0.40, 200)
    x_exact = fao29_concentration_factor(lf)
    x_rough = rough_two_point_factor(lf)
    fao_pts_lf = np.array([0.05, 0.10, 0.15, 0.20, 0.30])
    fao_pts_x = np.array([3.2, 2.1, 1.5, 1.3, 1.0])

    ax.plot(lf, x_exact, color="#0f5c6e", lw=2.2, label="FAO-29 40-30-20-10 exact")
    ax.plot(lf, x_rough, color="#b45309", lw=1.6, ls="--", label="2-point approx. (1+1/LF)/4")
    ax.scatter(fao_pts_lf, fao_pts_x, color="#0f5c6e", zorder=5, s=28, label="FAO-29 Table 3 values")
    ax.set_title("(a) Root-Zone Concentration Factor")
    ax.set_xlabel("Leaching Fraction (LF)")
    ax.set_ylabel("Concentration Factor X = ECe / ECw")
    ax.set_xlim(0.04, 0.41)
    ax.set_ylim(0.5, 5.6)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=7.8, loc="upper right")

    # Panel B: Maas-Hoffman (1977) / FAO-29 Date Palm Salt Tolerance & FAO-56 Ks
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
                    xytext=xy_off, fontsize=7.5, color="#1f2937")

    ax.set_title("(b) Date Palm Tolerance (Maas-Hoffman)")
    ax.set_xlabel("Root-Zone Saturation Extract ECe (dS/m)")
    ax.set_ylabel("Relative Potential / Ks x 100 (%)")
    ax.set_xlim(0, 26)
    ax.set_ylim(0, 108)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=7.5, loc="lower left")

    # Panel C: Sheets & Hendrickx (1995) Temperature Standardization Factor f_T
    ax = axes[2]
    temps = np.linspace(10, 50, 200)
    ft_sh = sheets_hendrickx_ft(temps)
    ft_lin = 1.0 / (1.0 + 0.02 * (temps - 25.0))
    ax.plot(temps, ft_sh, color="#0f5c6e", lw=2.2, label="Sheets & Hendrickx (1995)")
    ax.plot(temps, ft_lin, color="#6b7280", lw=1.5, ls="--", label="Linear 2%/C approx.")
    ax.axvline(25.0, color="#374151", lw=0.9, ls=":")
    ax.axhline(1.0, color="#374151", lw=0.9, ls=":")
    ax.scatter([25.0, 40.0], [sheets_hendrickx_ft(25.0), sheets_hendrickx_ft(40.0)],
               color="#991b1b", s=28, zorder=5)
    ax.annotate("UAE summer topsoil\n40 C -> fT = 0.763", (40.0, float(sheets_hendrickx_ft(40.0))),
                textcoords="offset points", xytext=(-78, -26), fontsize=7.6,
                arrowprops=dict(arrowstyle="->", color="#991b1b", lw=0.8))
    ax.set_title("(c) EC25 Temperature Factor fT")
    ax.set_xlabel("Soil / Water Temperature T (C)")
    ax.set_ylabel("Correction Factor fT (EC25 = ECt x fT)")
    ax.set_xlim(10, 50)
    ax.set_ylim(0.55, 1.45)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=7.6, loc="upper right")

    for a in axes:
        a.spines["top"].set_visible(False)
        a.spines["right"].set_visible(False)

    plt.tight_layout(pad=1.1)
    out_path = OUT_DIR / "fig1_salinity_physics.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def make_figure_2() -> Path:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Noto Sans", "DejaVu Sans"],
        "font.size": 9.5,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.5,
    })

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.8), dpi=300)
    fig.patch.set_facecolor("white")

    # Golden case parameters: A = 10,000 m2 (e.g. 100 palms), ET0 = 8 mm/d, Kc = 0.9 -> ETc = 7.2 mm
    # Ea = 0.90 -> base applied without leaching = 80,000 L/d = 80 kL/d
    etc_mm = 7.2
    area_m2 = 10_000.0
    ea = 0.90
    lf = np.linspace(0.05, 0.45, 250)
    gross_kl = (etc_mm * area_m2 / (ea * (1.0 - lf))) / 1000.0

    # Left panel: Golden Case ECw = 6 dS/m Trade-Off Frontier
    ax = axes[0]
    ecw_6 = 6.0
    ece_6 = fao29_concentration_factor(lf) * ecw_6

    ax.axhspan(0, 4.0, color="#dcfce7", alpha=0.6, label="Low risk (<4.0 dS/m)")
    ax.axhspan(4.0, 6.8, color="#fef3c7", alpha=0.7, label="Moderate (4.0–6.8 dS/m)")
    ax.axhspan(6.8, 22.0, color="#fee2e2", alpha=0.5, label="High (>=6.8 dS/m)")

    ax.plot(gross_kl, ece_6, color="#0f5c6e", lw=2.5, label="Steady-state frontier (ECw = 6 dS/m)")

    # Candidate markers
    # S1: LF ~ 0.05 minimal incidental leaching (84.2 kL/d)
    lf_s1 = 0.05
    kl_s1 = (etc_mm * area_m2 / (ea * (1.0 - lf_s1))) / 1000.0
    ece_s1 = float(fao29_concentration_factor(lf_s1) * ecw_6)

    # S2 target 90% yield (ECe_t = 6.8): LR = 6 / (5*6.8 - 6) = 6 / 28 = 0.214
    lf_s2_90 = 6.0 / (5.0 * 6.8 - 6.0)
    kl_s2_90 = (etc_mm * area_m2 / (ea * (1.0 - lf_s2_90))) / 1000.0
    ece_s2_90 = float(fao29_concentration_factor(lf_s2_90) * ecw_6)

    # S2 surface 100% threshold LR = 6 / (20 - 6) = 0.4286
    lf_s2_100 = 6.0 / 14.0
    kl_s2_100 = (etc_mm * area_m2 / (ea * (1.0 - lf_s2_100))) / 1000.0
    ece_s2_100 = float(fao29_concentration_factor(lf_s2_100) * ecw_6)

    # S0 fixed over-irrigation example: 115 kL/d -> implied LF = 1 - 80/115 = 0.304
    kl_s0 = 115.0
    lf_s0 = 1.0 - 80.0 / kl_s0
    ece_s0 = float(fao29_concentration_factor(lf_s0) * ecw_6)

    pts = [
        ("S1 Near-ET Only\n(LF=0.05)", kl_s1, ece_s1, "#b91c1c", (10, -12)),
        ("S2a (LR for 6.8 dS/m,\nLF=0.21)", kl_s2_90, ece_s2_90, "#b45309", (-18, -36)),
        ("S0 Fixed Schedule\n(115 kL/d, LF=0.30)", kl_s0, ece_s0, "#1f2937", (8, 16)),
        ("S2b Conservative LR\n(LF=0.43)", kl_s2_100, ece_s2_100, "#047857", (-52, -30)),
    ]
    for label, x_p, y_p, col, offset in pts:
        ax.scatter([x_p], [y_p], color=col, s=42, zorder=6)
        ax.annotate(label, (x_p, y_p), textcoords="offset points", xytext=offset,
                    fontsize=7.5, fontweight="bold", color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.7, alpha=0.7))

    ax.set_title("(a) Water–Salinity Frontier (ECw = 6 dS/m, Golden Case)")
    ax.set_xlabel("Gross Daily Irrigation Applied (kL / day for 1 ha)")
    ax.set_ylabel("Screening Steady-State Root-Zone ECe (dS/m)")
    ax.set_xlim(80, 150)
    ax.set_ylim(0, 21.5)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=7.6, loc="upper right")

    # Right panel: Multi-salinity comparison (Al-Muaini 2019a 5 vs 15 dS/m & FAO-29 2.7 dS/m)
    ax = axes[1]
    for ecw_val, col, lbl in [
        (2.7, "#047857", "ECw = 2.7 dS/m (FAO-29 ref.)"),
        (5.0, "#0f5c6e", "ECw = 5.0 dS/m (Al-Muaini S1)"),
        (10.0, "#b45309", "ECw = 10.0 dS/m (Brackish)"),
        (15.0, "#991b1b", "ECw = 15.0 dS/m (Al-Muaini S3)"),
    ]:
        ax.plot(lf, fao29_concentration_factor(lf) * ecw_val, color=col, lw=2.1, label=lbl)

    ax.axhline(4.0, color="#047857", lw=1.1, ls="--")
    ax.axhline(6.8, color="#b45309", lw=1.1, ls="--")
    ax.axhline(10.9, color="#991b1b", lw=1.1, ls=":")
    ax.text(0.44, 2.8, "100% (4.0)", fontsize=7.4, ha="right", color="#047857")
    ax.text(0.44, 7.2, "90% (6.8)", fontsize=7.4, ha="right", color="#b45309")
    ax.text(0.44, 11.3, "75% (10.9)", fontsize=7.4, ha="right", color="#991b1b")

    ax.set_title("(b) Feasibility Across Groundwater Salinities")
    ax.set_xlabel("Achieved Leaching Fraction (LF)")
    ax.set_ylabel("Screening Steady-State ECe (dS/m)")
    ax.set_xlim(0.05, 0.45)
    ax.set_ylim(0, 34)
    ax.grid(True, alpha=0.25, linestyle=":")
    ax.legend(frameon=True, fontsize=7.6, loc="upper right")

    for a in axes:
        a.spines["top"].set_visible(False)
        a.spines["right"].set_visible(False)

    plt.tight_layout(pad=1.1)
    out_path = OUT_DIR / "fig2_tradeoff_frontier.png"
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p1 = make_figure_1()
    p2 = make_figure_2()
    print(f"Generated: {p1}")
    print(f"Generated: {p2}")


if __name__ == "__main__":
    main()
