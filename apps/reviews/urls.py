from django.urls import path

from . import views

app_name = "reviews"

urlpatterns = [
    path("", views.review_list, name="list"),
    path("add/<int:job_card_pk>/", views.review_create, name="create"),
]
