"""Customer self-registration form."""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group

from .models import Customer, User


class CustomerRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, label="First name")
    last_name = forms.CharField(max_length=150, label="Last name")
    phone = forms.CharField(
        max_length=20,
        label="Phone number",
        help_text="A phone number the workshop can reach you on.",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "first_name", "last_name")

    def save(self, commit=True):
        """Create the account, the Customer profile, and the group membership.

        Django's UserCreationForm already hashes the password; no
        plain-text password is ever stored.
        """
        user = super().save(commit=commit)
        if commit:
            customer_group, _ = Group.objects.get_or_create(name="Customers")
            user.groups.add(customer_group)
            Customer.objects.create(
                user=user, phone=self.cleaned_data["phone"]
            )
        return user
