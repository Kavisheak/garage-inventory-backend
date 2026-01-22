from django.contrib import admin
from .models import SalesUsageTransaction


@admin.register(SalesUsageTransaction)
class SalesUsageTransactionAdmin(admin.ModelAdmin):
    list_display = ("txn_id", "txn_type", "item_name", "part_number", "qty", "unit_price", "total", "created_at")
    list_filter = ("txn_type",)
    search_fields = ("txn_id", "item_name", "part_number", "customer")
