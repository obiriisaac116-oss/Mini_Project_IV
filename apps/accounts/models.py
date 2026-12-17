"""User and Customer models for AutoCare Workshop.

Entities covered: 1 Users, 2 Customers.

Role rules:
- One Django custom User model holds every account.
- Roles (customer, mechanic, administrator) are represented ONLY by Django
  Groups ("Customers", "Mechanics", "Administrators") and their permissions.
  There is deliberately no separate role table.
- Customer is one-to-one with its user account.
- Passwords are hashed by Django's authentication system; plain-text
  passwords never exist anywhere in the database or source code.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """AutoCare Workshop account. Login identifier stays the username."""

    email = models.EmailField("email address", unique=True)

    # createsuperuser will ask for the e-mail in addition to username/password.
    REQUIRED_FIELDS = ["email"]

    @property
    def role(self):
        """Return 'customer', 'mechanic', 'administrator' or None."""
        if self.groups.filter(name="Administrators").exists():
            return "administrator"
        if self.groups.filter(name="Mechanics").exists():
            return "mechanic"
        if self.groups.filter(name="Customers").exists():
            return "customer"
        return None

    def __str__(self):
        return self.get_full_name() or self.username


class Customer(models.Model):
    """Customer profile. One customer per user account (one-to-one)."""

    # The user account is the primary key: guarantees the 1:1 relationship.
    user = models.OneToOneField(
        User,
        primary_key=True,
        on_delete=models.CASCADE,
        related_name="customer_profile",
    )
    phone = models.CharField("phone number", max_length=20)
    address = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["user__username"]

    def __str__(self):
        return self.user.get_full_name() or self.user.username
