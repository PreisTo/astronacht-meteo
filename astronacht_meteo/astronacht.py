import warnings
from pathlib import Path

from astronacht_meteo.targets import Targets
from astronacht_meteo.utils.config import load_config
from astronacht_meteo.weather import Weather

from .date import Date
from .location import Location, _known_locations


class Astronacht:
    """
    The Astronacht itself.
    It holds all the relevant functions and objects like date and location

    It'll e.g. query the weather APIs to get the forecast
    """

    def __init__(
        self,
        date=None,
        location="Technik",
        targets: Targets | None = None,
        n_stations=3,
    ) -> None:
        self._location = self._check_location(location)
        self._date = self._check_date(date)
        self._weather = Weather(self._location, self._date, n_stations)
        self._targets = targets
        if self._targets is not None:
            self._targets.weather = self._weather

    def set_targets(self):
        if self._targets is not None:
            warnings.warn(
                "You have already set a Targets object, if it has targets"
                " we will save them but location and time will be overwritten"
            )

    def _check_location(self, location: Location | str) -> Location:
        if isinstance(location, Location):
            return location
        elif isinstance(location, str):
            if location.lower() in _known_locations:
                return _known_locations[location.lower()]
            else:
                raise ValueError(
                    f"{location} is not a known location... "
                    + f"I know about {_known_locations.keys()}"
                )
        else:
            raise NotImplementedError(
                "You need to provide location as either Location or str"
            )

    def _check_date(self, date: Date | str) -> Date:
        if isinstance(date, Date):
            return date
        elif isinstance(date, str):
            # TODO: implement from string in Date
            raise NotImplementedError("This is a todo... need to handle that in Date")
        else:
            raise NotImplementedError("You need to provide date as either Date or str")

    @property
    def weather(self):
        return self._weather

    @property
    def location(self):
        return self._location

    @property
    def date(self):
        return self._date

    @property
    def targets(self):
        return self._targets

    @classmethod
    def from_config(cls, config_file: Path | str):
        config_dict = load_config(config_file)
        location = Location.from_dict(config_dict["location"])
        date = Date.from_dict(config_dict["date"], location)
        targets = None
        if "targets" in config_dict:
            targets = Targets.from_dict(
                config_dict["targets"], observer=location.observer, date=date
            )

        return cls(
            date=date,
            location=location,
            targets=targets,
            n_stations=config_dict.get("stations", 3),
        )
