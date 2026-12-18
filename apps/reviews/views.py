"""Customer review pages: one rating per completed repair job."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.decorators import customer_required
from apps.jobs.models import JobCard

from .forms import ReviewForm
from .models import Review

REVIEWABLE_STATUSES = (JobCard.STATUS_COMPLETED,
                       JobCard.STATUS_READY)


def _reviewable_job(user, pk):
    return get_object_or_404(
        JobCard, pk=pk,
        appointment__vehicle__owner=user.customer_profile,
        status__in=REVIEWABLE_STATUSES,
    )


@customer_required
def review_list(request):
    reviews = (Review.objects
               .filter(job_card__appointment__vehicle__owner=
                       request.user.customer_profile)
               .select_related("job_card__appointment__vehicle",
                               "job_card__appointment__service"))
    return render(request, "reviews/list.html", {"reviews": reviews})


@customer_required
def review_create(request, job_card_pk):
    job_card = _reviewable_job(request.user, job_card_pk)
    if hasattr(job_card, "review"):
        messages.info(request, "You have already reviewed this job.")
        return redirect("reviews:list")

    form = ReviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        review = form.save(commit=False)
        review.job_card = job_card
        review.created_by = request.user
        review.save()
        messages.success(request, "Thank you for rating this service.")
        return redirect("reviews:list")
    return render(request, "reviews/form.html", {
        "form": form, "job_card": job_card,
    })
