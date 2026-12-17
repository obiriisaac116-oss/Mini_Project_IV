"""Ensure the three role groups exist and keep superusers administrative."""

from django.contrib.auth.models import Group
from django.db.models.signals import post_migrate, post_save
from django.dispatch import receiver

from .models import User

ROLE_GROUPS = ("Administrators", "Mechanics", "Customers")


def ensure_groups():
    for name in ROLE_GROUPS:
        Group.objects.get_or_create(name=name)


@receiver(post_migrate)
def ensure_role_groups(sender, **kwargs):
    """Create the role groups after every migrate, including fresh installs."""
    ensure_groups()


@receiver(post_save, sender=User)
def superuser_gets_administrator_group(sender, instance, **kwargs):
    """Every superuser also carries the Administrators group.

    The group carries the role label used across the UI; is_superuser alone
    still controls access to the Django admin site.
    """
    if instance.is_superuser:
        admin_group, _ = Group.objects.get_or_create(name="Administrators")
        instance.groups.add(admin_group)
