"""MétéoChicoutimi — sans réseau (fixture)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from peche import meteochicoutimi as mc


@pytest.fixture
def mc_live_json(tmp_path: Path) -> Path:
    path = tmp_path / "carte-live.json"
    path.write_text(
        json.dumps(
            {
                "stations": [
                    {
                        "id": "chicoutimi",
                        "nom": "Chicoutimi",
                        "lat": 48.43,
                        "lon": -71.06,
                        "temp": 3.1,
                        "hum": 92,
                        "gstspd": 5,
                        "dirlabel": "SE",
                        "maxgst": 13,
                        "baroinmetric": 1010.9,
                        "date": "11/29/2026",
                        "time": "16:35",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    return path


def test_parse_live_row():
    row = {
        "id": "chicoutimi",
        "nom": "Chicoutimi",
        "temp": 3.1,
        "hum": 92,
        "gstspd": 5,
        "dirlabel": "SE",
        "maxgst": 13,
        "baroinmetric": 1010.9,
        "date": "11/29/2026",
        "time": "16:35",
    }
    out = mc.parse_live_row(row)
    assert out["ville"] == "Chicoutimi"
    assert out["temperature_c"] == 3.1
    assert out["pression_kpa"] == pytest.approx(101.09)
    assert out["source"] == "MétéoChicoutimi"


def test_stations_for_map_merges_live(tmp_path: Path, monkeypatch, mc_live_json: Path):
    cache = tmp_path / "meteochicoutimi.json"
    cache.write_text(
        json.dumps(
            {
                "stations": [
                    {"id": "chicoutimi", "nom": "Chicoutimi", "lat": 48.43, "lon": -71.06}
                ]
            }
        ),
        encoding="utf-8",
    )
    live = json.loads(mc_live_json.read_text(encoding="utf-8"))

    monkeypatch.setattr(mc, "STATIONS_PATH", cache)
    mc._LIVE_CACHE = None
    monkeypatch.setattr(mc, "fetch_text", lambda *_a, **_k: json.dumps(live))

    rows = mc.stations_for_map()
    assert len(rows) == 1
    assert rows[0]["meteochicoutimi_id"] == "chicoutimi"
    assert rows[0]["temperature_c"] == 3.1


def test_features_local_includes_meteochicoutimi(tmp_path: Path, monkeypatch):
    cache = tmp_path / "meteochicoutimi.json"
    cache.write_text(
        json.dumps(
            {
                "stations": [
                    {"id": "chicoutimi", "nom": "Chicoutimi", "lat": 48.43, "lon": -71.06}
                ]
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(mc, "STATIONS_PATH", cache)
    mc._LIVE_CACHE = None
    monkeypatch.setattr(mc, "fetch_live_map", lambda **_k: {})

    from peche.api.routes import features as feat_mod

    out = feat_mod._features_local("meteo_eccc", "data/weather/cities.json", {}, None, 10000)
    mc_feats = [
        f
        for f in out["features"]
        if f["properties"].get("meteochicoutimi_id") == "chicoutimi"
    ]
    assert len(mc_feats) == 1