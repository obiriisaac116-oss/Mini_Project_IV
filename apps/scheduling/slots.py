"""Slot planning: turning operating hours into bookable time slots.

Slots are fixed-length workshop bays of SLOT_MINUTES minutes. A slot is
bookable when the workshop is open that weekday, the date is not marked
unavailable, the slot starts within opening hours, it is not already
held by a pending/approved appointment, and it has not already passed.
"""

from datetime import date, datetime, time, timedelta

from .models import Appointment, WorkshopOperatingHours, WorkshopUnavailableDate

SLOT_MINUTES = 60
# Customers must book at least this far ahead today.
SAME_DAY_LEAD_MINUTES = 60


def get_hours_for(day: date):
    """Return the WorkshopOperatingHours row for a date's weekday."""
    return WorkshopOperatingHours.objects.filter(
        day_of_week=day.weekday()
    ).first()


def day_unavailability(day: date):
    """Return the WorkshopUnavailableDate row if the date is blocked."""
    return WorkshopUnavailableDate.objects.filter(date=day).first()


def day_is_bookable(day: date):
    """Return (True, None) or (False, human-readable reason)."""
    today = date.today()
    if day < today:
        return False, "That date is in the past."
    hours = get_hours_for(day)
    if hours is None or not hours.is_open:
        return False, "The workshop is closed on that day."
    blocked = day_unavailability(day)
    if blocked is not None:
        return False, f"The workshop is unavailable on that date ({blocked.reason})."
    return True, None


def grid_times(hours) -> list[time]:
    """Slot start times on the opening-hours grid for one weekday."""
    if hours is None or not hours.is_open:
        return []
    start = datetime.combine(date.today(), hours.opening_time)
    end = datetime.combine(date.today(), hours.closing_time)
    slot = timedelta(minutes=SLOT_MINUTES)
    times = []
    current = start
    while current + slot <= end:
        times.append(current.time())
        current += slot
    return times


def available_slots(day: date, exclude_appointment_pk=None) -> list[time]:
    """Slot start times still bookable on the given date."""
    bookable, _ = day_is_bookable(day)
    if not bookable:
        return []
    hours = get_hours_for(day)
    grid = grid_times(hours)
    held = set(
        Appointment.objects.filter(
            appointment_date=day,
            status__in=Appointment.HOLDING_STATUSES,
        )
        .exclude(pk=exclude_appointment_pk)
        .values_list("start_time", flat=True)
    )
    now = datetime.now()
    lead = timedelta(minutes=SAME_DAY_LEAD_MINUTES)
    result = []
    for slot_time in grid:
        slot_start = datetime.combine(day, slot_time)
        if day == now.date() and slot_start < now + lead:
            continue
        if slot_time in held:
            continue
        result.append(slot_time)
    return result


def slot_label(slot_time: time) -> str:
    end = (datetime.combine(date.today(), slot_time)
           + timedelta(minutes=SLOT_MINUTES)).time()
    return f"{slot_time.strftime('%H:%M')} - {end.strftime('%H:%M')}"
