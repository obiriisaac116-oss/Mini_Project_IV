from django.urls import path

from . import views

app_name = "quotations"

urlpatterns = [
    # Mechanic prepares (or revises) a quotation for an assigned job.
    path("prepare/<int:job_card_pk>/", views.prepare, name="prepare"),
    # Customer quotation inbox and decision endpoint.
    path("", views.quotation_list, name="list"),
    path("<int:pk>/respond/", views.respond, name="respond"),
]
