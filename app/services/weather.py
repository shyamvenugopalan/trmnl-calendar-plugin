import os
from typing import Any, Dict, Optional

import requests
import requests_cache
from retry_requests import retry


class WeatherClient:
    def __init__(self, logger, latitude: float, longitude: float, cache_dir: str = ".cache"):
        self.logger = logger
        self.latitude = latitude
        self.longitude = longitude
        self.cache_dir = cache_dir
        self.session = self._build_session()
        self.cached_forecast: Optional[Dict[str, Any]] = None
        self.logger.info(
            "WeatherClient created latitude=%s longitude=%s cache_dir=%s",
            latitude,
            longitude,
            cache_dir,
        )

    def _build_session(self):
        os.makedirs(self.cache_dir, exist_ok=True)
        cache_path = os.path.join(self.cache_dir, "weather")
        cache_session = requests_cache.CachedSession(cache_path, expire_after=3600)
        return retry(cache_session, retries=5, backoff_factor=0.2)

    def get_forecast(self) -> Dict[str, Any]:
        self.logger.info("Fetching weather forecast")
        try:
            forecast = {
                "current": self._get_current_forecast(),
                "today": self._get_daily_forecast(offset=0),
                "tomorrow": self._get_daily_forecast(offset=1),
            }
            self.cached_forecast = forecast
            self.logger.info("Weather forecast fetched successfully")
            return forecast
        except Exception as exc:
            self.logger.error("Error fetching weather forecast: %s", exc)
            if self.cached_forecast:
                self.logger.warning("Serving cached forecast due to error")
                return self.cached_forecast
            return {"error": "Unable to fetch weather forecast and no cached data available"}

    def _get_current_forecast(self) -> Dict[str, Any]:
        params = {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "current_weather": True,
            "temperature_unit": "fahrenheit",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "auto",
        }
        response = self._get("https://api.open-meteo.com/v1/forecast", params)
        current = response.get("current_weather", {})
        description = self._get_weather_description(current.get("weathercode"), current.get("is_day"))
        return {
            "temperature": current.get("temperature"),
            "precipitation": current.get("precipitation"),
            "humidity": current.get("relative_humidity"),
            "rain": current.get("rain"),
            "showers": current.get("showers"),
            "wind_speed": current.get("windspeed"),
            "wind_direction": self._get_compass_direction(current.get("winddirection")),
            "weather_description": description["description"],
            "icon": description["icon"],
            "time": current.get("time"),
        }

    def _get_daily_forecast(self, offset: int) -> Dict[str, Any]:
        params = {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "daily": [
                "weather_code",
                "temperature_2m_max",
                "temperature_2m_min",
                "uv_index_max",
                "precipitation_sum",
                "rain_sum",
                "showers_sum",
            ],
            "temperature_unit": "fahrenheit",
            "timezone": "auto",
        }
        response = self._get("https://api.open-meteo.com/v1/forecast", params)
        daily = response.get("daily", {})
        description = self._get_weather_description(daily.get("weather_code", [None])[offset])
        return {
            "min_temperature": daily.get("temperature_2m_min", [None])[offset],
            "max_temperature": daily.get("temperature_2m_max", [None])[offset],
            "uv_index_max": daily.get("uv_index_max", [None])[offset],
            "precipitation_sum": daily.get("precipitation_sum", [None])[offset],
            "rain_sum": daily.get("rain_sum", [None])[offset],
            "showers_sum": daily.get("showers_sum", [None])[offset],
            "weather_description": description["description"],
            "icon": description["icon"],
        }

    def _get(self, url: str, params: Dict[str, Any]) -> Dict[str, Any]:
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            self.logger.debug("Weather response from %s: %s", url, data)
            return data
        except Exception as exc:  # pragma: no cover - handled by caller
            raise RuntimeError(f"Unable to fetch weather data from {url}") from exc

    def _get_weather_description(self, weather_code: Any, is_day: Optional[int] = 1) -> Dict[str, str]:
        is_daytime = bool(is_day)
        icon_variant = "day" if is_daytime else "night"
        icon_base = "https://raw.githubusercontent.com/erikflowers/weather-icons/refs/heads/master/svg/{0}.svg"

        descriptions = {
            0: ("Clear sky", f"wi-{icon_variant}-sunny" if is_daytime else "wi-night-clear"),
            1: ("Mainly clear", f"wi-{icon_variant}-sunny" if is_daytime else "wi-night-clear"),
            2: ("Partly cloudy", f"wi-{icon_variant}-cloudy"),
            3: ("Overcast", "wi-cloudy"),
            45: ("Fog", "wi-fog"),
            48: ("Rime fog", "wi-fog"),
            51: ("Drizzle", f"wi-{icon_variant}-sprinkle"),
            53: ("Drizzle", f"wi-{icon_variant}-sprinkle"),
            55: ("Drizzle", "wi-rain"),
            56: ("Freezing drizzle", "wi-hail"),
            57: ("Freezing drizzle", "wi-hail"),
            61: ("Rain", "wi-rain"),
            63: ("Rain", "wi-rain"),
            65: ("Rain", "wi-rain"),
            66: ("Freezing rain", "wi-hail"),
            67: ("Freezing rain", "wi-hail"),
            71: ("Snow", "wi-snow"),
            73: ("Snow", "wi-snow"),
            75: ("Snow", "wi-snow"),
            77: ("Snow grains", "wi-snow"),
            80: ("Rain showers", "wi-showers"),
            81: ("Rain showers", "wi-showers"),
            82: ("Rain showers", "wi-showers"),
            85: ("Snow showers", "wi-snow-wind"),
            86: ("Snow showers", "wi-snow-wind"),
            95: ("Thunderstorm", "wi-storm-showers"),
            96: ("Thunderstorm hail", "wi-hail"),
            99: ("Thunderstorm hail", "wi-hail"),
        }

        description, icon_key = descriptions.get(weather_code, ("Unknown weather code", ""))
        icon_url = icon_base.format(icon_key) if icon_key else ""

        return {"description": description, "icon": icon_url}

    def _get_compass_direction(self, degrees: Optional[float]) -> str:
        if degrees is None:
            self.logger.warning("Wind direction is None")
            return "Unknown"

        directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
        index = round(degrees % 360 / 45) % len(directions)
        return directions[index]
