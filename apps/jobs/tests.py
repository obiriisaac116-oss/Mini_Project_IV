"""Tests for mechanic assignments, job card transitions and privacy."""

from datetime import date, time

from django.contrib.auth.models import Group
from django.db import IntegrityError
from django.test import TestCase

from apps.accounts.models import Customer, User
from apps.jobs.models import JobCard, MechanicAssignment
from apps.jobs.services import assign_mechanic, ensure_job_card, update_job_status
from apps.scheduling.models import Appointment, WorkshopOperatingHours
from apps.services.models import Service
from apps.vehicles.models import Vehicle


def _user(username, role):
    u = User.objects.create_user(username=username, password="Test#2026",
                                  email=f"{username}@t.local")
    g, _ = Group.objects.get_or_create(name=role)
    u.groups.add(g)
    if role == "Customers":
        Customer.objects.create(user=u, phone="0")
    return u


def _approved_appointment(vehicle, service):
    WorkshopOperatingHours.objects.get_or_create(
        day_of_week=2,
        defaults={"opening_time": time(8, 0), "closing_time": time(17, 0),
                  "is_open": True},
    )
    a, _ = Appointment.objects.get_or_create(
        vehicle=vehicle, service=service,
        appointment_date=date(2026, 12, 23), start_time=time(9, 0),
        defaults={"status": "approved"},
    )
    if a.status == "pending":
        a.status = "approved"
        a.save()
    return a


class AssignmentTest(TestCase):
    def setUp(self):
        self.admin = _user("asgn_admin", "Administrators")
        self.m1 = _user("asgn_m1", "Mechanics")
        self.m2 = _user("asgn_m2", "Mechanics")
        self.cust = _user("asgn_cust", "Customers")
        svc, _ = Service.objects.get_or_create(
            slug="assign-svc",
            defaults={"name": "Assign svc", "base_price": 1000,
                      "duration_minutes": 60, "description": "Test"},
        )
        v, _ = Vehicle.objects.get_or_create(
            plate_number="ASN 001",
            defaults={"make": "X", "model": "Y", "year": 2020,
                      "colour": "W", "owner": self.cust.customer_profile},
        )
        self.appt = _approved_appointment(v, svc)

    def test_assign_creates_active_assignment(self):
        assignment = assign_mechanic(self.appt, self.m1,
                                      assigned_by=self.admin)
        self.assertTrue(assignment.is_active)
        self.assertEqual(assignment.mechanic, self.m1)

    def test_reassignment_deactivates_previous(self):
        assign_mechanic(self.appt, self.m1, assigned_by=self.admin)
        assign_mechanic(self.appt, self.m2, assigned_by=self.admin)
        old = MechanicAssignment.objects.get(mechanic=self.m1,
                                              appointment=self.appt)
        self.assertFalse(old.is_active)
        self.assertIsNotNone(old.unassigned_at)

    def test_only_one_active_assignment_allowed(self):
        assign_mechanic(self.appt, self.m1, assigned_by=self.admin)
        with self.assertRaises(IntegrityError):
            MechanicAssignment.objects.create(
                appointment=self.appt, mechanic=self.m2)

    def test_customer_cannot_be_assigned_as_mechanic(self):
        with self.assertRaises(ValueError):
            assign_mechanic(self.appt, self.cust, assigned_by=self.admin)


class JobCardTransitionTest(TestCase):
    def setUp(self):
        self.admin = _user("jct_admin", "Administrators")
        self.m1 = _user("jct_m1", "Mechanics")
        self.cust = _user("jct_cust", "Customers")
        svc, _ = Service.objects.get_or_create(
            slug="trans-svc",
            defaults={"name": "Trans svc", "base_price": 1000,
                      "duration_minutes": 60, "description": "Test"},
        )
        v, _ = Vehicle.objects.get_or_create(
            plate_number="TRN 001",
            defaults={"make": "X", "model": "Y", "year": 2020,
                      "colour": "W", "owner": self.cust.customer_profile},
        )
        appt = _approved_appointment(v, svc)
        self.card, _ = ensure_job_card(appt)

    def test_valid_transition_succeeds(self):
        _, err = update_job_status(
            self.card, "inspection_completed", self.admin,
            "Inspection done.", bypass_gate=True)
        self.assertIsNone(err)
        self.card.refresh_from_db()
        self.assertEqual(self.card.status, "inspection_completed")

    def test_invalid_transition_returns_error(self):
        _, err = update_job_status(
            self.card, "completed", self.admin, "Skip.", bypass_gate=True)
        self.assertIsNotNone(err)
        self.card.refresh_from_db()
        self.assertEqual(self.card.status, "awaiting_inspection")

    def test_full_bypass_walk_reaches_ready(self):
        sequence = ["inspection_completed", "awaiting_customer_approval",
                    "repair_in_progress", "completed", "ready_for_collection"]
        for s in sequence:
            self.card, err = update_job_status(
                self.card, s, self.admin, "Walk.", bypass_gate=True)
            self.assertIsNone(err)
        self.assertEqual(self.card.status, "ready_for_collection")

    def test_gate_refuses_repair_start_without_accepted_quotation(self):
        update_job_status(self.card, "inspection_completed",
                          self.admin, ".", bypass_gate=True)
        update_job_status(self.card, "awaiting_customer_approval",
                          self.admin, ".", bypass_gate=True)
        # No accepted quotation exists; gate must refuse.
        _, err = update_job_status(
            self.card, "repair_in_progress", self.admin, "Start.")
        self.assertIsNotNone(err)
        self.card.refresh_from_db()
        self.assertEqual(self.card.status, "awaiting_customer_approval")
