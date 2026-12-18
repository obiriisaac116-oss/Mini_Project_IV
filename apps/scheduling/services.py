"""Shared appointment lifecycle actions used by the admin site.

Keeping these here lets both the admin actions and demonstration or
test flows trigger exactly the same behaviour - including history rows
and customer notifications.
"""

from django.utils import timezone

from apps.jobs.services import ensure_job_card
from apps.scheduling.models import Appointment, AppointmentHistory


def _history(appointment, action, previous, new, reason, user,
             previous_date=None, previous_start=None):
    AppointmentHistory.objects.create(
        appointment=appointment,
        action=action,
        previous_status=previous,
        new_status=new,
        previous_date=previous_date or appointment.appointment_date,
        new_date=appointment.appointment_date,
        previous_start=previous_start or appointment.start_time,
        new_start=appointment.start_time,
        reason=reason,
        changed_by=user,
    )


def approve_appointment(appointment, user, reason="Approved by administrator."):
    if appointment.status != Appointment.STATUS_PENDING:
        return appointment, "Only pending appointments can be approved."
    appointment.status = Appointment.STATUS_APPROVED
    appointment.save(update_fields=["status", "updated_at"])
    _history(appointment, "approved", Appointment.STATUS_PENDING,
             Appointment.STATUS_APPROVED, reason, user)
    ensure_job_card(appointment)
    from apps.notifications.services import notify

    when = (f"{appointment.appointment_date} at "
            f"{appointment.start_time.strftime('%H:%M')}")
    notify(appointment.owner.user, "Appointment approved",
           f"Your appointment for {appointment.vehicle} on {when} has "
           "been approved. A mechanic will be assigned shortly.",
           "/dashboard/")
    return appointment, None


def reject_appointment(appointment, user,
                       reason="Rejected by administrator."):
    if appointment.status != Appointment.STATUS_PENDING:
        return appointment, "Only pending appointments can be rejected."
    appointment.status = Appointment.STATUS_REJECTED
    appointment.save(update_fields=["status", "updated_at"])
    _history(appointment, "rejected", Appointment.STATUS_PENDING,
             Appointment.STATUS_REJECTED,
             reason or appointment.admin_notes or "Rejected.", user)
    from apps.notifications.services import notify

    notify(appointment.owner.user, "Appointment rejected",
           f"Your appointment request for {appointment.vehicle} could not "
           f"be accepted. Reason: {reason}",
           "/dashboard/appointments/")
    return appointment, None


def reschedule_appointment(appointment, user, new_date, new_start, reason):
    previous_date, previous_start = (appointment.appointment_date,
                                     appointment.start_time)
    appointment.appointment_date = new_date
    appointment.start_time = new_start
    appointment.save(update_fields=["appointment_date", "start_time",
                                    "updated_at"])
    _history(appointment, "rescheduled",
             appointment.status, appointment.status,
             reason or "Rescheduled by administrator.", user,
             previous_date=previous_date, previous_start=previous_start)
    from apps.notifications.services import notify

    notify(appointment.owner.user, "Appointment rescheduled",
           f"Your appointment for {appointment.vehicle} moved from "
           f"{previous_date} {previous_start} to {new_date} {new_start}. "
           f"Reason: {reason or 'not stated'}",
           "/dashboard/appointments/")
    return appointment, None
