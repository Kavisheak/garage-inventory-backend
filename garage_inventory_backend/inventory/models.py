from django.db import models
from suppliers.models import Supplier

class InventoryItem(models.Model):
    garage_name = models.CharField(max_length=120, blank=True, default="")  # <-- add

    # per-garage unique (remove global unique=True)
    part_number = models.CharField(max_length=50)

    name = models.CharField(max_length=255)
    category = models.CharField(max_length=100, blank=True, default="")
    qty = models.PositiveIntegerField(default=0)
    min_stock = models.PositiveIntegerField(default=0)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    location = models.CharField(max_length=100, blank=True, default="")

    supplier_name = models.CharField(max_length=150, blank=True, default="")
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
        constraints = [
            models.UniqueConstraint(fields=["garage_name", "part_number"], name="uniq_part_number_per_garage"),
        ]

    def __str__(self) -> str:
        return f"{self.part_number} - {self.name}"