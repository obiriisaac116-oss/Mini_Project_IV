"""Job management models for AutoCare Workshop.

Entities covered: 6 Mechanic Assignments, 7 Job Cards, 8 Job Updates.

- MechanicAssignment keeps full assignment history: reassigning marks
  the previous row inactive and inserts a new active row, so only one
  active assignment exists per appointment (partial unique constraint).
- JobCard is one-to-one with an appointment, created when the
  appointment is approved. It deliberately does NOT duplicate the
  mechanic relationship: the active mechanic comes from the
  appointment's active MechanicAssignment.
- JobUpdate records every repair-status change with the previous and
  new status, a description, the user, and a timestamp.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q


class MechanicAssignment(models.Model):
    appointment = models.ForeignKey(
        "scheduling.Appointment",
        on_delete=models.CASCADE,
        related_name="assignments",
    )
    mechanic = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="mechanic_assignments",
        limit_choices_to={"groups__name": "Mechanics"},
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="assignments_made",
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    unassigned_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-is_active", "-assigned_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["appointment"],
                condition=Q(is_active=True),
                name="one_active_assignment_per_appointment",
            ),
        ]

    def __str__(self):
        return f"{self.mechanic} -> {self.appointment}"


class JobCard(models.Model):
    STATUS_AWAITING_INSPECTION = "awaiting_inspection"
    STATUS_INSPECTION_COMPLETED = "inspection_completed"
    STATUS_AWAITING_APPROVAL = "awaiting_customer_approval"
    STATUS_IN_PROGRESS = "repair_in_progress"
    STATUS_COMPLETED = "completed"
    STATUS_READY = "ready_for_collection"

    STATUS_CHOICES = [
        (STATUS_AWAITING_INSPECTION, "Awaiting Inspection"),
        (STATUS_INSPECTION_COMPLETED, "Inspection Completed"),
        (STATUS_AWAITING_APPROVAL, "Awaiting Customer Approval"),
        (STATUS_IN_PROGRESS, "Repair in Progress"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_READY, "Ready for Collection"),
    ]

    appointment = models.OneToOneField(
        "scheduling.Appointment",
        on_delete=models.CASCADE,
        related_name="job_card",
    )
    status = models.CharField(max_length=30, choices=STATUS_CHOICES,
                              default=STATUS_AWAITING_INSPECTION)
    inspection_findings = models.TextField(blank=True)
    problems_identified = models.TextField(blank=True)
    recommended_repairs = models.TextField(blank=True)
    repair_description = models.TextField(blank=True)
    labour_cost = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["appointment__appointment_date"]

    def __str__(self):
        return f"Job card #{self.pk} for {self.appointment}"

    @property
    def vehicle(self):
        return self.appointment.vehicle

    @property
    def service(self):
        return self.appointment.service

    @property
    def customer(self):
        return self.appointment.owner

    @property
    def active_mechanic(self):
        return (
            self.appointment.assignments.filter(is_active=True)
            .select_related("mechanic")
            .first()
        )

    @property
    def parts_cost(self):
        """Cost of spare parts actually used on this repair."""
        from apps.inventory.services import parts_cost_for

        return parts_cost_for(self)


class JobUpdate(models.Model):
    job_card = models.ForeignKey(
        JobCard, on_delete=models.CASCADE, related_name="updates"
    )
    previous_status = models.CharField(max_length=30, blank=True)
    new_status = models.CharField(max_length=30, blank=True)
    description = models.TextField()
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="job_updates",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        status = dict(JobCard.STATUS_CHOICES).get(
            self.new_status, self.new_status or "note"
        )
        return f"{self.job_card}: {status}"
