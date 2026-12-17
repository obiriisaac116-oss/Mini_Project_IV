from django.urls import path

from . import views

app_name = "inventory"

urlpatterns = [
    path("jobs/<int:job_card_pk>/parts/", views.record_parts,
         name="parts"),
]
