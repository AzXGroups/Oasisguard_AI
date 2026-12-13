from typing import Dict, Optional
from ..models import IrrigationMethod


def leaching_requirement(ecw: float, method: IrrigationMethod | str, thresholds: Dict) -> float:
    """
    Minimum leaching requirement (LR) based on FAO-29 Rev. 1 (Ayers & Westcot, 1985).
    - High-frequency (drip / bubbler): LR = ECw / (2 * max_ECe)
    - Conventional surface / sprinkler (40-30-20-10 uptake): LR = ECw / (5 * ECe_t - ECw)
    """
    if ecw < 0:
        raise ValueError("ECw must be nonnegative")

    resolved_method = method if isinstance(method, IrrigationMethod) else IrrigationMethod(method)
    ece_t = thresholds["ece_t"].value
    ece_max = thresholds["ece_max"].value

    if resolved_method in (IrrigationMethod.drip, IrrigationMethod.bubbler):
        # High-frequency localized irrigation formula (FAO-29 / Keller & Bliesner 1990)
        lr = ecw / (2.0 * ece_max)
    else:
        # Conventional surface/sprinkler 40-30-20-10 uptake formula (Rhoades 1974 / FAO-29)
        denominator = 5.0 * ece_t - ecw
        if denominator <= 0:
            raise ValueError("Infeasible leaching denominator")
        lr = ecw / denominator

    if not 0 <= lr < 1:
        raise ValueError("Infeasible leaching fraction")
    return lr


def fao29_concentration_factor(lf: float) -> Optional[float]:
    """
    FAO-29 Rev. 1 (1985) Table 3 concentration factor X = ECe / ECw under
    steady-state 40-30-20-10 root-zone water extraction.
    Soil-water concentration factors at 0%, 40%, 70%, 90%, 100% cumulative uptake
    are averaged across the 5 depth boundaries and halved for saturated-paste conversion
    (ECe ≈ 0.5 * ECsw).
    """
    if lf is None or lf <= 0 or lf > 1.0:
        return None
    uptake_fractions = (0.0, 0.4, 0.7, 0.9, 1.0)
    soil_water_ratios = [1.0 / (1.0 - u * (1.0 - lf)) for u in uptake_fractions]
    return (sum(soil_water_ratios) / len(soil_water_ratios)) / 2.0


def steady_state_ece(ecw: float, lf: float) -> Optional[float]:
    """
    Screening-level steady-state root-zone ECe estimate (dS/m) using the
    FAO-29 Rev. 1 (1985) Table 3 40-30-20-10 concentration-factor derivation.
    Returns None when leaching fraction lf <= 0 (undefined without drainage).
    """
    if ecw < 0:
        raise ValueError("ECw must be nonnegative")
    factor = fao29_concentration_factor(lf)
    if factor is None:
        return None
    return ecw * factor
