"""Mesures live hydrométrie / marées pour les fiches carte."""

from __future__ import annotations

import time

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from peche.hydroquebec_open import fetch_hydroquebec_history
from peche.hydromet import fetch_live_stations, get_live_station
from peche.tides import get_tide_predictions, get_water_level_live
from peche.tools import _build_station_links
from peche.cehq import fetch_cehq_history, is_cehq_station_id
from peche.meteochicoutimi import get_station_live
from peche.weather import get_weather

router = APIRouter()


@router.get("/api/weather")
def weather_at(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
) -> JSONResponse:
    return JSONResponse(get_weather(lat, lon))


@router.get("/api/meteochicoutimi/{station_id}")
def meteochicoutimi_station(station_id: str) -> JSONResponse:
    row = get_station_live(station_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Station introuvable")
    return JSONResponse(row)


_LIVE_HYDRO: tuple[float, list[dict]] | None = None
_LIVE_TTL_S = 60.0


def _live_hydromet_stations() -> list[dict]:
    global _LIVE_HYDRO
    now = time.monotonic()
    if _LIVE_HYDRO and now - _LIVE_HYDRO[0] < _LIVE_TTL_S:
        return _LIVE_HYDRO[1]
    stations = fetch_live_stations()
    _LIVE_HYDRO = (now, stations)
    return stations


@router.get("/api/hydromet/{station_id}")
def hydromet_station(
    station_id: str,
    include_history: bool = Query(False),
) -> JSONResponse:
    sid = str(station_id)
    if sid.upper().startswith("HQ-"):
        # HQ-*: toujours lire le flux live (cache mémoire 30 min) avant le snapshot disque.
        try:
            s = get_live_station(sid)
        except Exception:
            s = None
        if s is None:
            s = next((row for row in _live_hydromet_stations() if row["station"] == sid), None)
    else:
        s = next((row for row in _live_hydromet_stations() if row["station"] == sid), None)
        if s is None:
            s = get_live_station(sid)
    if s is None:
        raise HTTPException(status_code=404, detail="Station introuvable")
    is_hq = sid.upper().startswith("HQ-") or s.get("source_sub") == "hydroquebec_open"
    payload: dict = {
        "station_id": s["station"],
        "plan_eau": s.get("plan_eau"),
        "description": s.get("description"),
        "lat": s.get("lat"),
        "lon": s.get("lon"),
        "etat": s.get("etat"),
        "niveau_m": s.get("niveau_m"),
        "debit_m3s": s.get("debit_m3s"),
        "observed_at": s.get("observed_at"),
        "urls": _build_station_links(s),
        "source": "Hydro-Québec" if is_hq else "Vigilance WFS",
    }
    if is_hq:
        if s.get("hq_region"):
            payload["hq_region"] = s["hq_region"]
        if s.get("hq_kind"):
            payload["hq_kind"] = s["hq_kind"]
        if s.get("hq_metrics"):
            payload["hq_metrics"] = s["hq_metrics"]
    if include_history:
        if is_hq:
            history = fetch_hydroquebec_history(sid)
            if history:
                payload["history"] = history
        elif is_cehq_station_id(sid, s.get("fournisseur_url")):
            history = fetch_cehq_history(sid)
            if history:
                payload["history"] = history
    return JSONResponse(payload)


@router.get("/api/tides/{station_code}")
def tide_station(
    station_code: str,
    days: int = Query(2, ge=1, le=7),
) -> JSONResponse:
    live = get_water_level_live(station_code)
    pred = get_tide_predictions(station_code, days=days)
    if pred.get("error") and live.get("error"):
        raise HTTPException(
            status_code=404,
            detail=str(pred.get("error") or live.get("error")),
        )
    out = dict(pred)
    if not live.get("error"):
        out["niveau_m"] = live.get("niveau_m")
        out["observed_at"] = live.get("observed_at_local") or live.get("observed_at_utc")
        out["observation"] = live
    if pred.get("error"):
        out["predictions_error"] = pred["error"]
    return JSONResponse(out)
