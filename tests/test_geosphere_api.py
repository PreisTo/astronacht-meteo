from datetime import UTC, datetime
from unittest.mock import Mock

import numpy as np
import pytest
import requests

from astronacht_meteo.geosphere_api import NWPV2, TAWES, Ensemble, Nowcast

BASE_URL = "https://dataset.api.hub.geosphere.at/v1/timeseries/forecast"


@pytest.mark.parametrize(
    ("api_class", "resource_id", "parameter"),
    [
        (Ensemble, "ensemble-v2-1h-1km", "tcc_p50"),
        (NWPV2, "nwp-v2-1h-1km", "tcc"),
        (Nowcast, "nowcast-v1-15min-1km", "td"),
    ],
)
@pytest.mark.parametrize("use_default", [True, False])
def test_timeseries_request_and_parsing(
    monkeypatch, api_class, resource_id, parameter, use_default
):
    response = Mock()
    response.json.return_value = {
        "features": [
            {"properties": {"parameters": {parameter: {"data": [25.0, 50.0]}}}}
        ],
        "timestamps": ["2024-01-01T00:00+00:00", "2024-01-01T01:00+00:00"],
        "reference_time": "2024-01-01T00:00+00:00",
    }
    get = Mock(return_value=response)
    monkeypatch.setattr(requests, "get", get)

    api = api_class()
    query_key, data = api.get_timeseries_data(
        parameters=None if use_default else [parameter], position="47.0,11.0"
    )

    get.assert_called_once_with(
        f"{BASE_URL}/{resource_id}",
        params={
            "parameters": [parameter],
            "lat_lon": "47.0,11.0",
            "forecast_offset": 0,
        },
        timeout=api.timeout,
    )
    assert data[parameter].tolist() == [25.0, 50.0]
    assert len(data["times"]) == 2
    assert "parameters" in query_key


def test_http_errors_are_raised_with_their_cause(monkeypatch):
    response = requests.Response()
    response.status_code = 503
    monkeypatch.setattr(requests, "get", Mock(return_value=response))

    with pytest.raises(requests.HTTPError, match="503"):
        Nowcast().get_timeseries_data()


def test_tawes_closest_active_stations_are_sorted_by_distance():
    api = TAWES()
    api._metadata = {
        "stations": [
            {"id": "far", "lon": 16.4, "lat": 48.2, "is_active": True},
            {"id": "near", "lon": 11.4, "lat": 47.3, "is_active": True},
            {"id": "closed", "lon": 11.3, "lat": 47.2, "is_active": False},
            {"id": "nearest", "lon": 11.31, "lat": 47.2, "is_active": True},
        ]
    }
    stations = api.get_closest_stations(lon=11.3, lat=47.2, number=2)
    assert [s["id"] for s in stations] == ["nearest", "near"]


@pytest.mark.parametrize(
    ("altitude", "expected"),
    [
        (None, ["slope", "summit"]),
        (2282, ["summit", "slope"]),
        (0, ["slope", "summit"]),
    ],
)
def test_tawes_closest_stations_consider_the_altitude(altitude, expected):
    api = TAWES()
    api._metadata = {
        "stations": [
            {"id": i, "lon": lon, "lat": lat, "altitude": h, "is_active": True}
            for i, lon, lat, h in (
                ("slope", 11.390, 47.295, 1204.0),
                ("summit", 11.462, 47.209, 2251.0),
            )
        ]
    }
    stations = api.get_closest_stations(lon=11.384, lat=47.313, altitude=altitude)
    assert [s["id"] for s in stations] == expected


def test_tawes_uses_the_latest_measurement_of_each_station(monkeypatch):
    def feature(station, temperature, wind):
        parameters = {"TL": {"data": temperature}, "FF": {"data": wind}}
        return {"properties": {"station": station, "parameters": parameters}}

    api = TAWES()
    query = Mock(
        return_value={
            "timestamps": ["2026-12-27T06:50+00:00", "2026-12-28T12:50+00:00"],
            "features": [
                feature("old", [3.2, None], [1.0, None]),
                feature("empty", [None, None], [None, None]),
                feature("new", [None, 5.7], [None, None]),
            ],
        }
    )
    monkeypatch.setattr(api, "_query_dict", query)

    data = api.get_current_data(["new", "old", "empty"], ["TL", "FF"])

    query.assert_called_once_with(
        {"parameters": "TL,FF", "station_ids": "new,old,empty"}
    )
    assert set(data) == {"new", "old"}
    assert data["old"]["time"] == datetime(2026, 12, 27, 6, 50, tzinfo=UTC)
    assert data["old"]["TL"] == 3.2
    assert data["new"]["time"] == datetime(2026, 12, 28, 12, 50, tzinfo=UTC)
    assert data["new"]["TL"] == 5.7
    assert np.isnan(data["new"]["FF"])
