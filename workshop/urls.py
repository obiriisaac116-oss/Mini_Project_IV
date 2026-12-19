"""Root URL configuration for AutoCare Workshop."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path

from apps.accounts import views as account_views


def health(request):
    return HttpResponse("ok", content_type="text/plain")


urlpatterns = [
    path("health/", health, name="health"),   # Render health check
    path("admin/", admin.site.urls),
    path("", account_views.home, name="home"),
    path("", include("apps.accounts.urls")),
    path("services/", include("apps.services.urls")),
    path("dashboard/vehicles/", include("apps.vehicles.urls")),
    path("dashboard/appointments/", include("apps.scheduling.urls")),
    path("dashboard/jobs/", include("apps.jobs.urls")),
    path("dashboard/quotations/", include("apps.quotations.urls")),
    path("dashboard/", include("apps.inventory.urls")),
    path("dashboard/billing/", include("apps.billing.urls")),
    path("dashboard/notifications/", include("apps.notifications.urls")),
    path("dashboard/reviews/", include("apps.reviews.urls")),
    path("dashboard/reports/", include("apps.reports.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
