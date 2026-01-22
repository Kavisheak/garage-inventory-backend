from django.contrib import admin
from .models import Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "contact", "email", "phone", "rating", "orders", "updated_at")
    search_fields = ("name", "contact", "email", "phone", "products", "address")
