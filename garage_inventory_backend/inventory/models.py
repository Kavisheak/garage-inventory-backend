from django.db import models
from suppliers.models import Supplier  # <-- add

class InventoryItem(models.Model):
    part_number = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    category = models.CharField(max_length=100, blank=True, default="")
    qty = models.PositiveIntegerField(default=0)
    min_stock = models.PositiveIntegerField(default=0)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    location = models.CharField(max_length=100, blank=True, default="")

    # OLD was: supplier = models.CharField(...)
    supplier_name = models.CharField(max_length=150, blank=True, default="")  # legacy/snapshot
    supplier = models.ForeignKey(
        Supplier,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="inventory_items",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-created_at"]

    def __str__(self) -> str:
        return f"{self.part_number} - {self.name}"