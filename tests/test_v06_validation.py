from datetime import datetime, timedelta, timezone
import json
import math

import pytest

from oasisguard.agronomy.et0_fallback import hargreaves_et0
from oasisguard.agronomy.leaching import (
    fao29_concentration_factor,
    leaching_requirement,
    steady_state_ece,
)
from oasisguard.agronomy.salinity_rules import assess_salt_risk
from oasisguard.config import load_thresholds
from oasisguard.decision.report import build_report, render_report
from oasisguard.decision.scenarios import build_candidates, compare_scenarios
from oasisguard.i18n import get_translations, t
from oasisguard.models import ECType, IrrigationMethod, ProvenanceTag, SalinityReading
from oasisguard.validation.processor import temp_correct_ec25, to_ds_per_m, validate_reading


def test_fao29_table4_thresholds_verified():
    th = load_thresholds()
    assert th["ece_t"].value == 4.0 and th["ece_t"].verified is True
    assert th["ece_90"].value == 6.8 and th["ece_90"].verified is True
    assert th["ece_75"].value == 10.9 and th["ece_75"].verified is True
    assert th["ece_50"].value == 17.9 and th["ece_50"].verified is True
    assert th["ece_max"].value == 32.0 and th["ece_max"].verified is True
    assert th["ecw_threshold"].value == 2.7 and th["ecw_threshold"].verified is True
    assert th["salt_slope_b"].value == 3.6 and th["salt_slope_b"].verified is True
    assert "Table 4" in th["ece_t"].source_ref
    # Operational defaults must remain marked unverified
    assert th["effective_rain_threshold"].verified is False
    assert th["default_application_efficiency"].verified is False
    assert th["recency_window_days"].verified is False


def test_fao29_table3_concentration_factors_match_reference():
    # FAO-29 Rev. 1 (1985), Table 3 concentration factors X = ECe / ECw
    published = [
        (0.05, 3.2),
        (0.10, 2.1),
        (0.15, 1.6),
        (0.20, 1.3),
        (0.25, 1.2),
        (0.30, 1.0),
        (0.40, 0.9),
        (0.50, 0.8),
    ]
    for lf, expected_x in published:
        computed_x = fao29_concentration_factor(lf)
        assert computed_x is not None
        assert abs(computed_x - expected_x) <= 0.06, f"LF={lf}: {computed_x:.3f} vs {expected_x}"


def test_hand_calculated_golden_worked_example():
    """
    Independent hand calculation:
    A = 10,000 m2, ET0 = 8 mm/d, Kc = 0.9, Pe = 0, Ea = 90%, ECw = 6 dS/m.
    ETc = 7.2 mm -> S1 = 7.2 / 0.9 * 10,000 = 80,000 L/day.
    Surface LR = 6 / (5*4 - 6) = 6/14 = 0.428571 -> S2 = 80,000 / (1 - 6/14) = 140,000 L/day.
    Drip LR = 6 / (2*32) = 6/64 = 0.09375 -> S2 = 80,000 / (1 - 0.09375) = 88,275.862 L/day.
    """
    th = load_thresholds()
    surface_farm = {
        "area_m2": 10000.0,
        "tree_count": 100,
        "irrigation_efficiency": 90.0,
        "baseline_daily_liters": 100000.0,
        "irrigation_method": IrrigationMethod.flood_basin,
        "net_demand_l": 72000.0,
    }
    s_cands = build_candidates(surface_farm, 8.0, 0.9, 0.0, 90.0, 6.0, th)
    s1 = next(c for c in s_cands if c.schedule_id == "S1")
    s2 = next(c for c in s_cands if c.schedule_id == "S2")
    assert math.isclose(s1.daily_liters, 80000.0, rel_tol=1e-6)
    assert math.isclose(s2.lr_used, 6.0 / 14.0, rel_tol=1e-6)
    assert math.isclose(s2.daily_liters, 140000.0, rel_tol=1e-6)

    drip_farm = dict(surface_farm, irrigation_method=IrrigationMethod.drip)
    d_cands = build_candidates(drip_farm, 8.0, 0.9, 0.0, 90.0, 6.0, th)
    d_s2 = next(c for c in d_cands if c.schedule_id == "S2")
    assert math.isclose(d_s2.lr_used, 6.0 / 64.0, rel_tol=1e-6)
    assert math.isclose(d_s2.daily_liters, 80000.0 / (1.0 - 6.0 / 64.0), rel_tol=1e-6)


def test_hand_calculated_hargreaves_and_ec25():
    # EC25: 5.5 / (1 + 0.02 * (35 - 25)) = 5.5 / 1.2 = 4.583333...
    assert math.isclose(temp_correct_ec25(5.5, 35.0), 5.5 / 1.2, rel_tol=1e-6)
    assert math.isclose(to_ds_per_m(2500.0, "µS/cm"), 2.5, rel_tol=1e-6)
    assert math.isclose(to_ds_per_m(3.2, "mS/cm"), 3.2, rel_tol=1e-6)

    # Hargreaves-Samani at lat=23.13, doy=172 (summer solstice), Tmax=42, Tmin=26
    # Independent check: Ra_mj ~ 40.37 MJ/m2/day -> Ra_mm ~ 16.48 mm/day
    # ET0 = 0.0023 * 16.48 * (34 + 17.8) * sqrt(16) = 7.85 mm/day
    et0 = hargreaves_et0(42.0, 26.0, 23.13, 172)
    assert 7.5 < et0 < 8.3


def test_recommendations_withheld_when_evidence_or_constraints_insufficient():
    th = load_thresholds()
    now = datetime.now(timezone.utc)

    # 1. Uncalibrated EC_bulk only -> insufficient_evidence + expert review
    bulk_only = [
        SalinityReading(
            reading_id="b1",
            farm_id="f1",
            timestamp=now,
            ec_value_ds_m=3.0,
            ec_type=ECType.EC_bulk,
            provenance=ProvenanceTag.measured_sensor,
        )
    ]
    res_bulk = assess_salt_risk({"irrigation_efficiency": 85.0}, bulk_only, None, 6000.0, 5000.0, th, now=now)
    assert res_bulk.level == "insufficient_evidence"
    assert res_bulk.expert_review_required is True

    # 2. Stale ECe (> 30 days) with no ECw -> insufficient_evidence
    stale_ece = [
        SalinityReading(
            reading_id="e_old",
            farm_id="f1",
            timestamp=now - timedelta(days=45),
            ec_value_ds_m=3.0,
            ec_type=ECType.ECe,
            provenance=ProvenanceTag.measured_lab,
        )
    ]
    res_stale = assess_salt_risk({"irrigation_efficiency": 85.0}, stale_ece, None, 6000.0, 5000.0, th, now=now)
    assert res_stale.level == "insufficient_evidence"
    assert "stale_ece_readings" in res_stale.missing_evidence

    # 3. High measured ECe without ECw -> high risk + expert review
    high_ece = [
        SalinityReading(
            reading_id="e_high",
            farm_id="f1",
            timestamp=now - timedelta(days=2),
            ec_value_ds_m=7.5,
            ec_type=ECType.ECe,
            provenance=ProvenanceTag.measured_lab,
        )
    ]
    res_high = assess_salt_risk({"irrigation_efficiency": 85.0}, high_ece, None, 6000.0, 5000.0, th, now=now)
    assert res_high.level == "high"
    assert res_high.expert_review_required is True

    # 4. H2 trade-off: cutting water and raising modeled ECe triggers expert review
    farm = {
        "area_m2": 1000.0,
        "tree_count": 50,
        "irrigation_efficiency": 85.0,
        "baseline_daily_liters": 9000.0,
        "irrigation_method": IrrigationMethod.flood_basin,
        "net_demand_l": 5400.0,
    }
    cands = build_candidates(farm, 6.0, 0.9, 0.0, 85.0, 2.5, th)
    s0, s2 = cands[0], cands[2]
    comp = compare_scenarios(s0, s2, farm, [], 2.5, th)
    assert comp.daily_liters_candidate < comp.daily_liters_baseline
    assert comp.risk.expert_review_required is True
    assert len(comp.unverified_constants) >= 1


def test_validate_reading_temperature_and_bulk_warning():
    r = SalinityReading(
        reading_id="r1",
        farm_id="f1",
        timestamp=datetime.now(timezone.utc),
        ec_value_ds_m=4.4,
        ec_type=ECType.EC_bulk,
        temperature_c=30.0,
        provenance=ProvenanceTag.measured_sensor,
    )
    cleaned, issues = validate_reading(r)
    assert cleaned.temperature_corrected is True
    assert math.isclose(cleaned.ec_value_ds_m, 4.4 / 1.1, rel_tol=1e-6)
    assert any(i.severity == "warning" for i in issues)


def test_i18n_en_ar_key_parity_and_non_empty():
    en = get_translations("en")
    ar = get_translations("ar")

    def flatten(d, prefix=""):
        out = {}
        for k, v in d.items():
            path = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict):
                out.update(flatten(v, path))
            else:
                out[path] = v
        return out

    en_flat = flatten(en)
    ar_flat = flatten(ar)
    assert set(en_flat.keys()) == set(ar_flat.keys())
    for k in en_flat:
        assert isinstance(en_flat[k], str) and en_flat[k].strip() != "", f"Empty EN key: {k}"
        assert isinstance(ar_flat[k], str) and ar_flat[k].strip() != "", f"Empty AR key: {k}"
    assert t("pages.overview", lang="ar") == "نظرة عامة"


def test_report_hash_reproducibility_and_formats():
    inputs = {"area_m2": 1000, "et0_mm_per_day": 6.0, "kc": 0.9}
    profile = {"name": "Demo Block", "origin": "synthetic_demonstration"}
    analysis = {
        "crop": {"gross_volume_l_per_day": 6352.9},
        "v04_optimization": {
            "recommended_candidate_id": None,
            "warning": "Review required",
            "comparisons": [
                {
                    "baseline_id": "S0",
                    "candidate_id": "S2",
                    "daily_liters_baseline": 8000.0,
                    "daily_liters_candidate": 6610.7,
                    "per_palm_liters": 132.2,
                    "water_saving_pct": 17.4,
                    "risk": {
                        "level": "high",
                        "lf": 0.039,
                        "ece_projected_ds_m": 9.8,
                        "expert_review_required": True,
                        "fired_rules": ["Projected ECe high."],
                        "fired_rule_keys": [{"key": "rule_ece_ss_high", "params": {"ece_ss": 9.8, "ece_90": 6.8}}],
                    },
                    "assumptions": ["Steady state"],
                    "limitations": ["Not verified water savings"],
                }
            ],
        },
        "limitations": ["Advisory only"],
    }
    b1 = build_report(profile, analysis, inputs, lang="en")
    b2 = build_report(profile, analysis, inputs, lang="ar")
    assert b1.input_hash == b2.input_hash
    assert len(b1.input_hash) == 64

    html_ar = render_report(b2, "html", lang="ar").decode("utf-8")
    assert 'dir="rtl"' in html_ar
    md_en = render_report(b1, "md", lang="en").decode("utf-8")
    assert b1.input_hash in md_en
    json_data = json.loads(render_report(b1, "json", lang="en").decode("utf-8"))
    assert json_data["input_hash"] == b1.input_hash
    csv_text = render_report(b1, "csv", lang="en").decode("utf-8-sig")
    assert "S2" in csv_text
