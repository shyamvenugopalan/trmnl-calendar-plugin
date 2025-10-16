from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Iterable, List, Optional, Sequence

import requests
from icalendar import Calendar
from dateutil.rrule import rrulestr


class CalendarFetchError(RuntimeError):
    """Raised when the remote calendar cannot be fetched or parsed."""


@dataclass
class CalendarEvent:
    summary: str
    start: datetime
    end: datetime

    @property
    def as_dict(self) -> dict:
        return {
            "event": self.summary,
            "date": self.start.strftime("%B %d"),
            "time": f"{self.start.strftime('%I:%M%p')} - {self.end.strftime('%I:%M%p')}",
        }


def fetch_events(ical_url: str, days: int, logger, reference_time: Optional[datetime] = None) -> List[dict]:
    if not ical_url:
        raise CalendarFetchError("ICAL_URL is not configured.")

    logger.info("Fetching calendar events from %s", ical_url)

    try:
        response = requests.get(ical_url, timeout=30)
        response.raise_for_status()
    except Exception as exc:  # pragma: no cover - requests raises various exceptions
        raise CalendarFetchError("Failed to fetch calendar feed.") from exc

    try:
        calendar = Calendar.from_ical(response.content)
    except Exception as exc:  # pragma: no cover - parsing errors are rare
        raise CalendarFetchError("Unable to parse iCal feed.") from exc

    now = reference_time or datetime.now(timezone.utc)
    look_ahead_date = now + timedelta(days=days)

    events: List[CalendarEvent] = []
    for component in calendar.walk():
        if component.name != "VEVENT":
            continue

        event_start = _coerce_datetime(component.get("dtstart").dt)
        event_end = _coerce_datetime(component.get("dtend").dt)

        if "RRULE" in component:
            rules = component.get("RRULE").to_ical().decode()
            for occurrence in _expand_recurring_event(rules, event_start, event_end, now, look_ahead_date):
                events.append(
                    CalendarEvent(
                        summary=str(component.get("summary") or "Untitled"),
                        start=occurrence[0],
                        end=occurrence[1],
                    )
                )
        elif now <= event_start <= look_ahead_date:
            events.append(
                CalendarEvent(
                    summary=str(component.get("summary") or "Untitled"),
                    start=event_start,
                    end=event_end,
                )
            )

    events.sort(key=lambda event: event.start)
    logger.info("Returning %s events", len(events))
    return [event.as_dict for event in events]


def _coerce_datetime(value) -> datetime:
    """
    Ensure the provided iCal date or datetime is timezone-aware.
    """
    if isinstance(value, date) and not isinstance(value, datetime):
        value = datetime.combine(value, datetime.min.time(), tzinfo=timezone.utc)

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value


def _expand_recurring_event(rules: str, event_start: datetime, event_end: datetime, lower: datetime, upper: datetime) -> Iterable[Sequence[datetime]]:
    duration = event_end - event_start
    rule = rrulestr(rules, dtstart=event_start)

    for occurrence_start in rule.between(lower, upper):
        occurrence_end = occurrence_start + duration
        yield occurrence_start, occurrence_end
