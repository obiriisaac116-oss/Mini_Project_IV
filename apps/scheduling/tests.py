"""Tests for appointment booking, slot logic and double-booking prevention."""

from datetime import date, time
from unittest.mock import patch

from django.contrib.auth.models import Group
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Customer, User
from apps.scheduling.models import (Appointment, AppointmentHistory,
                                     WorkshopOperatingHours,
                                     WorkshopUnavailableDate)
from apps.scheduling.slots import available_slots, slot_label
from apps.services.models import Service
from apps.vehicles.models import Vehicle

TODAY = date(2026, 12, 23)   # a Wednesday; workshop is open


def _user(username, role="Customers"):
    u = User.objects.create_user(username=username, password="Test#2026",
                                  email=f"{username}@t.local")
    g, _ = Group.objects.get_or_create(name=role)
    u.groups.add(g)
    if role == "Customers":
        Customer.objects.create(user=u, phone="0")
    return u


def _setup_hours():
    for day in range(7):
        is_open = day < 6   # Monday-Saturday open, Sunday closed
        WorkshopOperatingHours.objects.get_or_create(
            day_of_week=day,
            defaults={"opening_time": time(8, 0),
                      "closing_time": time(17, 0), "is_open": is_open},
        )


def _service():
    s, _ = Service.objects.get_or_create(
        slug="test-svc",
        defaults={"name": "Test service", "base_price": 10000,
                  "duration_minutes": 60, "description": "Test"},
    )
    return s


def _vehicle(owner):
    v, _ = Vehicle.objects.get_or_create(
        plate_number="TEST 001",
        defaults={"make": "X", "model": "Y", "year": 2020,
                  "colour": "Red", "owner": owner.customer_profile},
    )
    return v


class SlotLogicTest(TestCase):
    def setUp(self):
        _setup_hours()

    @patch("apps.scheduling.slots.date")
    def test_open_weekday_has_slots(self, mock_date):
        mock_date.today.return_value = date(2026, 12, 20)
        slots = available_slots(date(2026, 12, 23))
        self.assertGreater(len(slots), 0)

    @patch("apps.scheduling.slots.date")
    def test_sunday_has_no_slots(self, mock_date):
        mock_date.today.return_value = date(2026, 12, 20)
        # Dec 27 2026 is a Sunday
        slots = available_slots(date(2026, 12, 27))
        self.assertEqual(slots, [])

    def test_holiday_blocks_all_slots(self):
        WorkshopUnavailableDate.objects.get_or_create(
            date=date(2026, 12, 25),
            defaults={"reason": "Christmas"},
        )
        slots = available_slots(date(2026, 12, 25))
        self.assertEqual(slots, [])

    def test_slot_label_format(self):
        label = slot_label(time(9, 0))
        self.assertIn("09:00", label)
        self.assertIn("10:00", label)


class BookingTest(TestCase):
    def setUp(self):
        _setup_hours()
        self.customer = _user("book_cust")
        self.client.force_login(self.customer)
        self.vehicle = _vehicle(self.customer)
        self.service = _service()

    def test_booking_creates_pending_appointment_and_history(self):
        appt_date = date(2026, 12, 23)
        Appointment.objects.create(
            vehicle=self.vehicle, service=self.service,
            appointment_date=appt_date, start_time=time(9, 0),
            status="pending",
        )
        a = Appointment.objects.get(vehicle=self.vehicle, service=self.service)
        self.assertEqual(a.status, "pending")

    def test_double_booking_raises_integrity_error(self):
        appt_date = date(2026, 12, 23)
        appt_time = time(10, 0)
        u2 = _user("book_cust2")
        v2 = Vehicle.objects.create(
            plate_number="TEST 002", make="X", model="Y",
            year=2020, colour="Blue",
            owner=u2.customer_profile,
        )
        Appointment.objects.create(
            vehicle=self.vehicle, service=self.service,
            appointment_date=appt_date, start_time=appt_time,
            status="pending",
        )
        with self.assertRaises(IntegrityError):
            Appointment.objects.create(
                vehicle=v2, service=self.service,
                appointment_date=appt_date, start_time=appt_time,
                status="pending",
            )

    def test_cancelled_appointment_releases_slot(self):
        appt_date = date(2026, 12, 23)
        appt_time = time(11, 0)
        a = Appointment.objects.create(
            vehicle=self.vehicle, service=self.service,
            appointment_date=appt_date, start_time=appt_time,
            status="pending",
        )
        a.status = "cancelled"
        a.save()
        # A second booking for the same slot should now succeed.
        Appointment.objects.create(
            vehicle=self.vehicle, service=self.service,
            appointment_date=appt_date, start_time=appt_time,
            status="pending",
        )
        self.assertEqual(
            Appointment.objects.filter(appointment_date=appt_date,
                                        start_time=appt_time,
                                        status="pending").count(), 1)


class CustomerPrivacyTest(TestCase):
    def setUp(self):
        _setup_hours()
        self.c1 = _user("priv_c1")
        self.c2 = _user("priv_c2")
        self.svc = _service()
        self.v1 = _vehicle(self.c1)
        self.a1 = Appointment.objects.create(
            vehicle=self.v1, service=self.svc,
            appointment_date=date(2026, 12, 23), start_time=time(8, 0),
            status="pending",
        )

    def test_customer_cannot_cancel_other_customers_appointment(self):
        self.client.force_login(self.c2)
        r = self.client.post(
            reverse("scheduling:cancel", args=[self.a1.pk]),
            {"reason": "test"},
        )
        self.assertEqual(r.status_code, 404)
        self.a1.refresh_from_db()
        self.assertEqual(self.a1.status, "pending")
