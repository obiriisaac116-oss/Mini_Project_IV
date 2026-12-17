"""Admin management for mechanic assignments, job cards and updates."""

from django import forms
from django.contrib import admin, messages

from . import services
from .models import JobCard, JobUpdate, MechanicAssignment


@admin.register(MechanicAssignment)
class MechanicAssignmentAdmin(admin.ModelAdmin):
    list_display = ("appointment", "mechanic", "is_active",
                    "assigned_at", "unassigned_at", "assigned_by")
    list_filter = ("is_active",)
    search_fields = ("appointment__vehicle__plate_number",
                      "mechanic__username")
    date_hierarchy = "assigned_at"

    def save_model(self, request, obj, form, change):
        """Manual creation/edits keep the single-active rule intact."""
        if change and obj.is_active:
            active_others = MechanicAssignment.objects.filter(
                appointment=obj.appointment, is_active=True,
            ).exclude(pk=obj.pk)
            for row in active_others:
                from django.utils import timezone

                row.is_active = False
                row.unassigned_at = timezone.now()
                row.save(update_fields=["is_active", "unassigned_at"])
        super().save_model(request, obj, form, change)


@admin.register(JobUpdate)
class JobUpdateAdmin(admin.ModelAdmin):
    list_display = ("job_card", "previous_status", "new_status",
                    "updated_by", "created_at")
    list_filter = ("new_status",)
    readonly_fields = [f.name for f in JobUpdate._meta.fields]

    def has_add_permission(self, request):
        return False  # update rows are created by the application only


class JobCardAdminForm(forms.ModelForm):
    status_change_note = forms.CharField(
        required=False,
        label="Note for this status change",
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    class Meta:
        model = JobCard
        fields = "__all__"


@admin.register(JobCard)
class JobCardAdmin(admin.ModelAdmin):
    form = JobCardAdminForm
    list_display = ("appointment", "status", "labour_cost", "active_mechanic")
    list_filter = ("status",)
    search_fields = ("appointment__vehicle__plate_number",)
    readonly_fields = ("created_at", "updated_at")
    actions = ("generate_final_invoices",)

    @admin.display(description="Active mechanic")
    def active_mechanic(self, obj):
        assignment = obj.active_mechanic
        return assignment.mechanic if assignment else "-"

    @admin.action(description="Generate final invoices for finished jobs")
    def generate_final_invoices(self, request, queryset):
        from apps.billing import services as billing_services

        generated, skipped = 0, []
        for job_card in queryset:
            invoice, error = billing_services.generate_invoice(
                job_card, generated_by=request.user)
            if invoice is not None and not error:
                generated += 1
            elif error:
                skipped.append(f"#{job_card.pk}: {error}")
        summary = f"{generated} invoice(s) generated."
        if skipped:
            summary += " Skipped - " + "; ".join(skipped[:5])
        self.message_user(request, summary, messages.SUCCESS)

    def save_model(self, request, obj, form, change):
        note = form.cleaned_data.get("status_change_note", "")
        if not change:
            super().save_model(request, obj, form, change)
            JobUpdate.objects.create(
                job_card=obj,
                new_status=obj.status,
                description=note or "Job card created.",
                updated_by=request.user,
            )
            return
        original = JobCard.objects.get(pk=obj.pk)
        previous_status = original.status
        super().save_model(request, obj, form, change)
        if previous_status != obj.status:
            # Administrators manage job cards and may override the
            # customer-approval gate, recording why in the note.
            _, error = services.update_job_status(
                obj, obj.status,
                updated_by=request.user,
                description=note or "Status changed by administrator.",
                bypass_gate=True,
            )
            if error:
                # Revert the direct field write the admin form performed.
                obj.status = previous_status
                obj.save(update_fields=["status", "updated_at"])
                self.message_user(request, error, messages.ERROR)
