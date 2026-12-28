import logging
from datetime import UTC, datetime, timedelta

import astropy.units as u
import numpy as np
import requests

from astronacht_meteo.geosphere_api import TAWES, Ensemble, Nowcast
from astronacht_meteo.io.plot_timeseries import get_weather_plot
from astronacht_meteo.location import Location
from astronacht_meteo.utils.formula import magnus_formula

log = logging.getLogger(__name__)

# TODO:method that gets values for an input time


class Weather:
    # TAWES parameters corresponding to the forecast, there is none for clouds.
    # The forecast pressure is at sea level, thus compare to the reduced pressure
    _station_parameters = {
        "temperature": ("TL", u.Celsius),
        "dewpoint": ("TP", u.Celsius),
        "relative_humidity": ("RF", u.percent),
        "pressure": ("PRED", u.hPa),
        "wind": ("FF", u.m / u.s),
    }

    _station_max_age = timedelta(hours=1)

    def __init__(self, location: Location, date=None, n_stations=3):
        self._location = location
        self._ensemble = Ensemble()
        self._get_data_from_ensemble()
        self._date = date
        if self._date is not None:
            now = datetime.now(self._date.timezone)
            if self._date.start_time - now < timedelta(hours=3):
                self._nowcast = Nowcast()
                self._get_data_from_nowcast()

        self._stations = []
        if n_stations > 0:
            try:
                self._get_data_from_stations(n_stations)
            except requests.RequestException as e:
                log.warning(f"Could not get the station measurements: {e}")

    def _get_data_from_stations(self, number):
        tawes = TAWES()
        # some stations are outdated, thus also ask for the next closest ones
        candidates = tawes.get_closest_stations(
            self._location.lon,
            self._location.lat,
            4 * number,
            altitude=self._location.elevation,
        )
        data = tawes.get_current_data(
            station_ids=[s["id"] for s in candidates],
            parameters=[name for name, _ in self._station_parameters.values()],
        )
        oldest = datetime.now(UTC) - self._station_max_age
        for station in candidates:
            measured = data.get(station["id"])
            if measured is None or measured["time"] < oldest:
                continue
            values = {
                parameter: measured[name] * unit
                for parameter, (name, unit) in self._station_parameters.items()
            }
            # high stations reduce the pressure to about 850 hPa, not to sea level
            if values["pressure"] < 950 * u.hPa:
                values["pressure"] = np.nan * u.hPa
            self._stations.append(
                {
                    "name": station["name"],
                    "altitude": station["altitude"],
                    "time": measured["time"],
                    "values": values,
                }
            )
            if len(self._stations) == number:
                break

    def _get_data_from_ensemble(self):
        ensemble_parameters = {
            "clouds": ("tcc", u.percent),
            "pressure": ("msl", u.Pa),
            "temperature": ("2t", u.Celsius),
            "relative_humidity": ("2r", u.percent),
        }
        percentiles = (10, 50, 90)
        parameters = [
            f"{name}_p{percentile}"
            for name, _ in ensemble_parameters.values()
            for percentile in percentiles
        ]
        parameters.extend(("10u_p50", "10v_p50"))
        _, data = self._ensemble.get_timeseries_data(
            parameters=parameters,
            position=f"{self._location.lat},{self._location.lon}",
        )
        assert data is not None
        self._ensemble_percentiles = {
            parameter: np.array(
                [data[f"{name}_p{percentile}"] for percentile in percentiles]
            )
            * unit
            for parameter, (name, unit) in ensemble_parameters.items()
        }
        self._clouds = self._ensemble_percentiles["clouds"][1]
        self._pressure = self._ensemble_percentiles["pressure"][1]
        self._temperature = self._ensemble_percentiles["temperature"][1]
        self._relative_humidity = self._ensemble_percentiles["relative_humidity"][1]
        self._dewpoint = (
            magnus_formula(self._temperature.value, self._relative_humidity.value)
            * u.Celsius
        )
        self._times = data["times"]
        self._ref_time = data["reference_time"]
        self._wind = np.sqrt(
            np.power(data["10u_p50"], 2) + np.power(data["10v_p50"], 2)
        ) * u.Unit("m/s")

    def _get_data_from_nowcast(self):
        # clouds, surface pressure, temperature 2m, rel. humidity 2m
        parameters = [
            "rh2m",
            "t2m",
            "td",
        ]
        _query_key, data = self._nowcast.get_timeseries_data(
            parameters=parameters,
            position=f"{self._location.lat},{self._location.lon}",
        )
        assert data is not None
        self._temperature_nc = data["t2m"] * u.Celsius
        self._relative_humidity_nc = data["rh2m"] * u.percent
        self._dew_point_nc = data["td"] * u.Celsius
        self._times_nc = data["times"]
        self._ref_time_nc = data["reference_time"]

    @property
    def clouds(self):
        return self._clouds

    @property
    def clouds_ensemble(self):
        return self._ensemble_percentiles["clouds"]

    @property
    def relative_humidity(self):
        return self._relative_humidity

    @property
    def temperature(self):
        return self._temperature

    @property
    def pressure(self):
        return self._pressure.to(u.Unit("hPa"))

    @property
    def wind(self):
        return self._wind

    @property
    def dewpoint(self):
        return self._dewpoint

    @property
    def dewpoint_nc(self):
        if hasattr(self, "_dew_point_nc"):
            return self._dew_point_nc
        else:
            return None

    @property
    def times(self):
        return self._times

    @property
    def ref_time(self):
        return self._ref_time

    @property
    def stations(self):
        """The closest stations with their latest measurements, nearest first."""
        return self._stations

    def plot_parameter(
        self,
        ax=None,
        parameter="clouds",
        show_uncertainty=False,
        show_stations=False,
        **kwargs,
    ):
        bounds = None
        if show_uncertainty and parameter in self._ensemble_percentiles:
            lower, _, upper = self._ensemble_percentiles[parameter]
            bounds = (lower, upper)
        measurements = None
        if show_stations and parameter in self._station_parameters:
            timezone = self._date.timezone if self._date is not None else None
            measurements = {
                f"{s['name']} ({s['altitude']:.0f} m, "
                f"{s['time'].astimezone(timezone):%H:%M})": (
                    s["time"],
                    s["values"][parameter],
                )
                for s in self._stations
            }
        return get_weather_plot(
            self,
            ax=ax,
            parameter=parameter,
            date=self._date,
            ensemble_bounds=bounds,
            measurements=measurements,
            **kwargs,
        )

    def plot_ensemble_parameter(
        self,
        ax,
        parameter="clouds_ensemble",
        title=False,
        label=None,
        color="grey",
        **kwargs,
    ):
        lower, median, upper = self.clouds_ensemble
        ax.plot(self.times, median, label=label, color=color)
        ax.fill_between(
            self.times,
            lower,
            upper,
            label=label,
            color=color,
            alpha=0.2,
        )

        return ax

    def plot_nowcast_parameter(
        self, ax, parameter="dewpoint", title=False, label=None, color="lightblue"
    ):
        ax.plot(
            self._times_nc, self._dew_point_nc, label="Dewpoint Nowcast", color=color
        )
        ymin, ymax = ax.get_ylim()
        if ymin > np.min(self._dew_point_nc).value:
            if np.min(self._dew_point_nc).value > 0:
                ymin = 0.9 * np.min(self._dew_point_nc).value
            else:
                ymin = -np.abs(np.min(self._dew_point_nc)).value * 1.1
        if ymax < np.max(self._dew_point_nc).value:
            if np.max(self._dew_point_nc).value > 0:
                ymax = 1.1 * np.max(self._dew_point_nc).value
            else:
                ymax = -np.abs(np.min(self._dew_point_nc)).value * 0.9
        ax.set_ylim(ymin, ymax)

        return ax
