"""Stations MétéoChicoutimi (Saguenay) — positions en cache, mesures live.

CLI :
  python3 -m peche.meteochicoutimi sync
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from peche.fetch import fetch_text
from peche.reglements.sync import DATA_DIR

LIVE_URL = "https://meteochicoutimi.com/datas/carte-live.json"
DEFAULT_TIMEOUT = 30.0
LIVE_TTL_S = 60.0

WEATHER_DIR = DATA_DIR / "weather"
STATIONS_PATH = WEATHER_DIR / "meteochicoutimi.json"

_LIVE_CACHE: tuple[float, dict[str, dict[str, Any]]] | None = None


def _round_coord(v: float) -> float:
    return round(float(v), 6)


def load_stations(path: Path | None = None) -> list[dict[str, Any]]:
    p = STATIONS_PATH if path is None else path
    if not p.exists():
        return []
    raw = json.loads(p.read_text(encoding="utf-8"))
    return raw.get("stations", []) if isinstance(raw, dict) else []


def fetch_live_map(*, timeout: float = DEFAULT_TIMEOUT) -> dict[str, dict[str, Any]]:
    """`id` → ligne brute du flux carte-live."""
    global _LIVE_CACHE
    now = time.monotonic()
    if _LIVE_CACHE and now - _LIVE_CACHE[0] < LIVE_TTL_S:
        return _LIVE_CACHE[1]
    raw = json.loads(fetch_text(LIVE_URL, timeout=timeout))
    out: dict[str, dict[str, Any]] = {}
    for row in raw.get("stations") or []:
        if isinstance(row, dict) and row.get("id"):
            out[str(row["id"])] = row
    _LIVE_CACHE = (now, out)
    return out


def parse_live_row(row: dict[str, Any]) -> dict[str, Any]:
    """Format affichage carte (proche GeoMet / weatherKind)."""
    baro = row.get("baroinmetric")
    pression_kpa = round(float(baro) / 10.0, 2) if baro is not None else None
    observed = None
    d, t = row.get("date"), row.get("time")
    if d and t:
        observed = f"{d} {t}"
    return {
        "ville": row.get("nom") or row.get("id"),
        "meteochicoutimi_id": row.get("id"),
        "lat": row.get("lat"),
        "lon": row.get("lon"),
        "observed_at": observed,
        "temperature_c": row.get("temp"),
        "humidite_pct": row.get("hum"),
        "vent_kmh": row.get("gstspd"),
        "vent_dir": row.get("dirlabel"),
        "rafales_kmh": row.get("maxgst"),
        "pression_kpa": pression_kpa,
        "precip_jour_mm": row.get("dayrn"),
        "neige_jour_cm": row.get("snowtodaycm"),
        "status": row.get("status"),
        "source": "MétéoChicoutimi",
        "url": "https://meteochicoutimi.com/",
    }


def get_station_live(
    station_id: str,
    *,
    timeout: float = DEFAULT_TIMEOUT,
) -> dict[str, Any] | None:
    row = fetch_live_map(timeout=timeout).get(str(station_id))
    if not row:
        return None
    return parse_live_row(row)


def stations_for_map(*, timeout: float = DEFAULT_TIMEOUT) -> list[dict[str, Any]]:
    """Positions locales + mesures live fusionnées pour la couche `meteo_eccc`."""
    cached = load_stations()
    if not cached:
        return []
    live = {}
    try:
        live = fetch_live_map(timeout=timeout)
    except Exception:  # noqa: BLE001
        live = {}
    out: list[dict[str, Any]] = []
    for st in cached:
        sid = str(st.get("id") or "")
        if not sid:
            continue
        row = live.get(sid) or {}
        merged = {
            "ville": st.get("nom") or sid,
            "meteochicoutimi_id": sid,
            "source": "meteochicoutimi",
            "lat": st.get("lat"),
            "lon": st.get("lon"),
        }
        if row:
            parsed = parse_live_row({**st, **row})
            merged["temperature_c"] = parsed.get("temperature_c")
            merged["observed_at"] = parsed.get("observed_at")
        out.append(merged)
    return out


def sync_stations(
    *,
    timeout: float = DEFAULT_TIMEOUT,
    path: Path = STATIONS_PATH,
) -> Path:
    data = json.loads(fetch_text(LIVE_URL, timeout=timeout))
    stations: list[dict[str, Any]] = []
    for row in data.get("stations") or []:
        if not isinstance(row, dict) or not row.get("id"):
            continue
        lat, lon = row.get("lat"), row.get("lon")
        if lat is None or lon is None:
            continue
        stations.append(
            {
                "id": str(row["id"]),
                "nom": row.get("nom") or str(row["id"]),
                "lat": _round_coord(lat),
                "lon": _round_coord(lon),
            }
        )
    stations.sort(key=lambda s: (s.get("nom") or "").lower())
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": LIVE_URL,
        "nb_stations": len(stations),
        "stations": stations,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Stations MétéoChicoutimi.")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    sub = parser.add_subparsers(dest="command", required=True)
    p_sync = sub.add_parser("sync", help="Cache des positions")
    p_sync.add_argument("--out", type=Path, default=STATIONS_PATH)
    p_sync.set_defaults(func=lambda a: cmd_sync(a))
    return parser


def cmd_sync(args: argparse.Namespace) -> int:
    print("Téléchargement positions MétéoChicoutimi…")
    path = sync_stations(timeout=args.timeout, path=args.out)
    n = len(load_stations(path))
    print(f"  {n} stations -> {path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv if argv is not None else sys.argv[1:]))
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())