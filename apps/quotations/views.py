"""Quotation views: mechanic preparation and customer decisions."""

from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.decorators import customer_required, mechanic_required
from apps.jobs.models import JobCard

from .forms import QuotationDetailsForm, QuotationItemForm
from .models import Quotation
from .services import create_quotation, respond_quotation

ItemFormSet = forms.formset_factory(QuotationItemForm, extra=5)


def _own_job(user, pk):
    return get_object_or_404(
        JobCard, pk=pk,
        appointment__assignments__is_active=True,
        appointment__assignments__mechanic=user,
    )


@mechanic_required
def prepare(request, job_card_pk):
    job_card = _own_job(request.user, job_card_pk)
    if job_card.status not in (JobCard.STATUS_INSPECTION_COMPLETED,
                               JobCard.STATUS_AWAITING_APPROVAL):
        messages.info(
            request,
            "Quotations are prepared after the vehicle inspection.",
        )
        return redirect("jobs:detail", job_card.pk)

    details = QuotationDetailsForm(request.POST or None,
                                    initial={"labour_cost": job_card.labour_cost})
    formset = ItemFormSet(request.POST or None)
    if request.method == "POST" and details.is_valid() and formset.is_valid():
        items = []
        seen_parts = set()
        duplicate = None
        for form in formset:
            part = form.cleaned_data.get("spare_part")
            quantity = form.cleaned_data.get("quantity")
            if part and quantity:
                if part.pk in seen_parts:
                    duplicate = part.name
                    break
                seen_parts.add(part.pk)
                items.append((part, quantity))
        if duplicate:
            formset.add_error(None, f"{duplicate} appears more than once.")
        else:
            quotation = create_quotation(
                job_card, prepared_by=request.user,
                labour_cost=details.cleaned_data["labour_cost"],
                items=items, notes=details.cleaned_data["notes"],
            )
            messages.success(
                request,
                f"Quotation version {quotation.version} prepared and sent "
                "for administrator review.",
            )
            return redirect("jobs:detail", job_card.pk)

    return render(request, "quotations/prepare.html", {
        "details": details, "formset": formset, "job_card": job_card,
    })


@customer_required
def quotation_list(request):
    job_cards = JobCard.objects.filter(
        appointment__vehicle__owner=request.user.customer_profile
    )
    quotations = (Quotation.objects
                  .filter(job_card__in=job_cards)
                  .select_related("job_card__appointment__vehicle",
                                  "job_card__appointment__service")
                  .prefetch_related("items__spare_part"))
    awaiting = quotations.filter(status=Quotation.STATUS_AWAITING_CUSTOMER)
    decided = quotations.exclude(status=Quotation.STATUS_AWAITING_CUSTOMER)
    return render(request, "quotations/list.html", {
        "awaiting": awaiting, "decided": decided,
    })


@customer_required
def respond(request, pk):
    quotation = get_object_or_404(
        Quotation, pk=pk,
        job_card__appointment__vehicle__owner=request.user.customer_profile,
    )
    if request.method == "POST":
        accepted = request.POST.get("decision") == "accept"
        quotation, error = respond_quotation(quotation, accepted)
        if error:
            messages.warning(request, error)
        else:
            messages.success(
                request,
                "Quotation accepted. The workshop can begin repair work."
                if accepted else "Quotation declined. The workshop will "
                "prepare a revised quotation.",
            )
    return redirect("quotations:list")
