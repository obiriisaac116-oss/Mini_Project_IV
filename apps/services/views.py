"""Public service catalogue views."""

from django.shortcuts import get_object_or_404, render

from .models import Service


def service_list(request):
    """Anonymous visitors may browse active services; no login required."""
    from django.db.models import Avg, Count

    services = (Service.objects
                .filter(is_active=True)
                .annotate(
                    avg_rating=Avg("appointments__job_card__review__rating"),
                    review_count=Count("appointments__job_card__review"),
                ))
    return render(request, "services/list.html", {"services": services})


def service_detail(request, slug):
    """Show one active service; inactive services return 404 for customers."""
    from django.db.models import Avg, Count

    service = get_object_or_404(
        Service.objects
        .filter(is_active=True)
        .annotate(
            avg_rating=Avg("appointments__job_card__review__rating"),
            review_count=Count("appointments__job_card__review"),
        ),
        slug=slug,
    )
    return render(request, "services/detail.html", {"service": service})
