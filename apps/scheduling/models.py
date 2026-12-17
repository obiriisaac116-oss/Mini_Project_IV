"""Scheduling models for AutoCare Workshop.

Entities covered: 5 Appointments, 9 Appointment History,
18 Workshop Operating Hours, 19 Workshop Holidays / Unavailable Dates.

Key design points:
- Appointment ownership is reached through vehicle.owner; the
  appointment carries no duplicated customer column.
- One partial unique constraint (date + start time among statuses that
  hold a slot) makes double booking impossible at the PostgreSQL level,
  even when two customers submit the same slot simultaneously.
- Appointment History rows record every change with the previous and
  new values, the reason, and the user who made the change.
"""

from django.conf import settings
from django.db import models
from django.db.models import F, Q

# Statuses that reserve a workshop slot. Defined at module level so the
# nested Meta constraints can reference them.
_HOLDING_STATUSES = ["pending", "approved"]


class WorkshopOperatingHours(models.Model):
    """One row per day of the week (unique day_of_week)."""

    DAY_CHOICES = [
        (0, "Monday"), (1, "Tuesday"), (2, "Wednesday"), (3, "Thursday"),
        (4, "Friday"), (5, "Saturday"), (6, "Sunday"),
    ]

    day_of_week = models.PositiveSmallIntegerField(choices=DAY_CHOICES, unique=True)
    opening_time = models.TimeField()
    closing_time = models.TimeField()
    is_open = models.BooleanField(default=True)

    class Meta:
        ordering = ["day_of_week"]
        constraints = [
            models.CheckConstraint(
                check=Q(closing_time__gt=F("opening_time")),
                name="closing_after_opening",
            ),
        ]

    @property
    def day_name(self):
        return self.get_day_of_week_display()

    def __str__(self):
        state = "open" if self.is_open else "closed"
        return f"{self.day_name} ({state})"


class WorkshopUnavailableDate(models.Model):
    """Workshop holiday or otherwise unavailable calendar date."""

    date = models.DateField(unique=True)
    reason = models.CharField(max_length=120, default="Workshop holiday")

    class Meta:
        ordering = ["date"]

    def __str__(self):
        return f"{self.date} - {self.reason}"


class Appointment(models.Model):
    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CANCELLED = "cancelled"
    STATUS_COMPLETED = "completed"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_REJECTED, "Rejected"),
        (STATUS_CANCELLED, "Cancelled"),
        (STATUS_COMPLETED, "Completed"),
    ]

    # Statuses that reserve (hold) a workshop slot. Rejected and
    # cancelled appointments release their slot via the partial unique
    # constraint's condition below.
    HOLDING_STATUSES = _HOLDING_STATUSES

    vehicle = models.ForeignKey(
        "vehicles.Vehicle", on_delete=models.CASCADE, related_name="appointments"
    )
    service = models.ForeignKey(
        "services.Service", on_delete=models.PROTECT, related_name="appointments"
    )
    appointment_date = models.DateField(db_index=True)
    start_time = models.TimeField()
    status = models.CharField(max_length=12, choices=STATUS_CHOICES,
                              default=STATUS_PENDING)
    customer_notes = models.TextField(blank=True)
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["appointment_date", "start_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["appointment_date", "start_time"],
                condition=Q(status__in=_HOLDING_STATUSES),
                name="one_reserved_slot_per_date_and_time",
            ),
            models.CheckConstraint(
                check=Q(status__in=[
                    "pending", "approved", "rejected", "cancelled", "completed",
                ]),
                name="valid_appointment_status",
            ),
        ]

    @property
    def owner(self):
        """The customer behind this appointment, via the vehicle."""
        return self.vehicle.owner

    def __str__(self):
        return (f"{self.vehicle} - {self.service} on "
                f"{self.appointment_date} at {self.start_time}")


class AppointmentHistory(models.Model):
    """Audit trail for every appointment change."""

    ACTION_CHOICES = [
        ("created", "Created"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("cancelled", "Cancelled"),
        ("rescheduled", "Rescheduled"),
        ("completed", "Completed"),
        ("updated", "Updated"),
    ]

    appointment = models.ForeignKey(
        Appointment, on_delete=models.CASCADE, related_name="history"
    )
    action = models.CharField(max_length=12, choices=ACTION_CHOICES)
    previous_status = models.CharField(max_length=12, blank=True)
    new_status = models.CharField(max_length=12, blank=True)
    previous_date = models.DateField(null=True, blank=True)
    new_date = models.DateField(null=True, blank=True)
    previous_start = models.TimeField(null=True, blank=True)
    new_start = models.TimeField(null=True, blank=True)
    reason = models.TextField(blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="appointment_history",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_action_display()} - {self.appointment}"
