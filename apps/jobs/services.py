"""Business rules for assignments, job cards and repair-status changes.

These helpers are the single place where the workflow rules live, so
the admin actions, mechanic views and later quotation stages all share
identical behaviour.
"""

from django.db import transaction
from django.utils import timezone

from .models import JobCard, JobUpdate, MechanicAssignment

# Forward-only repair workflow. Administrators may additionally skip the
# customer-approval gate when managing job cards.
TRANSITIONS = {
    JobCard.STATUS_AWAITING_INSPECTION: [JobCard.STATUS_INSPECTION_COMPLETED],
    JobCard.STATUS_INSPECTION_COMPLETED: [JobCard.STATUS_AWAITING_APPROVAL],
    JobCard.STATUS_AWAITING_APPROVAL: [JobCard.STATUS_IN_PROGRESS],
    JobCard.STATUS_IN_PROGRESS: [JobCard.STATUS_COMPLETED],
    JobCard.STATUS_COMPLETED: [JobCard.STATUS_READY],
    JobCard.STATUS_READY: [],
}

# Moving into repair_in_progress requires an accepted quotation; the
# quotation model arrives in the next stage and implements this hook.
GATED_TRANSITION = (JobCard.STATUS_AWAITING_APPROVAL,
                    JobCard.STATUS_IN_PROGRESS)


def transition_allowed(job_card, new_status):
    return new_status in TRANSITIONS.get(job_card.status, [])


def quotation_accepted(job_card):
    """True when the job card carries an accepted quotation version."""
    from apps.quotations.services import quotation_accepted_for

    return quotation_accepted_for(job_card)


def ensure_job_card(appointment):
    """Create the appointment's job card if it does not exist yet."""
    job_card, created = JobCard.objects.get_or_create(appointment=appointment)
    return job_card, created


def assign_mechanic(appointment, mechanic, assigned_by=None):
    """Assign or reassign the appointment's mechanic, keeping history.

    Returns the new active MechanicAssignment. Raises ValueError when
    the target user is not in the Mechanics group.
    """
    if not mechanic.groups.filter(name="Mechanics").exists():
        raise ValueError("Selected user is not in the Mechanics group.")
    now = timezone.now()
    with transaction.atomic():
        previous = appointment.assignments.filter(is_active=True).first()
        if previous is not None:
            previous.is_active = False
            previous.unassigned_at = now
            previous.save(update_fields=["is_active", "unassigned_at"])
        ensure_job_card(appointment)
        assignment = MechanicAssignment.objects.create(
            appointment=appointment,
            mechanic=mechanic,
            assigned_by=assigned_by,
        )
    from apps.notifications.services import notify

    notify(mechanic, "New job assigned",
           f"You have been assigned the repair job for "
           f"{appointment.vehicle} ({appointment.service}) on "
           f"{appointment.appointment_date}.",
           "/dashboard/jobs/")
    notify(appointment.owner.user, "Mechanic assigned",
           f"{mechanic.get_full_name() or mechanic.username} has been "
           f"assigned to your appointment for {appointment.vehicle}.",
           "/dashboard/")
    return assignment


def update_job_status(job_card, new_status, updated_by, description,
                      bypass_gate=False):
    """Apply a repair-status change and write its JobUpdate row.

    Returns (job_card, error_message). On success the error is None.
    """
    if not transition_allowed(job_card, new_status):
        allowed = TRANSITIONS.get(job_card.status, [])
        allowed_labels = ", ".join(
            dict(JobCard.STATUS_CHOICES).get(s, s) for s in allowed
        ) or "no further status"
        return (job_card,
                f"'{job_card.get_status_display()}' cannot move to that "
                f"status. Allowed next: {allowed_labels}.")
    if ((job_card.status, new_status) == GATED_TRANSITION
            and not bypass_gate and not quotation_accepted(job_card)):
        return (job_card,
                "Repair work starts only after the customer accepts the "
                "quotation. This gate opens in the quotation stage.")
    previous = job_card.status
    with transaction.atomic():
        job_card.status = new_status
        job_card.save(update_fields=["status", "updated_at"])
        JobUpdate.objects.create(
            job_card=job_card,
            previous_status=previous,
            new_status=new_status,
            description=description or "Status updated.",
            updated_by=updated_by,
        )
        if new_status == JobCard.STATUS_COMPLETED:
            appointment = job_card.appointment
            from apps.scheduling.models import Appointment, AppointmentHistory
            if appointment.status == Appointment.STATUS_APPROVED:
                appointment.status = Appointment.STATUS_COMPLETED
                appointment.save(update_fields=["status", "updated_at"])
                AppointmentHistory.objects.create(
                    appointment=appointment,
                    action="completed",
                    previous_status=Appointment.STATUS_APPROVED,
                    new_status=Appointment.STATUS_COMPLETED,
                    reason="Repair work completed by the workshop.",
                    changed_by=updated_by,
                )
    from apps.notifications.services import notify_customer

    special = {
        JobCard.STATUS_READY: "Vehicle ready for collection",
        JobCard.STATUS_COMPLETED: "Repair completed",
    }
    title = special.get(new_status, "Repair progress update")
    message = (f"Repair for {job_card.vehicle} moved from "
               f"{job_card.get_status_display()} to "
               f"{dict(JobCard.STATUS_CHOICES)[new_status]}. "
               f"{description}")
    notify_customer(job_card, title, message, "/dashboard/")
    return job_card, None
