from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from ..services.calendar import CalendarFetchError, fetch_events

calendar_bp = Blueprint("calendar", __name__)


@calendar_bp.route("/fetch-events", methods=["GET"])
def fetch_events_route():
    logger = current_app.logger
    logger.info("Received request to fetch events")

    api_key = request.headers.get("X-API-KEY")
    expected_key = current_app.config.get("API_KEY")
    if expected_key and api_key != expected_key:
        logger.warning("Unauthorized access attempt")
        return jsonify({"error": "Unauthorized"}), 401

    days = request.args.get("days", default=7, type=int)
    if days < 0:
        logger.warning("Invalid days parameter: %s", days)
        return jsonify({"error": "days must be positive"}), 400

    try:
        events = fetch_events(current_app.config.get("ICAL_URL"), days, logger)
    except CalendarFetchError as exc:
        logger.error("Failed to fetch calendar: %s", exc)
        return jsonify({"error": str(exc)}), 500

    response_data = {
        "text": f"Family Calendar - {days} days",
        "author": "Shyam Nair",
        "collection": events,
    }

    logger.info("Successfully fetched and processed %s events", len(events))
    return jsonify(response_data)
