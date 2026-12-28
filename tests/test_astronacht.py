from unittest.mock import Mock

from astronacht_meteo.astronacht import Astronacht


def test_config_without_targets(tmp_path, monkeypatch):
    monkeypatch.setattr("astronacht_meteo.astronacht.Weather", Mock())
    config = tmp_path / "config.yml"
    config.write_text(
        "location:\n  name: technik\n"
        "date:\n  day: today\n  start_time: '17:30'\n  duration: 60\n"
    )
    assert Astronacht.from_config(config).targets is None
