"""Public service catalogue views."""

from django.shortcuts import get_object_or_404, render

from .models import Service


def service_list(request):
    """Anonymous visitors may browse active services; no login required."""
    services = Service.objects.filter(is_active=True)
    return render(request, "services/list.html", {"services": services})


def service_detail(request, slug):
    """Show one active service; inactive services return 404 for customers."""
    service = get_object_or_404(Service, slug=slug, is_active=True)
    return render(request, "services/detail.html", {"service": service})
