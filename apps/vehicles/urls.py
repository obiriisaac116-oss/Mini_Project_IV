from django.urls import path

from . import views

app_name = "vehicles"

urlpatterns = [
    path("", views.vehicle_list, name="list"),
    path("add/", views.vehicle_create, name="create"),
    path("<int:pk>/edit/", views.vehicle_edit, name="edit"),
]
