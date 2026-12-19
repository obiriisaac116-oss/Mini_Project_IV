from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    # Admin dashboard
    path("", views.admin_dashboard, name="dashboard"),
    # Appointment reports
    path("appointments/", views.appointments_report, name="appointments"),
    path("appointments/excel/", views.appointments_excel, name="appointments_excel"),
    path("appointments/pdf/", views.appointments_pdf, name="appointments_pdf"),
    # Financial reports
    path("financial/", views.financial_report, name="financial"),
    path("financial/excel/", views.financial_excel, name="financial_excel"),
    path("financial/pdf/", views.financial_pdf, name="financial_pdf"),
    # Mechanic performance
    path("mechanics/", views.mechanics_report, name="mechanics"),
    path("mechanics/excel/", views.mechanics_excel, name="mechanics_excel"),
    path("mechanics/pdf/", views.mechanics_pdf, name="mechanics_pdf"),
    # Inventory
    path("inventory/", views.inventory_report, name="inventory"),
    path("inventory/excel/", views.inventory_excel, name="inventory_excel"),
    path("inventory/pdf/", views.inventory_pdf, name="inventory_pdf"),
    # Customer activity
    path("customers/", views.customers_report, name="customers"),
    path("customers/excel/", views.customers_excel, name="customers_excel"),
    path("customers/pdf/", views.customers_pdf, name="customers_pdf"),
    # Vehicle service history (customer-facing)
    path("history/<int:vehicle_pk>/", views.service_history, name="service_history"),
]
