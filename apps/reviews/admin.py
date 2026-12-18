from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("job_card", "customer", "rating", "short_comment",
                    "created_by", "created_at")
    list_filter = ("rating",)
    search_fields = ("job_card__appointment__vehicle__plate_number",
                     "comment")
    readonly_fields = [f.name for f in Review._meta.fields]

    @admin.display(description="Customer")
    def customer(self, obj):
        return obj.job_card.customer

    @admin.display(description="Comment")
    def short_comment(self, obj):
        return (obj.comment[:60] + "...") if len(obj.comment) > 60 \
            else obj.comment

    def has_add_permission(self, request):
        return False  # reviews come from customers only

    def has_change_permission(self, request, obj=None):
        return False  # moderation is limited to removing reviews
