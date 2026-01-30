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

    garage_name = models.CharField(max_length=120, blank=True, default="")  # <-- add

    txn_id = models.CharField(max_length=20)  # remove global unique=True if you want per-garage IDs

    # Link to inventory item when possible (optional because UI can send just item name)
    item = models.ForeignKey(
        InventoryItem,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sales_usage_transactions",
    )

    item_name = models.CharField(max_length=255)
    part_number = models.CharField(max_length=50, blank=True, default="")

    qty = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    customer = models.CharField(max_length=255, blank=True, default="")
    txn_type = models.CharField(max_length=10, choices=TYPE_CHOICES)

    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["garage_name", "txn_id"], name="uniq_txn_id_per_garage"),
        ]

    def __str__(self) -> str:
        return f"{self.txn_id} {self.txn_type} {self.item_name}"
