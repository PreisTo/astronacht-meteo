from datetime import datetime

import numpy as np

from astronacht_meteo.utils.distance import angular_distance_fast_rad

from .geosphere_hub import GeosphereAPI


class TAWES(GeosphereAPI):
    """
    The latest 10 min measurements of the Austrian weather stations:
    https://data.hub.geosphere.at/dataset/tawes-v1-10min
    """

    resource_id = "tawes-v1-10min"
    mode = "current"

    def __init__(self, dtype="station"):
        self.dtype = dtype
        super().__init__()

    def get_closest_stations(self, lon, lat, number=3) -> list[dict]:
        """Returns the metadata of the closest active stations, nearest first."""
        stations = [s for s in self.metadata["stations"] if s["is_active"]]
        distances = angular_distance_fast_rad(
            np.deg2rad(lon),
            np.deg2rad(lat),
            np.deg2rad([s["lon"] for s in stations]),
            np.deg2rad([s["lat"] for s in stations]),
        )
        return [stations[i] for i in np.argsort(distances)[:number]]

    def get_current_data(self, station_ids, parameters) -> dict[str, dict]:
        """
        Returns the latest values by station id and parameter, together with the
        "time" they were measured at. This time can differ between stations.

        Missing values are nan, stations without any value are left out.
        """
        res = self._query_dict(
            {
                "parameters": ",".join(parameters),
                "station_ids": ",".join(station_ids),
            }
        )
        times = [datetime.fromisoformat(i) for i in res["timestamps"]]
        data = {}
        for feature in res["features"]:
            properties = feature["properties"]
            values = np.array(
                [properties["parameters"][p]["data"] for p in parameters], dtype=float
            )
            (measured,) = np.nonzero(np.isfinite(values).any(axis=0))
            if len(measured) == 0:
                continue
            latest = max(measured, key=lambda i: times[i])
            data[properties["station"]] = {
                "time": times[latest],
                **dict(zip(parameters, values[:, latest], strict=True)),
            }
        return data
