"""Service catalogue model for AutoCare Workshop.

Entity covered: 4 Services.

- Customers (even anonymous visitors) only ever see active services.
- base_price is an indicative price for fixed-price maintenance work.
  Repair jobs are priced per quotation after vehicle inspection, so
  quotation amounts are never copied from this field.
- duration_minutes feeds appointment slot planning in later stages.
"""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


class Service(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField()
    base_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Indicative price for fixed-price work; repairs are quoted after inspection.",
    )
    duration_minutes = models.PositiveSmallIntegerField(
        default=60,
        validators=[MinValueValidator(15), MaxValueValidator(480)],
        help_text="Typical workshop time in minutes.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Inactive services are hidden from customers but kept for history.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("services:detail", args=[self.slug])
