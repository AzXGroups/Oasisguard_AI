from oasisguard.config import load_thresholds
from oasisguard.agronomy.leaching import steady_state_ece, leaching_requirement
from oasisguard.decision.scenarios import build_candidates, compare_scenarios
from oasisguard.models import IrrigationMethod
import pytest

def profile():
    return dict(area_m2=1000, tree_count=50, irrigation_efficiency=80, baseline_daily_liters=8000, net_demand_l=4000)

def test_effective_rain_not_subtracted_twice():
    c=build_candidates(profile(),6,1,2,80,2.5,load_thresholds())
    assert c[1].daily_liters == 5000

def test_application_losses_not_drainage():
    c=build_candidates(profile(),6,1,2,80,2.5,load_thresholds())
    r=compare_scenarios(c[0],c[1],profile(),[],2.5,load_thresholds())
    assert r.risk.lf == 0
    assert r.risk.level == "high"
    assert r.risk.ece_projected_ds_m is None

def test_undefined_zero_leaching():
    assert steady_state_ece(2.5,0) is None

def test_infeasible_leaching():
    with pytest.raises(ValueError):
        leaching_requirement(25,IrrigationMethod.flood_basin,load_thresholds())
