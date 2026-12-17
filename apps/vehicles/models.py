"""Vehicle model for AutoCare Workshop.

Entity covered: 3 Vehicles.

- Each vehicle belongs to exactly one Customer profile.
- plate_number is unique across the whole workshop. Plates are stored
  upper-cased and trimmed by the form layer so that "uba 123x" and
  "UBA 123X" cannot both exist.
- A vehicle's owner determines who may view, edit, or book with it;
  appointment ownership is resolved through this relationship.
"""

from datetime import date

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


def current_year() -> int:
    return date.today().year


class Vehicle(models.Model):
    owner = models.ForeignKey(
        "accounts.Customer",
        on_delete=models.CASCADE,
        related_name="vehicles",
    )
    plate_number = models.CharField(
        max_length=15,
        unique=True,
        help_text="Registration/plate number, unique across the workshop.",
    )
    make = models.CharField(max_length=50)
    model = models.CharField(max_length=50)
    year = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1950),
            MaxValueValidator(current_year() + 1),
        ],
    )
    colour = models.CharField(max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["plate_number"]

    def __str__(self):
        return f"{self.plate_number} ({self.make} {self.model})"
