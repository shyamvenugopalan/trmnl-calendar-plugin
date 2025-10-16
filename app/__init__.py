import logging
from typing import Optional, Type

from flask import Flask

from .config import BaseConfig
from .routes.calendar import calendar_bp
from .routes.weather import weather_bp


def create_app(config_class: Optional[Type[BaseConfig]] = None) -> Flask:
    """
    Application factory used by both the Flask CLI and Gunicorn.
    """
    config_class = config_class or BaseConfig

    app = Flask(__name__)
    app.config.from_object(config_class())

    _configure_logging(app)
    _register_blueprints(app)

    return app


def _configure_logging(app: Flask) -> None:
    log_level = app.config.get("LOG_LEVEL", "INFO")
    log_format = app.config.get("LOG_FORMAT", "%(asctime)s %(levelname)s %(message)s")

    logging.basicConfig(level=log_level, format=log_format)
    # Ensure Flask's app.logger uses the same level
    app.logger.setLevel(log_level)


def _register_blueprints(app: Flask) -> None:
    app.register_blueprint(calendar_bp)
    app.register_blueprint(weather_bp)
