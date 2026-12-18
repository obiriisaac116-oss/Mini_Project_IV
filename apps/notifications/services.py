"""Helpers that create notifications for real workflow events."""

from .models import Notification


def notify(user, title, message, link=""):
    if user is None:
        return None
    return Notification.objects.create(
        user=user, title=title, message=message, link=link or ""
    )


def notify_role(group_name, title, message, link=""):
    """Send one notification to every member of a role group."""
    from django.contrib.auth.models import Group

    group = Group.objects.filter(name=group_name).first()
    if group is None:
        return
    for user in group.user_set.filter(is_active=True):
        notify(user, title, message, link)


def notify_active_mechanic(job_card, title, message, link=""):
    assignment = job_card.active_mechanic
    if assignment is not None:
        notify(assignment.mechanic, title, message, link)


def notify_customer(job_card, title, message, link=""):
    notify(job_card.customer.user, title, message, link)
