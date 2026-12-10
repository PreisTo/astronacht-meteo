import unittest
from datetime import UTC, datetime, timedelta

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
