from django.contrib import admin

from .models import SparePart


@admin.register(SparePart)
class SparePartAdmin(admin.ModelAdmin):
    list_display = ("name", "part_number", "unit_price",
                    "quantity_in_stock", "minimum_stock", "low_stock")
    list_filter = ("name",)
    search_fields = ("name", "part_number")

    @admin.display(boolean=True, description="Low stock")
    def low_stock(self, obj):
        return obj.is_low_stock
