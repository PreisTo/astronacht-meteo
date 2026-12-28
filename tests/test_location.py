import astropy.units as u
import pytest

from astronacht_meteo.location import Location


@pytest.mark.parametrize(("elevation", "expected"), [(2282, 2282), (None, 0)])
def test_observer_uses_elevation(elevation, expected):
    location = Location(lon=11.38, lat=47.31, elevation=elevation)
    height = location.observer.location.height.to_value(u.m)
    assert height == pytest.approx(expected, abs=1e-3)


def test_hafelekar_is_named_correctly():
    location = Location.from_dict({"name": "hafelekar"})
    assert location.observer.name == "Hafelekar"


@pytest.mark.parametrize(
    ("name", "elevation", "expected"),
    [
        ("Technik", 600, "Technik (600 m)"),
        ("Technik", None, "Technik"),
        (None, 600, "47.3100°N, 11.3800°E (600 m)"),
    ],
)
def test_string_contains_name_and_elevation(name, elevation, expected):
    location = Location(lon=11.38, lat=47.31, name=name, elevation=elevation)
    assert str(location) == expected
