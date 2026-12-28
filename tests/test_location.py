import unittest

import astropy.units as u

from astronacht_meteo.location import Location


class TestLocation(unittest.TestCase):
    def test_observer_uses_elevation(self):
        for elevation, expected in ((2282, 2282), (None, 0)):
            with self.subTest(elevation=elevation):
                location = Location(lon=11.38, lat=47.31, elevation=elevation)
                height = location.observer.location.height.to_value(u.m)
                self.assertAlmostEqual(height, expected, places=3)

    def test_hafelekar_is_named_correctly(self):
        location = Location.from_dict({"name": "hafelekar"})
        self.assertEqual(location.observer.name, "Hafelekar")


if __name__ == "__main__":
    unittest.main()
