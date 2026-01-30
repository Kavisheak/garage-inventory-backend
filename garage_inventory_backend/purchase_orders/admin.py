from django.contrib import admin
from .models import PurchaseOrder, PurchaseOrderLine


class PurchaseOrderLineInline(admin.TabularInline):
    model = PurchaseOrderLine
    extra = 0


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "po_number", "supplier_name", "status", "total", "created_at", "updated_at")
    list_filter = ("status",)
    search_fields = ("po_number", "supplier_name", "items_summary", "notes")
    inlines = [PurchaseOrderLineInline]


@admin.register(PurchaseOrderLine)
class PurchaseOrderLineAdmin(admin.ModelAdmin):
    list_display = ("id", "po", "part_number", "item_name", "qty", "unit_cost", "line_total")
    search_fields = ("po__po_number", "part_number", "item_name")
