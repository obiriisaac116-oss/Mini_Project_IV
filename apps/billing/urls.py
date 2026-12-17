from django.urls import path

from . import views

app_name = "billing"

urlpatterns = [
    path("", views.invoice_list, name="list"),
    path("invoice/<int:pk>/pdf/", views.invoice_document,
         name="invoice_pdf"),
    path("receipt/<int:pk>/pdf/", views.receipt_document,
         name="receipt_pdf"),
]
