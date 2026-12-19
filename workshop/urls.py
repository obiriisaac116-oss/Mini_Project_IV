"""Root URL configuration for AutoCare Workshop."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.accounts import views as account_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", account_views.home, name="home"),  # global, unnamespaced
    path("", include("apps.accounts.urls")),  # auth + role dashboards
    path("services/", include("apps.services.urls")),  # public catalogue
    path("dashboard/vehicles/", include("apps.vehicles.urls")),  # customer CRUD
    path("dashboard/appointments/", include("apps.scheduling.urls")),
    path("dashboard/jobs/", include("apps.jobs.urls")),  # mechanic zone
    path("dashboard/quotations/", include("apps.quotations.urls")),
    path("dashboard/", include("apps.inventory.urls")),  # parts usage
    path("dashboard/billing/", include("apps.billing.urls")),
    path("dashboard/notifications/", include("apps.notifications.urls")),
    path("dashboard/reviews/", include("apps.reviews.urls")),
    path("dashboard/reports/", include("apps.reports.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
