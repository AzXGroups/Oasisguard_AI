"""Forecasting boundary. No model is trained or loaded in this milestone."""

from functools import lru_cache
import importlib.util

REQUIRED_BEFORE_TRAINING: tuple[str, ...] = (
    "Labeled observations whose measurement kind is known: saturated-paste ECe, irrigation-water ECw, or bulk EC with a documented calibration to ECe.",
    "Irrigation volumes, reference evapotranspiration, and rainfall aligned to the same dates, each with a data-origin label.",
    "A hold-out evaluation plan. Accuracy will not be reported until that evaluation exists.",
)


@lru_cache(maxsize=1)
def _is_sklearn_installed() -> bool:
    """Check scikit-learn availability without triggering a heavy cold import (~6-10s on Windows)."""
    return importlib.util.find_spec("sklearn") is not None


def forecast_status() -> dict[str, object]:
    return {
        "available": False,
        "model_trained": False,
        "predictions_served": False,
        "sklearn_installed": _is_sklearn_installed(),
        "planned_library": "scikit-learn",
        "reason": (
            "No labeled dataset has been identified. This milestone does not train, "
            "load, or serve a machine-learning model, and it does not invent predictions."
        ),
        "required_before_training": list(REQUIRED_BEFORE_TRAINING),
    }
