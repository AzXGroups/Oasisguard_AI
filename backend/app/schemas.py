"""Request and response models. OpenAPI is generated from these types."""

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.domain.irrigation import LeachingMethod
from app.domain.salinity import MeasurementKind
from oasisguard.models import IrrigationMethod


class Origin(str, Enum):
    measured = "measured"
    weather_model = "weather_model"
    synthetic_demonstration = "synthetic_demonstration"
    simulated_telemetry = "simulated_telemetry"
    predicted = "predicted"
    calculated = "calculated"


class LeachingInput(BaseModel):
    method: LeachingMethod
    ecw_ds_m: float = Field(ge=0, description="Irrigation-water electrical conductivity, dS/m. Not soil ECe.")
    target_ece_ds_m: float = Field(gt=0, description="Root-zone ECe used in the leaching equation, dS/m. Not a universal crop standard.")
    ecw_origin: Origin


class SalinityInput(BaseModel):
    kind: MeasurementKind
    value_ds_m: float = Field(ge=0)
    origin: Origin
    measured_at: datetime | None = Field(
        default=None,
        description="Actual UTC or timezone-aware measurement timestamp. Omitted timestamps are never fabricated as 'now'.",
    )
    ece_alert_ds_m: float | None = Field(default=None, gt=0)
    ecw_alert_ds_m: float | None = Field(default=None, gt=0)
    previous_ece_ds_m: float | None = Field(default=None, ge=0)
    caution_on_ece_increase: bool = True

    @model_validator(mode="after")
    def kind_specific_fields(self) -> "SalinityInput":
        if self.kind is not MeasurementKind.ece and self.previous_ece_ds_m is not None:
            raise ValueError("previous_ece_ds_m applies only to saturated-paste ECe readings.")
        if self.kind is MeasurementKind.ece and self.ece_alert_ds_m is None:
            raise ValueError("Saturated-paste ECe readings require ece_alert_ds_m.")
        return self


class UncertaintyInput(BaseModel):
    """Optional configuration for reproducible vectorized Monte Carlo uncertainty screening."""

    enabled: bool = True
    n_samples: int = Field(default=1000, ge=100, le=20000)
    seed: int = Field(default=42, ge=0, le=2_147_483_647)
    ecw_rel_std: float = Field(default=0.15, ge=0.0, le=0.5)
    et0_rel_std: float = Field(default=0.12, ge=0.0, le=0.5)
    kc_half_width: float = Field(default=0.10, ge=0.0, le=0.5)
    eff_minus: float = Field(default=7.5, ge=0.0, le=30.0)
    eff_plus: float = Field(default=5.0, ge=0.0, le=20.0)
    min_satisfaction_fraction: float = Field(default=0.85, ge=0.5, le=1.0)
    max_water_failure_fraction: float = Field(default=0.05, ge=0.0, le=0.5)


class AnalysisRequest(BaseModel):
    tree_count: int | None = Field(default=None, gt=0)
    area_m2: float = Field(gt=0)
    et0_mm_per_day: float = Field(ge=0)
    et0_origin: Origin
    kc: float = Field(ge=0, description="Single crop coefficient supplied by the user. Not assigned by this service.")
    kc_origin: Origin
    efficiency_percent: float = Field(gt=0, le=100)
    effective_rain_mm_per_day: float = Field(ge=0)
    rain_origin: Origin
    reported_irrigation_l_per_day: float | None = Field(default=None, ge=0)
    reported_irrigation_origin: Origin | None = None
    irrigation_method: IrrigationMethod = IrrigationMethod.drip
    leaching: LeachingInput | None = None
    salinity: SalinityInput | None = None
    drainage_evidence_confirmed: bool = Field(
        default=False,
        description="Whether site subsurface drainage conditions have been explicitly confirmed in the field. Defaults to False (unmeasured).",
    )
    uncertainty: UncertaintyInput | None = Field(
        default=None,
        description="Optional Monte Carlo uncertainty screening configuration (assumed, uncalibrated distributions).",
    )
    scenario_id: str | None = None
    scenario_origin: Origin = Origin.measured

    @model_validator(mode="after")
    def reported_origin_required(self) -> "AnalysisRequest":
        if self.reported_irrigation_l_per_day is not None and self.reported_irrigation_origin is None:
            raise ValueError("reported_irrigation_origin is required when a reported volume is supplied.")
        return self


class FarmCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    notes: str = Field(default="", max_length=500)
    area_m2: float = Field(gt=0)
    tree_count: int | None = Field(default=None, gt=0)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    origin: Origin
    ece_alert_ds_m: float = Field(gt=0)
    ecw_alert_ds_m: float | None = Field(default=None, gt=0)
    caution_on_ece_increase: bool = True
    preferred_kc: float | None = Field(default=None, ge=0)
    preferred_efficiency_percent: float | None = Field(default=None, gt=0, le=100)
    irrigation_method: IrrigationMethod | None = None
    baseline_daily_liters: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def coordinates_and_origin(self) -> "FarmCreate":
        if (self.latitude is None) ^ (self.longitude is None):
            raise ValueError("Latitude and longitude must be supplied together.")
        if self.origin is Origin.calculated:
            raise ValueError("A farm record cannot be labeled calculated. Calculated is reserved for model outputs.")
        return self


class FarmUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    notes: str | None = Field(default=None, max_length=500)
    area_m2: float | None = Field(default=None, gt=0)
    tree_count: int | None = Field(default=None, gt=0)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    clear_coordinates: bool = False
    origin: Origin | None = None
    ece_alert_ds_m: float | None = Field(default=None, gt=0)
    ecw_alert_ds_m: float | None = Field(default=None, gt=0)
    clear_ecw_alert: bool = False
    caution_on_ece_increase: bool | None = None
    preferred_kc: float | None = Field(default=None, ge=0)
    preferred_efficiency_percent: float | None = Field(default=None, gt=0, le=100)
    irrigation_method: IrrigationMethod | None = None
    baseline_daily_liters: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def origin_not_calculated(self) -> "FarmUpdate":
        if self.origin is Origin.calculated:
            raise ValueError("A farm record cannot be labeled calculated.")
        return self


class FarmMeasurementCreate(BaseModel):
    """Longitudinal dated salinity measurement row (strictly forbids storing calculated model outputs or conflating ec_bulk with lab ece)."""

    measurement_kind: MeasurementKind
    value_ds_m: float = Field(ge=0, le=60.0)
    temperature_c: float | None = Field(default=None, ge=0.0, le=60.0)
    measured_at: datetime = Field(
        description="Explicit ISO-8601 timestamp when the water/soil sample was taken (never fabricated by the server)."
    )
    origin: Literal["measured", "synthetic_demonstration"] = "measured"
    notes: str = Field(default="", max_length=400)


class CopilotTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class CopilotChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1500)
    lang: Literal["en", "ar"] = "en"
    audience: Literal["farmer", "expert"] = "expert"
    analysis: AnalysisRequest
    farm_profile: dict | None = None
    weather_meta: dict | None = None
    dashboard_context: dict | None = None
    history: list[CopilotTurn] = Field(default_factory=list, max_length=16)
    offline_only: bool = False


class TtsSynthesizeRequest(BaseModel):
    """On-demand natural speech synthesis request with explicit private-farm consent gate, content kind, and selectable prebuilt voice."""

    text: str = Field(min_length=1, max_length=1500)
    lang: Literal["en", "ar"] = "en"
    voice_name: Literal["Charon", "Aoede", "Sulafat"] | None = None
    source_kind: Literal["synthetic_demo", "private_farm"] = "synthetic_demo"
    content_kind: Literal["voice_preview", "demo_summary", "dynamic_answer"] = "demo_summary"
    external_tts_consent: bool = False


class TtsPreviewRequest(BaseModel):
    """Short cached voice preview request for comparing prebuilt Gemini advisor voices."""

    lang: Literal["en", "ar"] = "en"
    voice_name: Literal["Charon", "Aoede", "Sulafat"] = "Charon"


class ReportExportRequest(BaseModel):
    """Export a deterministic SHA-256 hash-stamped scenario comparison or farm summary report."""

    analysis: AnalysisRequest
    farm_profile: dict | None = None
    weather_meta: dict | None = None
    lang: Literal["en", "ar"] = "en"
    fmt: Literal["html", "md", "json", "csv"] = "html"
    style: Literal["farmer", "expert"] = "farmer"
    telemetry_stale: bool = False
    telemetry_stale_note: str | None = None


class HistoricalSimulationRequest(BaseModel):
    """Request parameters for Phase D historical Al Dhafra multi-policy simulation."""

    area_m2: float = Field(default=1000.0, gt=0)
    tree_count: int = Field(default=50, gt=0)
    kc: float = Field(default=0.9, ge=0, le=2.0)
    effective_rain_mm_per_day: float = Field(default=0.0, ge=0)
    efficiency_percent: float = Field(default=85.0, gt=0, le=100)
    baseline_daily_liters: float = Field(default=8000.0, ge=0)
    ecw_ds_m: float = Field(default=2.5, ge=0)
    irrigation_method: IrrigationMethod = IrrigationMethod.drip
    farm_parameters_origin: Literal["synthetic_demonstration", "measured"] = "synthetic_demonstration"
    drainage_evidence_confirmed: bool = False
    has_recent_lab_ece: bool = False
    mc_samples: int = Field(default=400, ge=100, le=5000)
    seed: int = Field(default=42, ge=0, le=2_147_483_647)
    min_satisfaction_fraction: float = Field(default=0.85, ge=0.5, le=1.0)
    max_water_failure_fraction: float = Field(default=0.05, ge=0.0, le=0.5)
    include_daily_timeline: bool = True
    include_visual_farm_frames: bool = False
    include_transient_salt_balance: bool = False
    initial_root_zone_ece_ds_m: float = Field(default=2.0, ge=0.0, le=30.0)
    root_zone_water_capacity_mm: float = Field(default=180.0, gt=20.0, le=600.0)


class VirtualStationControlRequest(BaseModel):
    """Control payload for the deterministic Virtual Field Station simulator."""

    action: Literal["start", "pause", "reset", "step", "set_scenario"]
    scenario: Literal["normal", "excess_irrigation", "high_salinity", "sensor_failure"] | None = None
    seed: int | None = Field(default=None, ge=0, le=2_147_483_647)


class VirtualStationAnalyzeRequest(BaseModel):
    """Bridge valid simulated Virtual Field Station telemetry into the existing FastAPI analysis pipeline."""

    area_m2: float = Field(default=1000.0, gt=0)
    tree_count: int | None = Field(default=50, gt=0)
    et0_mm_per_day: float = Field(default=6.0, ge=0)
    et0_origin: Origin = Origin.synthetic_demonstration
    kc: float = Field(default=0.9, ge=0, le=2.0)
    kc_origin: Origin = Origin.synthetic_demonstration
    efficiency_percent: float = Field(default=85.0, gt=0, le=100)
    effective_rain_mm_per_day: float = Field(default=0.0, ge=0)
    rain_origin: Origin = Origin.synthetic_demonstration
    irrigation_method: IrrigationMethod = IrrigationMethod.drip
    ecw_alert_ds_m: float | None = Field(default=2.7, gt=0)
    drainage_evidence_confirmed: bool = False
    uncertainty: UncertaintyInput | None = None
    telemetry_override: dict | None = Field(
        default=None,
        description="Optional explicit telemetry frame for deterministic validation/regression testing.",
    )


class AnonymousFeedbackCreate(BaseModel):
    """Strictly anonymous usability feedback (no names, emails, or personal identifiers)."""

    participant_role: Literal["grower", "agronomist", "student_reviewer", "other"]
    device_type: Literal["desktop", "mobile", "tablet"]
    ease_of_use: int = Field(ge=1, le=5)
    task_completion: Literal["all", "most", "some", "exploring"]
    clarity_of_results: int = Field(ge=1, le=5)
    assistant_used: Literal["yes", "no"] = "no"
    assistant_quality: int | None = Field(default=None, ge=1, le=5)
    what_was_useful: str = Field(min_length=5, max_length=1000)
    no_issues_encountered: bool = False
    encountered_issues: str = Field(default="", max_length=1000)
    improvement_suggestions: str = Field(default="", max_length=1000)
    workspace: Literal["Farm Dashboard", "Advanced Analytics"] = "Farm Dashboard"
    lang: Literal["en", "ar"] = "en"

    @model_validator(mode="after")
    def validate_feedback_rules(self) -> "AnonymousFeedbackCreate":
        self.what_was_useful = self.what_was_useful.strip()
        if len(self.what_was_useful) < 5:
            raise ValueError(
                "Please provide a brief written response (at least 5 characters) describing what you learned or found useful."
            )
        if self.assistant_used == "yes" and self.assistant_quality is None:
            raise ValueError("AI Assistant quality rating (1-5) is required when you tested the AI Assistant.")
        if self.assistant_used == "no":
            self.assistant_quality = None
        self.encountered_issues = self.encountered_issues.strip()
        if self.no_issues_encountered and not self.encountered_issues:
            self.encountered_issues = "No issues encountered"
        self.improvement_suggestions = self.improvement_suggestions.strip()
        return self

