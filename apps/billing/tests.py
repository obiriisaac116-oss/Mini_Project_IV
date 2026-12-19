"""Tests for invoice generation and payment guards."""

from datetime import date, time

from django.contrib.auth.models import Group
from django.db import IntegrityError
from django.test import TestCase

from apps.accounts.models import Customer, User
from apps.billing import services
from apps.billing.models import Invoice, Payment
from apps.inventory.models import SparePart
from apps.jobs.services import ensure_job_card, update_job_status
from apps.scheduling.models import Appointment, WorkshopOperatingHours
from apps.services.models import Service
from apps.vehicles.models import Vehicle


def _completed_card():
    admin, _ = User.objects.get_or_create(
        username="bill_admin",
        defaults={"email": "bill_admin@t.local", "is_staff": True},
    )
    admin.set_password("Test#2026"); admin.save()
    Group.objects.get_or_create(name="Administrators")[0].user_set.add(admin)
    cust_u, _ = User.objects.get_or_create(
        username="bill_cust",
        defaults={"email": "bill_cust@t.local"},
    )
    cust_u.set_password("Test#2026"); cust_u.save()
    Group.objects.get_or_create(name="Customers")[0].user_set.add(cust_u)
    cust, _ = Customer.objects.get_or_create(user=cust_u,
                                               defaults={"phone": "0"})
    v, _ = Vehicle.objects.get_or_create(
        plate_number="BIL 001",
        defaults={"make": "X", "model": "Y", "year": 2020,
                  "colour": "W", "owner": cust},
    )
    svc, _ = Service.objects.get_or_create(
        slug="bill-svc",
        defaults={"name": "Bill svc", "base_price": 1000,
                  "duration_minutes": 60, "description": "Test"},
    )
    WorkshopOperatingHours.objects.get_or_create(
        day_of_week=2,
        defaults={"opening_time": time(8, 0), "closing_time": time(17, 0),
                  "is_open": True},
    )
    a, _ = Appointment.objects.get_or_create(
        vehicle=v, service=svc,
        appointment_date=date(2026, 12, 23), start_time=time(11, 0),
        defaults={"status": "approved"},
    )
    card, _ = ensure_job_card(a)
    card.labour_cost = 150000
    card.save(update_fields=["labour_cost", "updated_at"])
    for status in ["inspection_completed", "awaiting_customer_approval",
                   "repair_in_progress", "completed"]:
        update_job_status(card, status, admin, ".", bypass_gate=True)
    return card, admin


class InvoiceGenerationTest(TestCase):
    def setUp(self):
        self.card, self.admin = _completed_card()

    def test_generate_creates_invoice_with_correct_number(self):
        inv, err = services.generate_invoice(self.card, self.admin)
        self.assertIsNone(err)
        self.assertTrue(inv.invoice_number.startswith("INV-"))

    def test_second_generation_returns_existing_invoice(self):
        inv1, _ = services.generate_invoice(self.card, self.admin)
        inv2, msg = services.generate_invoice(self.card, self.admin)
        self.assertEqual(inv1.pk, inv2.pk)
        self.assertIsNotNone(msg)

    def test_pending_job_cannot_be_invoiced(self):
        from apps.scheduling.models import Appointment as A
        a = A.objects.create(
            vehicle=self.card.vehicle, service=self.card.service,
            appointment_date=date(2026, 12, 24), start_time=time(9, 0),
            status="pending",
        )
        card2, _ = ensure_job_card(a)
        _, err = services.generate_invoice(card2, self.admin)
        self.assertIsNotNone(err)

    def test_duplicate_invoice_rejected_by_db(self):
        services.generate_invoice(self.card, self.admin)
        with self.assertRaises(IntegrityError):
            Invoice.objects.create(
                job_card=self.card, invoice_number="INV-DUP",
                generated_by=self.admin,
            )


class PaymentTest(TestCase):
    def setUp(self):
        self.card, self.admin = _completed_card()
        inv, _ = services.generate_invoice(self.card, self.admin)
        self.inv = inv

    def test_cash_payment_creates_receipt(self):
        p = services.record_payment(self.inv, 50000, "cash", self.admin)
        self.assertTrue(p.receipt_number.startswith("RCP-"))
        self.assertEqual(p.amount, 50000)

    def test_partial_then_full_payment_reaches_zero_balance(self):
        services.record_payment(self.inv, 100000, "cash", self.admin)
        # After one partial payment state must be partial.
        inv_mid = Invoice.objects.get(pk=self.inv.pk)
        self.assertEqual(inv_mid.payment_state, "partial")
        # Pay the remaining balance with mobile money.
        services.record_payment(inv_mid, inv_mid.balance, "mobile_money",
                                 self.admin, transaction_reference="MM-999")
        inv_final = Invoice.objects.get(pk=self.inv.pk)
        self.assertEqual(inv_final.payment_state, "paid")
        self.assertEqual(inv_final.balance, 0)

    def test_overpayment_refused(self):
        with self.assertRaises(services.BillingError):
            services.record_payment(self.inv, self.inv.total + 1,
                                     "cash", self.admin)
        self.assertEqual(Invoice.objects.get(pk=self.inv.pk).amount_paid, 0)

    def test_zero_amount_refused(self):
        with self.assertRaises(services.BillingError):
            services.record_payment(self.inv, 0, "cash", self.admin)

    def test_payment_state_aggregated_from_rows(self):
        # State must derive from actual rows, not a stored field.
        self.assertEqual(self.inv.payment_state, "unpaid")
        services.record_payment(self.inv, 1, "cash", self.admin)
        self.inv = Invoice.objects.get(pk=self.inv.pk)
        self.assertEqual(self.inv.payment_state, "partial")


class PDFExportTest(TestCase):
    """Invoice and receipt PDF generation must return valid PDF bytes."""

    def setUp(self):
        self.card, self.admin = _completed_card()
        inv, _ = services.generate_invoice(self.card, self.admin)
        self.inv = inv
        self.payment = services.record_payment(
            inv, 10000, "cash", self.admin)

    def test_invoice_pdf_starts_with_pdf_header(self):
        from apps.billing.pdf import invoice_pdf
        response = invoice_pdf(self.inv)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_receipt_pdf_starts_with_pdf_header(self):
        from apps.billing.pdf import receipt_pdf
        response = receipt_pdf(self.payment)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"%PDF"))
