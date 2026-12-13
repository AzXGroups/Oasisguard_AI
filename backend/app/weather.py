"""Open-Meteo client with disk cache and Hargreaves-Samani offline fallback.

Returned ET0 from Open-Meteo is weather-model data (`weather_model`),
never relabeled as measured. Offline Hargreaves fallback is tagged `modeled_rule`.
"""

from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any, Literal

import httpx

from app.config import Settings
from oasisguard.agronomy.et0_fallback import hargreaves_et0

OPEN_METEO_ATTRIBUTION = "Weather data by Open-Meteo.com (CC BY 4.0)"
DEFAULT_SNAPSHOT_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "cache" / "al_dhafra_snapshot.json"


class WeatherError(RuntimeError):
    """The weather service did not return a usable FAO ET0 value."""


def _finite_or_none(value: Any, label: str, day: str) -> float | None:
    if value is None:
        return None
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(float(value)):
        raise WeatherError(f"Open-Meteo {label} for {day} was not a finite number.")
    return float(value)


def parse_open_meteo_daily(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate an Open-Meteo forecast payload. Does not fill missing numbers."""
    daily = payload.get("daily")
    if not isinstance(daily, dict):
        raise WeatherError("Open-Meteo response did not include a daily block.")
    times = daily.get("time")
    et0_values = daily.get("et0_fao_evapotranspiration")
    rain_values = daily.get("precipitation_sum")
    tmax_values = daily.get("temperature_2m_max")
    tmin_values = daily.get("temperature_2m_min")
    if not isinstance(times, list) or not isinstance(et0_values, list) or not times:
        raise WeatherError("Open-Meteo response did not include FAO ET0.")
    if len(et0_values) != len(times):
        raise WeatherError("Open-Meteo ET0 and date arrays differ in length.")
    if rain_values is not None and (not isinstance(rain_values, list) or len(rain_values) != len(times)):
        raise WeatherError("Open-Meteo precipitation and date arrays differ in length.")

    days: list[dict[str, Any]] = []
    for index, day in enumerate(times):
        et0 = et0_values[index]
        if not isinstance(et0, (int, float)) or isinstance(et0, bool) or not math.isfinite(float(et0)):
            raise WeatherError(f"Open-Meteo did not return a finite FAO ET0 for {day}. No substitute value was inserted.")
        precipitation = _finite_or_none(rain_values[index], "precipitation", day) if rain_values is not None else None
        tmax = (
            _finite_or_none(tmax_values[index], "temperature_2m_max", day)
            if isinstance(tmax_values, list) and index < len(tmax_values)
            else None
        )
        tmin = (
            _finite_or_none(tmin_values[index], "temperature_2m_min", day)
            if isinstance(tmin_values, list) and index < len(tmin_values)
            else None
        )
        entry: dict[str, Any] = {
            "date": day,
            "et0_fao_evapotranspiration_mm": float(et0),
            "precipitation_sum_mm": precipitation,
        }
        if tmax is not None:
            entry["temperature_2m_max_c"] = tmax
        if tmin is not None:
            entry["temperature_2m_min_c"] = tmin
        days.append(entry)
    return {
        "source": "open-meteo",
        "source_kind": "weather_model",
        "provenance": "open_meteo_api",
        "attribution": OPEN_METEO_ATTRIBUTION,
        "latitude": payload.get("latitude"),
        "longitude": payload.get("longitude"),
        "timezone": payload.get("timezone"),
        "days": days,
        "notes": [
            "et0_fao_evapotranspiration_mm is FAO reference evapotranspiration from the Open-Meteo weather model. It is not a lysimeter or on-farm measurement.",
            "precipitation_sum_mm is model precipitation. It is not effective rainfall and is not subtracted from crop demand unless you enter an effective-rainfall value yourself.",
            "These values are not a trained crop forecast and are not labeled as predictions from OasisGuard.",
        ],
    }


def fetch_open_meteo_et0(
    settings: Settings,
    latitude: float,
    longitude: float,
    forecast_days: int = 1,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    if forecast_days < 1 or forecast_days > 3:
        raise WeatherError("forecast_days must be from 1 to 3.")
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": "et0_fao_evapotranspiration,precipitation_sum,temperature_2m_max,temperature_2m_min",
        "timezone": "Asia/Dubai",
        "forecast_days": forecast_days,
    }
    url = settings.open_meteo_base_url.rstrip("/") + "/v1/forecast"
    owns_client = client is None
    http = client or httpx.Client(timeout=10.0)
    try:
        try:
            response = http.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise WeatherError(
                "Open-Meteo could not be read. No weather value was invented to fill the gap."
            ) from exc
    finally:
        if owns_client:
            http.close()
    if not isinstance(payload, dict):
        raise WeatherError("Open-Meteo returned a response that was not a JSON object.")
    return parse_open_meteo_daily(payload)


def _cache_key(latitude: float, longitude: float) -> str:
    return f"{round(latitude, 2)}:{round(longitude, 2)}"


def _load_cache(cache_path: Path) -> dict[str, Any]:
    if not cache_path.exists():
        return {}
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_cache(cache_path: Path, key: str, result: dict[str, Any]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache = _load_cache(cache_path)
    cache[key] = {
        "cached_at": datetime.now(timezone.utc).isoformat(),
        "data": result,
    }
    cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")


def _lookup_cache(cache_path: Path, latitude: float, longitude: float) -> dict[str, Any] | None:
    cache = _load_cache(cache_path)
    entry = cache.get(_cache_key(latitude, longitude))
    if isinstance(entry, dict) and isinstance(entry.get("data"), dict):
        cached = dict(entry["data"])
        cached["provenance"] = "open_meteo_cache"
        cached["cached_at"] = entry.get("cached_at")
        cached["fallback_used"] = True
        return cached
    return None


def resolve_weather_et0(
    settings: Settings,
    latitude: float,
    longitude: float,
    forecast_days: int = 3,
    mode: Literal["auto", "cache_only", "hargreaves"] = "auto",
    tmax_c: float | None = None,
    tmin_c: float | None = None,
    doy: int | None = None,
    cache_path: Path | None = None,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    """
    Resilient weather ET0 resolver:
      1. auto: try live Open-Meteo -> disk cache -> Al Dhafra snapshot (if near Al Dhafra) -> Hargreaves (if Tmax/Tmin given).
      2. cache_only: disk cache or Al Dhafra regional snapshot (no network).
      3. hargreaves: offline Hargreaves-Samani (1985) equation from Tmax/Tmin/latitude/DOY.
    Never invents weather values when all sources fail.
    """
    resolved_cache = cache_path or (settings.database_path.parent / "weather_cache.json")
    active_doy = doy if doy is not None else datetime.now(timezone.utc).timetuple().tm_yday

    if mode == "hargreaves":
        if tmax_c is None or tmin_c is None:
            raise WeatherError("Hargreaves-Samani fallback requires both tmax_c and tmin_c.")
        if tmax_c < tmin_c:
            raise WeatherError("tmax_c must be greater than or equal to tmin_c.")
        et0 = round(hargreaves_et0(tmax_c, tmin_c, latitude, active_doy), 3)
        return {
            "source": "hargreaves-samani-1985",
            "source_kind": "modeled_rule",
            "provenance": "modeled_rule",
            "attribution": "Offline Hargreaves-Samani (1985) / FAO-56 Eq. 50 fallback",
            "latitude": latitude,
            "longitude": longitude,
            "timezone": "Asia/Dubai",
            "fallback_used": True,
            "days": [
                {
                    "date": datetime.now(timezone.utc).date().isoformat(),
                    "et0_fao_evapotranspiration_mm": et0,
                    "precipitation_sum_mm": None,
                    "temperature_2m_max_c": tmax_c,
                    "temperature_2m_min_c": tmin_c,
                }
            ],
            "notes": [
                "Offline Hargreaves-Samani ET0 estimate computed from temperature range and extraterrestrial radiation.",
                "Reduced accuracy compared to Penman-Monteith FAO-56 when wind speed and humidity deviate from typical assumptions.",
            ],
        }

    if mode == "auto":
        try:
            live = fetch_open_meteo_et0(settings, latitude, longitude, forecast_days=forecast_days, client=client)
            live["fallback_used"] = False
            live["fetched_at"] = datetime.now(timezone.utc).isoformat()
            _save_cache(resolved_cache, _cache_key(latitude, longitude), live)
            return live
        except WeatherError:
            pass

    cached = _lookup_cache(resolved_cache, latitude, longitude)
    if cached is not None:
        cached["notes"] = list(cached.get("notes", [])) + [
            f"Served from local disk cache (cached at {cached.get('cached_at', 'unknown')}) because live Open-Meteo was unreachable or cache_only mode was requested."
        ]
        return cached

    # Check regional Al Dhafra committed offline snapshot if coordinates are in Al Dhafra region
    if (22.0 <= latitude <= 25.0) and (51.0 <= longitude <= 56.0) and DEFAULT_SNAPSHOT_PATH.exists():
        snap = _lookup_cache(DEFAULT_SNAPSHOT_PATH, 23.652, 53.706)
        if snap is not None:
            snap["notes"] = list(snap.get("notes", [])) + [
                "Served from committed Al Dhafra offline weather snapshot (reference demo snapshot, not live weather)."
            ]
            return snap

    if tmax_c is not None and tmin_c is not None:
        return resolve_weather_et0(
            settings,
            latitude,
            longitude,
            forecast_days=forecast_days,
            mode="hargreaves",
            tmax_c=tmax_c,
            tmin_c=tmin_c,
            doy=active_doy,
            cache_path=resolved_cache,
        )

    raise WeatherError(
        "Open-Meteo is unreachable, no cached forecast exists for these coordinates, and Tmax/Tmin were not provided for Hargreaves fallback."
    )
