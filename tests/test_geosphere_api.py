from unittest.mock import Mock

import pytest
import requests

from astronacht_meteo.geosphere_api import NWPV2, Ensemble, Nowcast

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
