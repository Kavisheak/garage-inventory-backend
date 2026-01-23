from django.contrib import admin
from .models import PurchaseOrder, PurchaseOrderLine


class PurchaseOrderLineInline(admin.TabularInline):
    model = PurchaseOrderLine
    extra = 0


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("po_number", "supplier_name", "status", "order_date", "expected_date", "amount", "updated_at")
    list_filter = ("status",)
    search_fields = ("po_number", "supplier_name", "items_summary", "notes")
    inlines = [PurchaseOrderLineInline]
