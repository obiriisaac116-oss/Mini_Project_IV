"""Customer review model for AutoCare Workshop.

Entity covered: 16 Reviews and Ratings.

One review per completed job card (OneToOneField enforces uniqueness),
rating 1-5 stars with an optional comment. Only the customer who owns
the job's vehicle reaches the creation view.
"""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class Review(models.Model):
    job_card = models.OneToOneField(
        "jobs.JobCard", on_delete=models.CASCADE, related_name="review"
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    comment = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True,
        on_delete=models.SET_NULL, related_name="reviews_written",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                check=Q(rating__gte=1) & Q(rating__lte=5),
                name="review_rating_between_1_and_5",
            ),
        ]

    def __str__(self):
        return f"{self.rating}/5 for job card #{self.job_card_id}"

    @property
    def stars(self):
        return "\u2605" * self.rating
