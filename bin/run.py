#!/usr/bin/env python3

import pathlib

import matplotlib.pyplot as plt

from astronacht_meteo.astronacht import Astronacht

if __name__ == "__main__":
    script_directory = pathlib.Path(__file__).parent.resolve()
    astronacht = Astronacht.from_config(script_directory / "default_config.yml")

    fig, ax = plt.subplots(
        nrows=2, ncols=2, layout="constrained", figsize=(16, 9), sharex=True
    )
    ax = ax.flatten()
    astronacht.weather.plot_parameter(
        ax=ax[0],
        parameter="clouds",
        color="black",
        label="Ensemble median",
        ylim=(0, 100),
        show_uncertainty=True,
    )
    ax[0].set_ylim(0, 100)
    ax[0].legend()

    if astronacht.weather.dewpoint_nc is not None:
        astronacht.weather.plot_nowcast_parameter(ax=ax[1], parameter="dewpoint")
    astronacht.weather.plot_parameter(
        ax=ax[1],
        parameter="dewpoint",
        label="Dewpoint Magnus",
        show_stations=True,
        show_observation_time=False,
    )
    astronacht.weather.plot_parameter(
        ax=ax[1],
        parameter="temperature",
        label="Temperature median",
        show_stations=True,
        show_uncertainty=True,
    )
    ax[1].legend()

    astronacht.weather.plot_parameter(
        ax=ax[2],
        parameter="relative_humidity",
        show_stations=True,
        ylim=(0, 100),
        label="Ensemble median",
        show_uncertainty=True,
    )
    ax[2].set_ylim(0, 100)
    ax[2].legend()
    astronacht.weather.plot_parameter(
        ax=ax[3],
        parameter="pressure",
        show_stations=True,
        label="Ensemble median",
        show_uncertainty=True,
    )
    ax[3].legend()
    fig.suptitle(f"{astronacht.location}\nLast update at {astronacht.weather.ref_time}")
    if astronacht.targets is not None and len(astronacht.targets.targets) > 0:
        fig2, ax = plt.subplots(1, layout="constrained", figsize=(16, 9))
        ax = astronacht.targets.get_airmass_plot(ax=ax)
        ax.legend()
    plt.show()
