from flask import Blueprint, current_app, jsonify, request

from ..services.weather import WeatherClient

weather_bp = Blueprint("weather", __name__)


@weather_bp.route("/fetch-weather", methods=["GET"])
def fetch_weather_route():
    logger = current_app.logger
    logger.info("Received request to fetch weather")

    api_key = request.headers.get("X-API-KEY")
    expected_key = current_app.config.get("API_KEY")
    if expected_key and api_key != expected_key:
        logger.warning("Unauthorized access attempt")
        return jsonify({"error": "Unauthorized"}), 401

    latitude = request.args.get("latitude", type=float)
    longitude = request.args.get("longitude", type=float)
    if latitude is None or longitude is None:
        logger.warning("Missing latitude or longitude")
        return jsonify({"error": "Missing latitude or longitude"}), 400

    weather_client = WeatherClient(
        logger=logger,
        latitude=latitude,
        longitude=longitude,
        cache_dir=current_app.config.get("WEATHER_CACHE_DIR", ".cache"),
    )
    forecast = weather_client.get_forecast()

    logger.info("Successfully fetched weather data")
    return jsonify(forecast)
