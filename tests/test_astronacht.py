import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from astronacht_meteo.astronacht import Astronacht


class TestAstronacht(unittest.TestCase):
    def test_config_without_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.yml"
            config.write_text(
                "location:\n  name: technik\n"
                "date:\n  day: today\n  start_time: '17:30'\n  duration: 60\n"
            )
            with patch("astronacht_meteo.astronacht.Weather"):
                astronacht = Astronacht.from_config(config)

        self.assertIsNone(astronacht.targets)


if __name__ == "__main__":
    unittest.main()
