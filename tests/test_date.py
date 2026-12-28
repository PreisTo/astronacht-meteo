from datetime import UTC, datetime, timedelta

import pytest
import pytz

from astronacht_meteo.date import Date
from astronacht_meteo.location import Location


@pytest.fixture
def location():
    return Location(lon=11.38, lat=47.31)


@pytest.mark.parametrize("timezone", ["UTC", UTC])
def test_constructor_accepts_timezone_name_or_object(timezone):
    start = datetime(2026, 1, 15, 21, tzinfo=UTC)
    date = Date(start.date().isoformat(), start, timezone=timezone)
    assert date.timezone.utcoffset(None) == timedelta(0)


@pytest.mark.parametrize(
    ("day", "offset_hours"), [("15.01.2026", 1), ("15.07.2026", 2)]
)
def test_vienna_uses_the_offset_for_the_observation_date(location, day, offset_hours):
    date = Date.from_dict(
        {"day": day, "start_time": "21:00", "stop_time": "23:00"}, location
    )
    assert date.start_time.utcoffset() == timedelta(hours=offset_hours)
    assert date.stop_time.utcoffset() == timedelta(hours=offset_hours)
    assert date.duration == timedelta(hours=2)


def test_duration_is_elapsed_time_across_dst_transition(location):
    date = Date.from_dict(
        {"day": "29.03.2026", "start_time": "01:30", "duration": 120}, location
    )
    assert date.stop_time.strftime("%H:%M %z") == "04:30 +0200"
    assert date.duration == timedelta(hours=2)


def test_stop_time_before_start_time_is_on_the_next_day(location):
    date = Date.from_dict(
        {"day": "31.12.2026", "start_time": "21:00", "stop_time": "01:00"}, location
    )
    assert date.stop_time.strftime("%d.%m.%Y %H:%M") == "01.01.2027 01:00"
    assert date.duration == timedelta(hours=4)


def test_rejects_nonexistent_start(location):
    with pytest.raises(pytz.NonExistentTimeError):
        Date.from_dict(
            {"day": "29.03.2026", "start_time": "02:30", "duration": 120}, location
        )


def test_rejects_ambiguous_stop(location):
    with pytest.raises(pytz.AmbiguousTimeError):
        Date.from_dict(
            {"day": "25.10.2026", "start_time": "01:30", "stop_time": "02:30"},
            location,
        )
