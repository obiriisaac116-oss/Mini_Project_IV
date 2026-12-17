"""Reusable role-based view guards."""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def customer_required(view):
    """Allow only customer-role users; others bounce to their dashboard."""

    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.role != "customer":
            messages.warning(request, "That page is for customer accounts.")
            return redirect("accounts:dashboard_redirect")
        return view(request, *args, **kwargs)

    return wrapper


def mechanic_required(view):
    """Allow only mechanic-role users; others bounce to their dashboard."""

    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.role != "mechanic":
            messages.warning(request, "That page is for mechanic accounts.")
            return redirect("accounts:dashboard_redirect")
        return view(request, *args, **kwargs)

    return wrapper
