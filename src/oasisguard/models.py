from enum import Enum
from typing import Optional, List, Literal, Dict
from pydantic import BaseModel, Field
from datetime import datetime

class ProvenanceTag(str, Enum):
    measured_lab = "measured_lab"
    measured_sensor = "measured_sensor"
    grower_manual = "grower_manual"
    open_meteo_api = "open_meteo_api"
    open_meteo_cache = "open_meteo_cache"
    demo_synthetic = "demo_synthetic"
    modeled_rule = "modeled_rule"
    modeled_ml_experimental = "modeled_ml_experimental"
    modeled_ml_validated = "modeled_ml_validated"

class ECType(str, Enum):
    ECw = "ECw"
    ECe = "ECe"
    EC_bulk = "EC_bulk"

class IrrigationMethod(str, Enum):
    drip = "drip"
    bubbler = "bubbler"
    flood_basin = "flood_basin"
    sprinkler = "sprinkler"

class ThresholdEntry(BaseModel):
    key: str
    value: float
    unit: str
    source_ref: str
    verified: bool
    note: Optional[str] = None

class WeatherRecord(BaseModel):
    date: str
    et0_mm: float
    rainfall_mm: Optional[float] = None
    temp_max_c: Optional[float] = None
    temp_min_c: Optional[float] = None
    provenance: ProvenanceTag
    fetched_at: datetime = Field(default_factory=datetime.utcnow)

class SalinityReading(BaseModel):
    reading_id: str
    farm_id: str
    timestamp: Optional[datetime] = None
    ec_value_ds_m: float
    ec_type: ECType
    depth_cm: Optional[float] = None
    sensor_id: Optional[str] = None
    moisture_pct: Optional[float] = None
    temperature_c: Optional[float] = None
    temperature_corrected: bool = False
    calibration_note: Optional[str] = None
    provenance: ProvenanceTag
    is_simulated: bool = False

class SaltRiskLevel(str, Enum):
    insufficient_evidence = "insufficient_evidence"
    low = "low"
    moderate = "moderate"
    high = "high"

class SaltRiskAssessment(BaseModel):
    level: SaltRiskLevel
    ece_projected_ds_m: Optional[float] = None
    lr: Optional[float] = None
    lf: Optional[float] = None
    fired_rules: List[str] = []
    fired_rule_keys: List[Dict[str, object]] = []
    evidence_used: List[str] = []
    missing_evidence: List[str] = []
    expert_review_required: bool = False

class Schedule(BaseModel):
    schedule_id: str  # S0, S1, S2, S3
    name_key: str
    daily_liters: float
    lr_used: float
    lf_assumed: float
    provenance: ProvenanceTag

class ScenarioComparison(BaseModel):
    baseline_id: str
    candidate_id: str
    daily_liters_baseline: float
    daily_liters_candidate: float
    water_saving_pct: Optional[float]
    risk: SaltRiskAssessment
    per_palm_liters: Optional[float]
    unverified_constants: List[str] = []
    assumptions: List[str] = []
    limitations: List[str] = []
