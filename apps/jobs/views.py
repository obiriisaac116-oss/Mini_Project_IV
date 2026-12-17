"""Mechanic dashboard views: assigned jobs, inspection, repair progress."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.decorators import mechanic_required

from .forms import InspectionForm, RepairProgressForm
from .models import JobCard
from . import services


def _mechanic_jobs(user):
    return JobCard.objects.filter(
        appointment__assignments__is_active=True,
        appointment__assignments__mechanic=user,
    ).select_related("appointment__vehicle", "appointment__service")


@mechanic_required
def job_list(request):
    active = _mechanic_jobs(request.user)
    history = (JobCard.objects
               .filter(appointment__assignments__mechanic=request.user,
                       appointment__assignments__is_active=False)
               .distinct()
               .select_related("appointment__vehicle"))
    return render(request, "jobs/list.html", {
        "active": active, "history": history,
    })


def _get_own_job(user, pk):
    """Only jobs with an active assignment to this mechanic are visible."""
    return get_object_or_404(
        JobCard,
        pk=pk,
        appointment__assignments__is_active=True,
        appointment__assignments__mechanic=user,
    )


@mechanic_required
def job_detail(request, pk):
    job_card = _get_own_job(request.user, pk)
    return render(request, "jobs/detail.html", {
        "job_card": job_card,
        "job_customer_name": str(job_card.customer),
    })


@mechanic_required
def job_inspect(request, pk):
    job_card = _get_own_job(request.user, pk)
    if job_card.status != JobCard.STATUS_AWAITING_INSPECTION:
        messages.warning(request, "This job has already been inspected.")
        return redirect("jobs:detail", job_card.pk)

    form = InspectionForm(request.POST or None, instance=job_card)
    if request.method == "POST" and form.is_valid():
        from apps.scheduling.models import AppointmentHistory

        job_card = form.save()
        _, error = services.update_job_status(
            job_card, JobCard.STATUS_INSPECTION_COMPLETED,
            updated_by=request.user,
            description="Vehicle inspection completed; findings recorded.",
        )
        if error:
            messages.error(request, error)
        else:
            AppointmentHistory.objects.create(
                appointment=job_card.appointment,
                action="updated",
                new_status=job_card.appointment.status,
                reason="Mechanic completed the vehicle inspection.",
                changed_by=request.user,
            )
            messages.success(request, "Inspection recorded.")
        return redirect("jobs:detail", job_card.pk)
    return render(request, "jobs/inspect.html",
                  {"form": form, "job_card": job_card})


@mechanic_required
def job_progress(request, pk):
    job_card = _get_own_job(request.user, pk)
    if job_card.status in (JobCard.STATUS_AWAITING_INSPECTION,
                          JobCard.STATUS_READY):
        messages.info(
            request,
            "No progress update applies to this job status right now.",
        )
        return redirect("jobs:detail", job_card.pk)

    form = RepairProgressForm(job_card, request.POST or None)
    if request.method == "POST" and form.is_valid():
        new_status = form.cleaned_data["new_status"]
        job_card.repair_description = (
            form.cleaned_data["repair_description"]
            or job_card.repair_description
        )
        job_card.labour_cost = (
            form.cleaned_data["labour_cost"] or job_card.labour_cost
        )
        job_card.save(update_fields=["repair_description", "labour_cost",
                                      "updated_at"])
        _, error = services.update_job_status(
            job_card, new_status,
            updated_by=request.user,
            description=form.cleaned_data["description"],
        )
        if error:
            messages.error(request, error)
        else:
            messages.success(request, "Repair progress updated.")
        return redirect("jobs:detail", job_card.pk)
    return render(request, "jobs/progress.html",
                  {"form": form, "job_card": job_card})
