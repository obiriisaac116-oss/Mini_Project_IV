"""Admin review of quotations and inspection of their priced items."""

from django.contrib import admin, messages

from . import services
from .models import Quotation, QuotationItem


class QuotationItemInline(admin.TabularInline):
    model = QuotationItem
    extra = 0
    readonly_fields = ("spare_part", "quantity", "quoted_unit_price")

    def has_add_permission(self, request, obj=None):
        return False  # items are snapshot rows created by preparation

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ("job_card", "version", "status", "labour_cost",
                    "parts_cost", "total", "prepared_by", "reviewed_by")
    list_filter = ("status",)
    search_fields = ("job_card__appointment__vehicle__plate_number",)
    readonly_fields = ("job_card", "version", "labour_cost", "notes",
                        "prepared_by", "reviewed_by", "prepared_at",
                        "reviewed_at", "responded_at")
    inlines = [QuotationItemInline]
    actions = ("send_to_customer", "decline_before_sending")

    @admin.display(description="Parts cost")
    def parts_cost(self, obj):
        return obj.parts_cost

    @admin.display(description="Total")
    def total(self, obj):
        return obj.total

    def has_add_permission(self, request):
        return False  # quotations are prepared by mechanics

    @admin.action(description="Review: send to customer")
    def send_to_customer(self, request, queryset):
        sent = 0
        for quotation in queryset.filter(
                status=Quotation.STATUS_PENDING_REVIEW):
            _, error = services.review_quotation(
                quotation, request.user, approve=True)
            sent += 0 if error else 1
        self.message_user(request, f"{sent} quotation(s) awaiting customer.",
                          messages.SUCCESS)

    @admin.action(description="Review: decline before sending")
    def decline_before_sending(self, request, queryset):
        declined = 0
        for quotation in queryset.filter(
                status=Quotation.STATUS_PENDING_REVIEW):
            _, error = services.review_quotation(
                quotation, request.user, approve=False,
                note="Declined during administrator review.")
            declined += 0 if error else 1
        self.message_user(request, f"{declined} quotation(s) declined.",
                          messages.WARNING)
