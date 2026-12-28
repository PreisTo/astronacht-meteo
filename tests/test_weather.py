from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import matplotlib.pyplot as plt
import numpy as np
import pytest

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
def weather(ensemble, monkeypatch):
    monkeypatch.setattr(
        "astronacht_meteo.weather.Ensemble", Mock(return_value=ensemble)
    )
    return Weather(SimpleNamespace(lat=47.0, lon=11.0))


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
