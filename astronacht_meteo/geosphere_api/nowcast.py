from .geosphere_hub import GeosphereForecast


class Nowcast(GeosphereForecast):
    resource_id = "nowcast-v1-15min-1km"
    mode = "forecast"
    default_parameters = ("td",)
