from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import matplotlib.pyplot as plt
import numpy as np
import pytest
import requests

from astronacht_meteo.weather import Weather


@pytest.fixture
def ensemble():
    data = {
        "tcc_p10": np.array([25.0]),
        "tcc_p50": np.array([45.0]),
        "tcc_p90": np.array([65.0]),
        "msl_p10": np.array([99000.0]),
        "msl_p50": np.array([100000.0]),
        "msl_p90": np.array([101000.0]),
        "2t_p10": np.array([10.0]),
        "2t_p50": np.array([12.0]),
        "2t_p90": np.array([14.0]),
        "2r_p10": np.array([60.0]),
        "2r_p50": np.array([70.0]),
        "2r_p90": np.array([80.0]),
        "10u_p50": np.array([3.0]),
        "10v_p50": np.array([4.0]),
        "times": [datetime(2026, 11, 12)],
        "reference_time": datetime(2026, 11, 12),
    }
    return SimpleNamespace(get_timeseries_data=Mock(return_value=("key", data)))


@pytest.fixture
def tawes():
    now = datetime.now(UTC)
    old = now - timedelta(days=1)
    stations = [
        {"id": "1", "name": "VALLEY", "altitude": 578.0},
        {"id": "2", "name": "OUTDATED", "altitude": 600.0},
        {"id": "3", "name": "WITHOUT DATA", "altitude": 600.0},
        {"id": "4", "name": "ALM", "altitude": 1566.0},
        {"id": "5", "name": "TOO FAR", "altitude": 600.0},
    ]
    valley = {"TL": 30.0, "TP": 2.0, "RF": 82.0, "PRED": 1019.5, "FF": 1.0}
    alm = {"TL": -5.0, "TP": -8.0, "RF": 60.0, "PRED": 849.8, "FF": 2.0}
    data = {
        "1": {"time": now, **valley},
        "2": {"time": old, **valley},
        "4": {"time": now, **alm},
        "5": {"time": now, **valley},
    }
    return SimpleNamespace(
        get_closest_stations=Mock(return_value=stations),
        get_current_data=Mock(return_value=data),
    )


@pytest.fixture
def weather(ensemble, tawes, monkeypatch):
    monkeypatch.setattr(
        "astronacht_meteo.weather.Ensemble", Mock(return_value=ensemble)
    )
    monkeypatch.setattr("astronacht_meteo.weather.TAWES", Mock(return_value=tawes))
    return Weather(SimpleNamespace(lat=47.0, lon=11.0, elevation=600), n_stations=2)


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close(fig)


def test_uses_ensemble_median_parameters_and_units(weather, ensemble):
    ensemble.get_timeseries_data.assert_called_once_with(
        parameters=[
            "tcc_p10",
            "tcc_p50",
            "tcc_p90",
            "msl_p10",
            "msl_p50",
            "msl_p90",
            "2t_p10",
            "2t_p50",
            "2t_p90",
            "2r_p10",
            "2r_p50",
            "2r_p90",
            "10u_p50",
            "10v_p50",
        ],
        position="47.0,11.0",
    )
    assert weather.clouds.value.tolist() == [45.0]
    assert weather.pressure.value.tolist() == [1000.0]
    assert weather.temperature.value.tolist() == [12.0]
    assert weather.relative_humidity.value.tolist() == [70.0]
    assert weather.wind.value.tolist() == [5.0]
    assert weather.clouds_ensemble.value.tolist() == [[25.0], [45.0], [65.0]]


@pytest.mark.parametrize(
    ("parameter", "lower", "upper"),
    [
        ("clouds", 25, 65),
        ("temperature", 10, 14),
        ("relative_humidity", 60, 80),
        ("pressure", 990, 1010),
    ],
)
def test_plots_percentile_bands_in_the_median_units(
    weather, ax, parameter, lower, upper
):
    ax.set_ylim(lower + 1, upper - 1)

    weather.plot_parameter(ax=ax, parameter=parameter, show_uncertainty=True)

    assert len(ax.lines) == 1
    (band,) = ax.collections
    (path,) = band.get_paths()
    assert np.min(path.vertices[:, 1]) == lower
    assert np.max(path.vertices[:, 1]) == upper
    assert ax.get_ylim()[0] <= lower
    assert ax.get_ylim()[1] >= upper


def test_plots_derived_dewpoint_without_a_percentile_band(weather, ax):
    weather.plot_parameter(ax=ax, parameter="dewpoint", show_uncertainty=True)

    assert len(ax.lines) == 1
    assert len(ax.collections) == 0


def test_plots_station_measurements_within_the_limits(weather, ax):
    for parameter in ("dewpoint", "temperature"):
        weather.plot_parameter(ax=ax, parameter=parameter, show_stations=True)

    values = [c.get_offsets()[0][1] for c in ax.collections]
    assert values == [2.0, -8.0, 30.0, -5.0]
    assert ax.get_ylim()[0] <= -8
    assert ax.get_ylim()[1] >= 30
    # every station is only once in the legend
    labels = ax.get_legend_handles_labels()[1]
    assert [label.split(" (")[0] for label in labels] == ["VALLEY", "ALM"]


def test_uses_the_closest_stations_with_recent_data(weather, tawes):
    tawes.get_closest_stations.assert_called_once_with(11.0, 47.0, 8, altitude=600)
    assert [s["name"] for s in weather.stations] == ["VALLEY", "ALM"]


def test_skips_pressure_not_at_sea_level_and_clouds(weather, ax):
    weather.plot_parameter(ax=ax, parameter="pressure", show_stations=True)
    assert len(ax.collections) == 1
    weather.plot_parameter(ax=ax, parameter="clouds", show_stations=True)
    assert len(ax.collections) == 1


def test_forecast_is_available_if_the_stations_fail(ensemble, tawes, monkeypatch):
    monkeypatch.setattr(
        "astronacht_meteo.weather.Ensemble", Mock(return_value=ensemble)
    )
    monkeypatch.setattr("astronacht_meteo.weather.TAWES", Mock(return_value=tawes))
    tawes.get_closest_stations.side_effect = requests.ConnectionError("offline")

    weather = Weather(SimpleNamespace(lat=47.0, lon=11.0, elevation=600))

    assert weather.stations == []
    assert weather.clouds.value.tolist() == [45.0]
