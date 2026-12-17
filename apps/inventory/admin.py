from django.contrib import admin

from . import services
from .models import PartUsed, SparePart


@admin.register(SparePart)
class SparePartAdmin(admin.ModelAdmin):
    list_display = ("name", "part_number", "unit_price",
                    "quantity_in_stock", "minimum_stock", "low_stock")
    list_filter = ("name",)
    search_fields = ("name", "part_number")

    @admin.display(boolean=True, description="Low stock")
    def low_stock(self, obj):
        return obj.is_low_stock


@admin.register(PartUsed)
class PartUsedAdmin(admin.ModelAdmin):
    list_display = ("job_card", "spare_part", "quantity",
                    "unit_price_at_use", "recorded_by", "recorded_at")
    list_filter = ("spare_part",)
    search_fields = ("job_card__appointment__vehicle__plate_number",
                     "spare_part__name")
    readonly_fields = [f.name for f in PartUsed._meta.fields]

    def has_add_permission(self, request):
        return False  # usage rows are created by the stock service only

    def has_change_permission(self, request, obj=None):
        return False  # snapshot rows are immutable; incorrect rows are deleted

    def delete_model(self, request, obj):
        # Deleting a usage row is a correction: restore the stock.
        services.remove_part_used(obj)

    def delete_queryset(self, request, queryset):
        for row in queryset:
            services.remove_part_used(row)
