from django.db import models
from django.utils import timezone

from inventory.models import InventoryItem


class SalesUsageTransaction(models.Model):
    SALE = "Sale"
    USAGE = "Usage"

    TYPE_CHOICES = [
        (SALE, "Sale"),
        (USAGE, "Usage"),
    ]

    # Use TR-001 style id so frontend can display directly
    txn_id = models.CharField(max_length=20, unique=True)

    # Link to inventory item when possible (optional because UI can send just item name)
    item = models.ForeignKey(
        InventoryItem,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sales_usage_transactions",
    )

    item_name = models.CharField(max_length=255)  # snapshot
    part_number = models.CharField(max_length=50, blank=True, default="")

    qty = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    customer = models.CharField(max_length=255, blank=True, default="")
    txn_type = models.CharField(max_length=10, choices=TYPE_CHOICES)

    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.txn_id} {self.txn_type} {self.item_name}"
