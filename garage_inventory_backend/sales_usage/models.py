from django.db import models
from inventory.models import InventoryItem


class SalesUsageTransaction(models.Model):
    SALE = "Sale"
    USAGE = "Usage"

    TYPE_CHOICES = [
        (SALE, "Sale"),
        (USAGE, "Usage"),
    ]

    txn_id = models.CharField(max_length=40, unique=True)
    txn_type = models.CharField(max_length=10, choices=TYPE_CHOICES)

    item = models.ForeignKey(InventoryItem, null=True, blank=True, on_delete=models.SET_NULL)
    item_name = models.CharField(max_length=255)
    part_number = models.CharField(max_length=64, blank=True, default="")

    qty = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    customer = models.CharField(max_length=200, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.txn_id
