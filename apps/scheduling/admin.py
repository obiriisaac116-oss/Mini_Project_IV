"""Admin management for workshop hours, unavailable dates and appointments.

Approve/reject actions and every date/time/status edit write an
AppointmentHistory row naming the administrator who made the change.
"""

from django.contrib import admin, messages
from django.db import IntegrityError, transaction

from .models import (Appointment, AppointmentHistory,
                     WorkshopOperatingHours, WorkshopUnavailableDate)


@admin.register(WorkshopOperatingHours)
class WorkshopOperatingHoursAdmin(admin.ModelAdmin):
    list_display = ("day_name", "opening_time", "closing_time", "is_open")
    ordering = ("day_of_week",)


@admin.register(WorkshopUnavailableDate)
class WorkshopUnavailableDateAdmin(admin.ModelAdmin):
    list_display = ("date", "reason")
    search_fields = ("reason",)


@admin.register(AppointmentHistory)
class AppointmentHistoryAdmin(admin.ModelAdmin):
    list_display = ("appointment", "action", "changed_by", "created_at")
    list_filter = ("action",)
    readonly_fields = [f.name for f in AppointmentHistory._meta.fields]
    search_fields = ("appointment__vehicle__plate_number",)

    def has_add_permission(self, request):
        return False  # history rows are created by the application only


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("appointment_date", "start_time", "vehicle", "service",
                    "customer", "status")
    list_filter = ("status", "appointment_date")
    search_fields = ("vehicle__plate_number",
                      "vehicle__owner__user__username",
                      "vehicle__owner__user__email")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "appointment_date"
    actions = ("approve_selected", "reject_selected")

    @admin.display(description="Customer")
    def customer(self, obj):
        return obj.owner

    @admin.action(description="Approve selected appointments")
    def approve_selected(self, request, queryset):
        from apps.jobs.services import ensure_job_card

        approved = 0
        for appointment in queryset.filter(status=Appointment.STATUS_PENDING):
            with transaction.atomic():
                appointment.status = Appointment.STATUS_APPROVED
                appointment.save(update_fields=["status", "updated_at"])
                AppointmentHistory.objects.create(
                    appointment=appointment,
                    action="approved",
                    previous_status=Appointment.STATUS_PENDING,
                    new_status=Appointment.STATUS_APPROVED,
                    reason="Approved by administrator.",
                    changed_by=request.user,
                )
                ensure_job_card(appointment)
            approved += 1
        self.message_user(
            request, f"{approved} appointment(s) approved.", messages.SUCCESS
        )

    @admin.action(description="Reject selected appointments")
    def reject_selected(self, request, queryset):
        rejected = 0
        for appointment in queryset.filter(status=Appointment.STATUS_PENDING):
            with transaction.atomic():
                appointment.status = Appointment.STATUS_REJECTED
                appointment.save(update_fields=["status", "updated_at"])
                AppointmentHistory.objects.create(
                    appointment=appointment,
                    action="rejected",
                    previous_status=Appointment.STATUS_PENDING,
                    new_status=Appointment.STATUS_REJECTED,
                    reason=appointment.admin_notes or "Rejected by administrator.",
                    changed_by=request.user,
                )
            rejected += 1
        self.message_user(
            request, f"{rejected} appointment(s) rejected.", messages.WARNING
        )

    def save_model(self, request, obj, form, change):
        from apps.jobs.services import ensure_job_card

        if not change:
            super().save_model(request, obj, form, change)
            return
        original = Appointment.objects.get(pk=obj.pk)
        previous_date = original.appointment_date
        previous_start = original.start_time
        previous_status = original.status
        try:
            with transaction.atomic():
                super().save_model(request, obj, form, change)
        except IntegrityError:
            self.message_user(
                request,
                "That slot is already reserved by another appointment.",
                messages.ERROR,
            )
            return
        if obj.status == Appointment.STATUS_APPROVED:
            ensure_job_card(obj)
        if (previous_date != obj.appointment_date
                or previous_start != obj.start_time):
            action = "rescheduled"
            extra = {
                "previous_date": previous_date,
                "new_date": obj.appointment_date,
                "previous_start": previous_start,
                "new_start": obj.start_time,
            }
        elif previous_status != obj.status:
            action = obj.status if obj.status in (
                "approved", "rejected", "cancelled", "completed") else "updated"
            extra = {}
        else:
            action, extra = "updated", {}
        AppointmentHistory.objects.create(
            appointment=obj,
            action=action,
            previous_status=previous_status,
            new_status=obj.status,
            reason=obj.admin_notes or "Changed by administrator.",
            changed_by=request.user,
            **extra,
        )
