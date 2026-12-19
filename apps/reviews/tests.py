"""Tests for review uniqueness, eligibility rules and rating constraints."""

from datetime import date, time

from django.contrib.auth.models import Group
from django.db import IntegrityError
from django.test import TestCase

from apps.accounts.models import Customer, User
from apps.jobs.models import JobCard
from apps.jobs.services import ensure_job_card, update_job_status
from apps.reviews.models import Review
from apps.scheduling.models import Appointment, WorkshopOperatingHours
from apps.services.models import Service
from apps.vehicles.models import Vehicle


def _setup():
    admin, _ = User.objects.get_or_create(
        username="rev_admin", defaults={"email": "ra@t.local", "is_staff": True})
    admin.set_password("Test#2026"); admin.save()
    Group.objects.get_or_create(name="Administrators")[0].user_set.add(admin)
    cust_u, _ = User.objects.get_or_create(
        username="rev_cust", defaults={"email": "rc@t.local"})
    cust_u.set_password("Test#2026"); cust_u.save()
    Group.objects.get_or_create(name="Customers")[0].user_set.add(cust_u)
    cust, _ = Customer.objects.get_or_create(user=cust_u,
                                               defaults={"phone": "0"})
    v, _ = Vehicle.objects.get_or_create(
        plate_number="REV 001",
        defaults={"make": "X", "model": "Y", "year": 2020,
                  "colour": "W", "owner": cust},
    )
    svc, _ = Service.objects.get_or_create(
        slug="rev-svc",
        defaults={"name": "Rev svc", "base_price": 1000,
                  "duration_minutes": 60, "description": "Test"},
    )
    WorkshopOperatingHours.objects.get_or_create(
        day_of_week=2,
        defaults={"opening_time": time(8, 0), "closing_time": time(17, 0),
                  "is_open": True},
    )
    a, _ = Appointment.objects.get_or_create(
        vehicle=v, service=svc,
        appointment_date=date(2026, 12, 23), start_time=time(12, 0),
        defaults={"status": "approved"},
    )
    card, _ = ensure_job_card(a)
    for s in ["inspection_completed", "awaiting_customer_approval",
              "repair_in_progress", "completed"]:
        update_job_status(card, s, admin, ".", bypass_gate=True)
    return card, cust_u


class ReviewTest(TestCase):
    def setUp(self):
        self.card, self.author = _setup()

    def test_create_review_for_completed_job(self):
        r = Review.objects.create(
            job_card=self.card, rating=4,
            comment="Good service", created_by=self.author)
        self.assertEqual(r.rating, 4)
        self.assertEqual(r.stars, "★★★★")

    def test_duplicate_review_raises_integrity_error(self):
        Review.objects.create(job_card=self.card, rating=5,
                               created_by=self.author)
        with self.assertRaises(IntegrityError):
            Review.objects.create(job_card=self.card, rating=3,
                                   created_by=self.author)

    def test_rating_out_of_range_raises_error(self):
        import django.core.exceptions as exc
        r = Review(job_card=self.card, rating=6, created_by=self.author)
        with self.assertRaises(exc.ValidationError):
            r.full_clean()

    def test_customer_cannot_review_in_progress_job(self):
        from apps.reviews.views import REVIEWABLE_STATUSES
        self.assertNotIn("repair_in_progress", REVIEWABLE_STATUSES)

    def test_average_rating_query(self):
        from django.db.models import Avg

        Review.objects.create(job_card=self.card, rating=4,
                               created_by=self.author)
        avg = Review.objects.aggregate(avg=Avg("rating"))["avg"]
        self.assertEqual(float(avg), 4.0)
