"""Fetch and cache a verified complete historical year of Al Dhafra weather data.

Source: Open-Meteo Historical Weather API (ERA5 / ERA5-Land reanalysis).
Location: Liwa Oasis (Mezaira'a), Al Dhafra Region, Abu Dhabi Emirate, UAE
          (23.1333 N, 53.7833 E; timezone Asia/Dubai).

Never fabricates missing values: records exact missing counts and computes a canonical
SHA-256 checksum over the daily weather records for reproducible offline demonstrations.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = REPO_ROOT / "data" / "historical" / "al_dhafra_liwa_2025.json"

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
LOCATION_NAME = "Liwa Oasis (Mezaira'a), Al Dhafra Region, Abu Dhabi, UAE"
REQUESTED_LAT = 23.1333
REQUESTED_LON = 53.7833
START_DATE = "2025-01-01"
END_DATE = "2025-12-31"
TIMEZONE = "Asia/Dubai"


def compute_days_sha256(days: list[dict[str, Any]]) -> str:
    canonical = json.dumps(days, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def fetch_and_cache(output_path: Path = OUTPUT_PATH) -> dict[str, Any]:
    params = {
        "latitude": REQUESTED_LAT,
        "longitude": REQUESTED_LON,
        "start_date": START_DATE,
        "end_date": END_DATE,
        "daily": (
            "et0_fao_evapotranspiration,"
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_sum,"
            "wind_speed_10m_max"
        ),
        "timezone": TIMEZONE,
    }
    resp = requests.get(ARCHIVE_URL, params=params, timeout=30)
    resp.raise_for_status()
    raw = resp.json()
    daily = raw.get("daily") or {}
    times = daily.get("time") or []
    if len(times) < 365:
        raise RuntimeError(f"Expected at least 365 historical days, got {len(times)}")

    et0_arr = daily.get("et0_fao_evapotranspiration") or []
    tmax_arr = daily.get("temperature_2m_max") or []
    tmin_arr = daily.get("temperature_2m_min") or []
    precip_arr = daily.get("precipitation_sum") or []
    wind_arr = daily.get("wind_speed_10m_max") or []

    missing_counts = {
        "et0_fao_evapotranspiration_mm": 0,
        "temperature_2m_max_c": 0,
        "temperature_2m_min_c": 0,
        "precipitation_sum_mm": 0,
        "wind_speed_10m_max_km_h": 0,
    }

    days: list[dict[str, Any]] = []
    for i, dt_str in enumerate(times):
        et0 = et0_arr[i] if i < len(et0_arr) else None
        tmax = tmax_arr[i] if i < len(tmax_arr) else None
        tmin = tmin_arr[i] if i < len(tmin_arr) else None
        precip = precip_arr[i] if i < len(precip_arr) else None
        wind = wind_arr[i] if i < len(wind_arr) else None

        if et0 is None:
            missing_counts["et0_fao_evapotranspiration_mm"] += 1
        if tmax is None:
            missing_counts["temperature_2m_max_c"] += 1
        if tmin is None:
            missing_counts["temperature_2m_min_c"] += 1
        if precip is None:
            missing_counts["precipitation_sum_mm"] += 1
        if wind is None:
            missing_counts["wind_speed_10m_max_km_h"] += 1

        days.append(
            {
                "date": dt_str,
                "et0_fao_evapotranspiration_mm": float(et0) if et0 is not None else None,
                "temperature_2m_max_c": float(tmax) if tmax is not None else None,
                "temperature_2m_min_c": float(tmin) if tmin is not None else None,
                "precipitation_sum_mm": float(precip) if precip is not None else None,
                "wind_speed_10m_max_km_h": float(wind) if wind is not None else None,
                "et0_origin": "weather_model_reanalysis" if et0 is not None else "missing",
            }
        )

    payload: dict[str, Any] = {
        "archive_id": "al_dhafra_liwa_2025",
        "location_name": LOCATION_NAME,
        "requested_coordinates": {"latitude": REQUESTED_LAT, "longitude": REQUESTED_LON},
        "resolved_grid_coordinates": {
            "latitude": raw.get("latitude"),
            "longitude": raw.get("longitude"),
            "elevation_m": raw.get("elevation"),
        },
        "timezone": raw.get("timezone", TIMEZONE),
        "date_start": times[0],
        "date_end": times[-1],
        "day_count": len(days),
        "source": "Open-Meteo Historical Weather API (ERA5 / ERA5-Land reanalysis)",
        "source_url": ARCHIVE_URL,
        "data_origin": "weather_model_reanalysis",
        "attribution": (
            "Weather data by Open-Meteo.com (CC BY 4.0); "
            "ERA5 reanalysis generated using Copernicus Climate Change Service (C3S) / ECMWF information."
        ),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "units": {
            "et0_fao_evapotranspiration_mm": "mm/day (FAO-56 Penman-Monteith reference ET0)",
            "temperature_2m_max_c": "degC",
            "temperature_2m_min_c": "degC",
            "precipitation_sum_mm": "mm/day (model total precipitation; NOT auto-subtracted as effective rainfall)",
            "wind_speed_10m_max_km_h": "km/h",
        },
        "missing_data_policy": (
            "Missing values are preserved explicitly as null and counted in missing_counts; never invented as zero. "
            "During simulation, if a day lacks ET0 but has valid Tmax and Tmin, Hargreaves-Samani (1985) fallback "
            "is labeled 'hargreaves_fallback'; if both ET0 and temperatures are missing, the day is excluded from "
            "irrigation totals and counted explicitly in missing_weather_days."
        ),
        "missing_counts": missing_counts,
        "notes": [
            "ERA5 / Open-Meteo daily reference ET0 is a gridded meteorological reanalysis product (~9-25 km resolution), not an on-farm lysimeter or weather-station measurement.",
            "Model precipitation_sum_mm is reported for meteorological context only and is NOT automatically subtracted as effective rainfall in arid date-palm screening.",
            "Cached locally for reproducible offline historical policy comparisons.",
        ],
        "days_sha256": compute_days_sha256(days),
        "days": days,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


if __name__ == "__main__":
    result = fetch_and_cache()
    print(
        f"Cached {result['day_count']} days ({result['date_start']} .. {result['date_end']}) "
        f"to {OUTPUT_PATH} | missing={result['missing_counts']} | sha256={result['days_sha256'][:16]}..."
    )
