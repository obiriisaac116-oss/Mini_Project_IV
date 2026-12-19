"""Tests for stock reduction and the negative-stock constraint."""

from datetime import date, time

from django.contrib.auth.models import Group
from django.db import IntegrityError
from django.test import TestCase

from apps.accounts.models import Customer, User
from apps.inventory.models import PartUsed, SparePart
from apps.inventory.services import InsufficientStock, record_parts_used
from apps.jobs.services import ensure_job_card, update_job_status
from apps.scheduling.models import Appointment, WorkshopOperatingHours
from apps.services.models import Service
from apps.vehicles.models import Vehicle


def _job_card():
    admin, _ = User.objects.get_or_create(
        username="inv_admin",
        defaults={"email": "inv_admin@t.local", "is_staff": True},
    )
    admin.set_password("Test#2026")
    admin.save()
    Group.objects.get_or_create(name="Administrators")[0].user_set.add(admin)

    cust_u, _ = User.objects.get_or_create(
        username="inv_cust", defaults={"email": "inv_cust@t.local"})
    cust_u.set_password("Test#2026"); cust_u.save()
    Group.objects.get_or_create(name="Customers")[0].user_set.add(cust_u)
    cust, _ = Customer.objects.get_or_create(user=cust_u,
                                               defaults={"phone": "0"})
    v, _ = Vehicle.objects.get_or_create(
        plate_number="INV 001",
        defaults={"make": "X", "model": "Y", "year": 2020,
                  "colour": "W", "owner": cust},
    )
    svc, _ = Service.objects.get_or_create(
        slug="inv-svc",
        defaults={"name": "Inv svc", "base_price": 1000,
                  "duration_minutes": 60, "description": "Test"},
    )
    WorkshopOperatingHours.objects.get_or_create(
        day_of_week=2,
        defaults={"opening_time": time(8, 0), "closing_time": time(17, 0),
                  "is_open": True},
    )
    a, _ = Appointment.objects.get_or_create(
        vehicle=v, service=svc,
        appointment_date=date(2026, 12, 23), start_time=time(10, 0),
        defaults={"status": "approved"},
    )
    card, _ = ensure_job_card(a)
    update_job_status(card, "inspection_completed", admin, ".", bypass_gate=True)
    update_job_status(card, "awaiting_customer_approval", admin, ".", bypass_gate=True)
    update_job_status(card, "repair_in_progress", admin, ".", bypass_gate=True)
    return card, admin


class StockReductionTest(TestCase):
    def setUp(self):
        self.part = SparePart.objects.create(
            name="Test part", part_number="TST-001",
            unit_price=5000, quantity_in_stock=10, minimum_stock=2,
        )
        self.card, self.admin = _job_card()

    def test_recording_reduces_stock_and_snapshots_price(self):
        row = record_parts_used(self.card, self.part, 3, self.admin)
        self.part.refresh_from_db()
        self.assertEqual(self.part.quantity_in_stock, 7)
        self.assertEqual(row.quantity, 3)
        self.assertEqual(row.unit_price_at_use, self.part.unit_price)

    def test_price_change_does_not_alter_snapshot(self):
        row = record_parts_used(self.card, self.part, 1, self.admin)
        self.part.unit_price = 99000
        self.part.save(update_fields=["unit_price", "updated_at"])
        row.refresh_from_db()
        self.assertEqual(row.unit_price_at_use, 5000)

    def test_insufficient_stock_raises_error(self):
        with self.assertRaises(InsufficientStock):
            record_parts_used(self.card, self.part, 100, self.admin)
        self.part.refresh_from_db()
        self.assertEqual(self.part.quantity_in_stock, 10)

    def test_negative_stock_refused_by_db_constraint(self):
        with self.assertRaises(IntegrityError):
            self.part.quantity_in_stock = -1
            self.part.save(update_fields=["quantity_in_stock", "updated_at"])

    def test_quoting_does_not_reduce_stock(self):
        from apps.quotations.services import create_quotation
        create_quotation(self.card, prepared_by=self.admin,
                          labour_cost=10000, items=[(self.part, 5)])
        self.part.refresh_from_db()
        self.assertEqual(self.part.quantity_in_stock, 10)
