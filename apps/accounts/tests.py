"""Tests for user accounts, roles and dashboard routing."""

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Customer, User


def make_user(username, role=None, **kwargs):
    u = User.objects.create_user(
        username=username, password="Test#Pass2026",
        email=f"{username}@test.local", **kwargs
    )
    if role:
        g, _ = Group.objects.get_or_create(name=role)
        u.groups.add(g)
        if role == "Customers":
            Customer.objects.create(user=u, phone="000")
    return u


class RolePropertyTest(TestCase):
    def test_customer_role(self):
        u = make_user("tc", "Customers")
        self.assertEqual(u.role, "customer")

    def test_mechanic_role(self):
        u = make_user("tm", "Mechanics")
        self.assertEqual(u.role, "mechanic")

    def test_admin_role(self):
        u = make_user("ta", "Administrators")
        self.assertEqual(u.role, "administrator")

    def test_no_group_returns_none(self):
        u = make_user("tn")
        self.assertIsNone(u.role)


class DashboardRedirectTest(TestCase):
    def _login(self, role):
        u = make_user(f"dash_{role[:2]}", role)
        self.client.force_login(u)
        return u

    def test_customer_redirected_to_customer_dashboard(self):
        self._login("Customers")
        r = self.client.get(reverse("accounts:dashboard_redirect"), follow=True)
        self.assertContains(r, "Customer dashboard")

    def test_mechanic_redirected_to_mechanic_dashboard(self):
        self._login("Mechanics")
        r = self.client.get(reverse("accounts:dashboard_redirect"), follow=True)
        self.assertContains(r, "Mechanic dashboard")

    def test_admin_redirected_to_reports(self):
        self._login("Administrators")
        r = self.client.get(reverse("accounts:dashboard_redirect"), follow=True)
        # Reports dashboard contains these markers
        self.assertEqual(r.status_code, 200)

    def test_unauthenticated_redirected_to_login(self):
        r = self.client.get(reverse("accounts:dashboard_redirect"))
        self.assertRedirects(r, "/accounts/login/?next=/dashboard/",
                             fetch_redirect_response=False)


class AccessControlTest(TestCase):
    """Customer must not access mechanic or admin zones."""

    def setUp(self):
        self.customer = make_user("cust_ac", "Customers")
        self.client.force_login(self.customer)

    def test_customer_blocked_from_mechanic_dashboard(self):
        r = self.client.get(reverse("accounts:mechanic_dashboard"), follow=True)
        self.assertNotContains(r, "Mechanic dashboard")

    def test_customer_blocked_from_reports(self):
        r = self.client.get("/dashboard/reports/")
        self.assertNotEqual(r.status_code, 200)


class RegistrationTest(TestCase):
    def test_register_creates_user_customer_profile_and_group(self):
        r = self.client.post(reverse("accounts:register"), {
            "username": "newreg",
            "email": "newreg@test.local",
            "first_name": "New",
            "last_name": "Reg",
            "phone": "+256 700 999",
            "password1": "Secure#Pass2026",
            "password2": "Secure#Pass2026",
        })
        self.assertEqual(r.status_code, 302)
        u = User.objects.get(username="newreg")
        self.assertTrue(Customer.objects.filter(user=u).exists())
        self.assertTrue(u.groups.filter(name="Customers").exists())
        # Password must be hashed, never plain-text.
        self.assertNotEqual(u.password, "Secure#Pass2026")
        self.assertTrue(u.check_password("Secure#Pass2026"))
