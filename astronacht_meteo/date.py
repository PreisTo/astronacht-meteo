from datetime import datetime, timedelta, tzinfo

import pytz

from .location import Location


class Date:
    def __init__(
        self,
        day: datetime | str,
        start_time: datetime,
        duration: timedelta | None = None,
        stop_time: datetime | None = None,
        timezone: tzinfo | str = "Europe/Vienna",
    ):
        # TODO: what todo if no duration or stop_time defined? Sunrise?
        self._start_time = start_time
        self._day = day
        self._stop_time = stop_time
        if stop_time is not None:
            duration = stop_time - start_time
        elif duration is not None:
            self._stop_time = self._start_time + duration
        self._duration = duration
        self._timezone = (
            pytz.timezone(timezone) if isinstance(timezone, str) else timezone
        )

    @property
    def timezone(self):
        return self._timezone

    @property
    def day(self):
        return self._day

    @property
    def start_time(self):
        return self._start_time

    @property
    def stop_time(self):
        return self._stop_time

    @property
    def duration(self):
        return self._duration

    @classmethod
    def from_dict(cls, config_dict: dict, location: Location):
        timezone = pytz.timezone(config_dict.get("timezone", "Europe/Vienna"))
        day_string = config_dict["day"]

        if day_string.lower() == "today":
            day_string = datetime.now(timezone).strftime("%d.%m.%Y")
        elif day_string.lower() == "tomorrow":
            day = datetime.now(timezone).date() + timedelta(days=1)
            day_string = day.strftime("%d.%m.%Y")
        try:
            day = datetime.strptime(day_string, "%d.%m.%Y").date()
        except ValueError as e:
            raise TypeError(
                "The day must be either today, tomorrow or a date specified by dd.mm.yyyy"
            ) from e

        if config_dict["start_time"].lower() == "earliest":
            raise NotImplementedError
        try:
            start_clock = datetime.strptime(config_dict["start_time"], "%H:%M").time()
        except ValueError as e:
            raise TypeError(
                "The start_time must be either earliest or specified by hh:mm"
            ) from e
        start_time = timezone.localize(datetime.combine(day, start_clock), is_dst=None)

        stop_time = None
        if "stop_time" in config_dict:
            if config_dict["stop_time"].lower() == "latest":
                raise NotImplementedError
            try:
                stop_clock = datetime.strptime(config_dict["stop_time"], "%H:%M").time()
            except ValueError as e:
                raise TypeError(
                    "The stop_time must be either latest or specified by hh:mm"
                ) from e
            # a stop before the start means the observation runs past midnight
            stop_day = day + timedelta(days=1) if stop_clock < start_clock else day
            stop_time = timezone.localize(
                datetime.combine(stop_day, stop_clock), is_dst=None
            )
        elif "duration" in config_dict:
            duration = timedelta(minutes=float(config_dict["duration"]))
            stop_time = timezone.normalize(start_time + duration)

        return cls(
            day=day_string,
            start_time=start_time,
            stop_time=stop_time,
            timezone=timezone,
        )
