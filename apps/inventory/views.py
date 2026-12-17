"""Mechanic page for recording spare parts used on an assigned job."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.decorators import mechanic_required
from apps.jobs.models import JobCard

from .forms import PartUsedForm
from .services import InsufficientStock, record_parts_used


@mechanic_required
def record_parts(request, job_card_pk):
    job_card = get_object_or_404(
        JobCard, pk=job_card_pk,
        appointment__assignments__is_active=True,
        appointment__assignments__mechanic=request.user,
    )
    if job_card.status not in (JobCard.STATUS_IN_PROGRESS,
                               JobCard.STATUS_COMPLETED):
        messages.info(
            request,
            "Parts are recorded once repair work is in progress.",
        )
        return redirect("jobs:detail", job_card.pk)

    form = PartUsedForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            row = record_parts_used(
                job_card,
                form.cleaned_data["spare_part"],
                form.cleaned_data["quantity"],
                recorded_by=request.user,
            )
        except InsufficientStock as error:
            messages.error(request, str(error))
        else:
            from apps.jobs.models import JobUpdate

            JobUpdate.objects.create(
                job_card=job_card,
                previous_status=job_card.status,
                new_status=job_card.status,
                description=(f"Used {row.quantity} x "
                             f"{row.spare_part.name} on this repair."),
                updated_by=request.user,
            )
            messages.success(
                request,
                f"Recorded {row.quantity} x {row.spare_part.name}. "
                "Stock reduced accordingly.",
            )
            return redirect("inventory:parts", job_card.pk)

    rows = (job_card.parts_used
            .select_related("spare_part"))
    return render(request, "inventory/parts.html", {
        "job_card": job_card, "form": form, "rows": rows,
    })
