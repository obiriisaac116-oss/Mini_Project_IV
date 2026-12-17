from django.urls import path

from . import views

app_name = "scheduling"

urlpatterns = [
    path("", views.appointment_list, name="list"),
    path("book/", views.booking_start, name="booking_start"),
    path("book/confirm/", views.booking_confirm, name="booking_confirm"),
    path("<int:pk>/cancel/", views.appointment_cancel, name="cancel"),
    path("<int:pk>/reschedule/", views.reschedule_start,
         name="reschedule_start"),
    path("reschedule/confirm/", views.reschedule_confirm,
         name="reschedule_confirm"),
]
