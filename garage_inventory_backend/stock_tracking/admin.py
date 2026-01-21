from django.contrib import admin
from .models import StockTarget, StockMovement

@admin.register(StockTarget)
class StockTargetAdmin(admin.ModelAdmin):
    list_display = ("item", "target_stock", "updated_at")
    search_fields = ("item__part_number", "item__name")

@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("item", "movement_type", "delta", "created_at")
    list_filter = ("movement_type",)
    search_fields = ("item__part_number", "item__name", "note")
