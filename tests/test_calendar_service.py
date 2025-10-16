from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

from app.services.calendar import CalendarFetchError, fetch_events


def _mock_response(content: str) -> Mock:
    response = Mock()
    response.content = content.encode("utf-8")
    response.raise_for_status = Mock()
    return response


def test_fetch_events_returns_sorted_events(monkeypatch):
    now = datetime(2024, 5, 1, tzinfo=timezone.utc)
    ics = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:event-1
DTSTART:20240503T100000Z
DTEND:20240503T110000Z
SUMMARY:Single Event
END:VEVENT
BEGIN:VEVENT
UID:event-2
DTSTART:20240501T090000Z
DTEND:20240501T100000Z
RRULE:FREQ=DAILY;COUNT=2
SUMMARY:Recurring Event
END:VEVENT
END:VCALENDAR
"""

    response = _mock_response(ics)
    response.json = Mock()
    response.status_code = 200

    monkeypatch.setattr("requests.get", lambda *args, **kwargs: response)

    events = fetch_events("http://example.com/calendar.ics", days=5, logger=Mock(), reference_time=now)

    assert [event["event"] for event in events] == [
        "Recurring Event",
        "Recurring Event",
        "Single Event",
    ]
    assert events[0]["time"] == "09:00AM - 10:00AM"


def test_fetch_events_raises_when_missing_url():
    with pytest.raises(CalendarFetchError):
        fetch_events("", days=5, logger=Mock())
