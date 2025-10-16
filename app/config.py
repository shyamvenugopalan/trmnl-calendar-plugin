import os
from dataclasses import dataclass


@dataclass
class BaseConfig:
    ICAL_URL: str = os.getenv("ICAL_URL", "")
    API_KEY: str = os.getenv("API_KEY", "")
    WEATHER_CACHE_DIR: str = os.getenv("WEATHER_CACHE_DIR", ".cache")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "%(asctime)s %(levelname)s %(message)s")
