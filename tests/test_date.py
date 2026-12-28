import unittest
from datetime import UTC, datetime, timedelta

import pytz

from astronacht_meteo.date import Date
from astronacht_meteo.location import Location


class TestDate(unittest.TestCase):
    location = Location(lon=11.38, lat=47.31)

    def test_constructor_accepts_timezone_name_or_object(self):
        start = datetime(2026, 1, 15, 21, tzinfo=UTC)
        for configured_timezone in ("UTC", UTC):
            with self.subTest(timezone=configured_timezone):
                date = Date(
                    start.date().isoformat(), start, timezone=configured_timezone
                )
                self.assertEqual(date.timezone.utcoffset(None), timedelta(0))

    def test_vienna_uses_the_offset_for_the_observation_date(self):
        for day, offset_hours in (("15.01.2026", 1), ("15.07.2026", 2)):
            with self.subTest(day=day):
                date = Date.from_dict(
                    {"day": day, "start_time": "21:00", "stop_time": "23:00"},
                    self.location,
                )
                self.assertEqual(
                    date.start_time.utcoffset(), timedelta(hours=offset_hours)
                )
                self.assertEqual(
                    date.stop_time.utcoffset(), timedelta(hours=offset_hours)
                )
                self.assertEqual(date.duration, timedelta(hours=2))

    def test_duration_is_elapsed_time_across_dst_transition(self):
        date = Date.from_dict(
            {"day": "29.03.2026", "start_time": "01:30", "duration": 120},
            self.location,
        )
        self.assertEqual(date.stop_time.strftime("%H:%M %z"), "04:30 +0200")
        self.assertEqual(date.duration, timedelta(hours=2))

    def test_stop_time_before_start_time_is_on_the_next_day(self):
        date = Date.from_dict(
            {"day": "31.12.2026", "start_time": "21:00", "stop_time": "01:00"},
            self.location,
        )
        self.assertEqual(date.stop_time.strftime("%d.%m.%Y %H:%M"), "01.01.2027 01:00")
        self.assertEqual(date.duration, timedelta(hours=4))

    def test_rejects_nonexistent_start_and_ambiguous_stop(self):
        with self.assertRaises(pytz.NonExistentTimeError):
            Date.from_dict(
                {"day": "29.03.2026", "start_time": "02:30", "duration": 120},
                self.location,
            )
        with self.assertRaises(pytz.AmbiguousTimeError):
            Date.from_dict(
                {"day": "25.10.2026", "start_time": "01:30", "stop_time": "02:30"},
                self.location,
            )
