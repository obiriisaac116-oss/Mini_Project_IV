"""Tests for report query functions and export endpoints."""

from django.contrib.auth.models import Group
from django.test import TestCase

from apps.accounts.models import User
from apps.reports import queries


def _admin():
    u, _ = User.objects.get_or_create(
        username="rpt_admin",
        defaults={"email": "rpt@t.local", "is_staff": True,
                  "is_superuser": True},
    )
    u.set_password("Test#2026"); u.save()
    Group.objects.get_or_create(name="Administrators")[0].user_set.add(u)
    return u


class QueryFunctionTest(TestCase):
    def test_appointment_counts_returns_dict(self):
        c = queries.appointment_counts()
        for key in ("total", "pending", "approved", "completed",
                    "cancelled", "rejected"):
            self.assertIn(key, c)
            self.assertIsInstance(c[key], int)

    def test_financial_summary_returns_dict(self):
        f = queries.financial_summary()
        for key in ("total_received", "paid_count", "partial_count",
                    "unpaid_count", "outstanding"):
            self.assertIn(key, f)

    def test_mechanic_performance_returns_list(self):
        rows = queries.mechanic_performance()
        self.assertIsInstance(rows, list)

    def test_inventory_stock_returns_list(self):
        rows = queries.inventory_stock()
        self.assertIsInstance(rows, list)

    def test_customer_activity_returns_list(self):
        rows = queries.customer_activity()
        self.assertIsInstance(rows, list)


class ExportEndpointTest(TestCase):
    def setUp(self):
        self.admin = _admin()
        self.client.force_login(self.admin)

    def _xlsx(self, url):
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200)
        self.assertIn("spreadsheetml", r["Content-Type"])
        return r

    def _pdf(self, url):
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertTrue(r.content.startswith(b"%PDF"))
        return r

    def test_appointments_excel(self):
        self._xlsx("/dashboard/reports/appointments/excel/")

    def test_appointments_pdf(self):
        self._pdf("/dashboard/reports/appointments/pdf/")

    def test_financial_excel(self):
        self._xlsx("/dashboard/reports/financial/excel/")

    def test_financial_pdf(self):
        self._pdf("/dashboard/reports/financial/pdf/")

    def test_mechanics_excel(self):
        self._xlsx("/dashboard/reports/mechanics/excel/")

    def test_mechanics_pdf(self):
        self._pdf("/dashboard/reports/mechanics/pdf/")

    def test_inventory_excel(self):
        self._xlsx("/dashboard/reports/inventory/excel/")

    def test_inventory_pdf(self):
        self._pdf("/dashboard/reports/inventory/pdf/")

    def test_customers_excel(self):
        self._xlsx("/dashboard/reports/customers/excel/")

    def test_customers_pdf(self):
        self._pdf("/dashboard/reports/customers/pdf/")

    def test_reports_blocked_for_customer(self):
        cust_u = User.objects.create_user(
            username="rpt_cust", password="Test#2026",
            email="rpt_cust@t.local")
        Group.objects.get_or_create(name="Customers")[0].user_set.add(cust_u)
        self.client.force_login(cust_u)
        r = self.client.get("/dashboard/reports/")
        self.assertNotEqual(r.status_code, 200)
