from typing import TYPE_CHECKING, Optional

import astropy.units as u
import matplotlib as mpl
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pytz

if TYPE_CHECKING:
    from astronacht_meteo.date import Date
    from astronacht_meteo.weather import Weather

STATION_MARKERS = "osD^vPX*"


def get_weather_plot(
    weather: "Weather",
    parameter="clouds",
    ax=None,
    title=False,
    date: Optional["Date"] = None,
    label=None,
    color=None,
    show_observation_time=True,
    ensemble_bounds=None,
    measurements=None,
    **kwargs,
) -> mpl.axes.Axes:

    if ax is None:
        _fig, ax = plt.subplots(1, layout="constrained")
    data = getattr(weather, parameter)
    (line,) = ax.plot(weather.times, data, label=label, color=color)
    plotted_values = np.asarray(data, dtype=float)
    if ensemble_bounds is not None:
        lower, upper = ensemble_bounds
        lower = lower.to_value(data.unit)
        upper = upper.to_value(data.unit)
        ax.fill_between(
            weather.times,
            lower,
            upper,
            color=line.get_color(),
            alpha=0.2,
            label="Ensemble P10–P90",
        )
        valid_bounds = np.isfinite(lower) & np.isfinite(upper)
        plotted_values = np.concatenate(
            (plotted_values, lower[valid_bounds], upper[valid_bounds])
        )
    if measurements:
        # the marker identifies the station, the color the parameter
        known_labels = ax.get_legend_handles_labels()[1]
        for i, (station, (time, value)) in enumerate(measurements.items()):
            value = value.to_value(data.unit)
            if not np.isfinite(value):
                continue
            ax.scatter(
                [time],
                [value],
                marker=STATION_MARKERS[i % len(STATION_MARKERS)],
                color=line.get_color(),
                edgecolors="black",
                zorder=3,
                label=None if station in known_labels else station,
            )
            plotted_values = np.append(plotted_values, value)
    y_min, y_max = ax.get_ylim()
    ylim = kwargs.get("ylim", None)
    if ylim is not None:
        assert hasattr(ylim, "__len__"), (
            "When providing ylim it has to be an iterable with length 2"
        )
        y_min = ylim[0]
        y_max = ylim[1]

    finite_values = plotted_values[np.isfinite(plotted_values)]
    data_min = np.min(finite_values, initial=np.inf)
    data_max = np.max(finite_values, initial=-np.inf)
    if y_min > data_min:
        if data_min < 0:
            y_min = data_min * 1.1
        else:
            y_min = data_min * 0.9
    if y_max < data_max:
        if data_max < 0:
            y_max = data_max * 0.9
        else:
            y_max = data_max * 1.1

    ax.set_ylim(y_min, y_max)

    if date is not None and show_observation_time:
        ax.fill_between(
            [date.start_time, date.stop_time],
            y_min,
            y_max,
            color="magenta",
            alpha=0.2,
        )
    if kwargs.pop("indicate_midnight", True):
        pass

    ax.xaxis.set_major_formatter(
        mdates.DateFormatter("%m-%d %H:%M", tz=pytz.timezone("Europe/Vienna"))
    )

    ax.tick_params(axis="x", labelrotation=60)
    ax.set_xlabel("Time")
    temp = getattr(weather, parameter)
    if isinstance(temp, u.Quantity):
        ylabel = parameter + f" [{temp.unit}]"
    else:
        ylabel = parameter + " [a.u.]"

    ax.set_ylabel(ylabel)
    ref_time = weather.ref_time

    if title:
        ax.set_title("Last update from " + f"{ref_time}" + "UTC")

    return ax
