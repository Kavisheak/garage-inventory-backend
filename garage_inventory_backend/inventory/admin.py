from django.contrib import admin
from .models import InventoryItem

@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ("part_number", "name", "category", "qty", "min_stock", "price", "location", "supplier")
    search_fields = ("part_number", "name", "category", "location", "supplier")
