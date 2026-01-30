from django.db import models
from django.utils import timezone

from inventory.models import InventoryItem
from suppliers.models import Supplier


class PurchaseOrder(models.Model):
    PENDING = "Pending"
    APPROVED = "Approved"
    SHIPPED = "Shipped"
    DELIVERED = "Delivered"
    CANCELED = "Canceled"

    STATUS_CHOICES = [
        (PENDING, "Pending"),
        (APPROVED, "Approved"),
        (SHIPPED, "Shipped"),
        (DELIVERED, "Delivered"),
        (CANCELED, "Canceled"),
    ]

    garage_name = models.CharField(max_length=120, blank=True, default="")  # <-- add

    po_number = models.CharField(max_length=30)  # remove global unique=True

    supplier = models.ForeignKey(Supplier, null=True, blank=True, on_delete=models.SET_NULL)
    supplier_name = models.CharField(max_length=200, blank=True, default="")

    order_date = models.DateField(default=timezone.localdate)
    expected_date = models.DateField(null=True, blank=True)

    items_summary = models.TextField(blank=True, default="")
    notes = models.TextField(blank=True, default="")

    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["garage_name", "po_number"], name="uniq_po_number_per_garage"),
        ]

    def __str__(self) -> str:
        return self.po_number


class PurchaseOrderLine(models.Model):
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name="lines",
    )

    item = models.ForeignKey(InventoryItem, null=True, blank=True, on_delete=models.SET_NULL)
    part_number = models.CharField(max_length=50, blank=True, default="")
    item_name = models.CharField(max_length=255, blank=True, default="")

    qty = models.PositiveIntegerField(default=0)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    line_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]

    def save(self, *args, **kwargs):
        self.line_total = (self.qty or 0) * (self.unit_price or 0)
        # snapshot fields if linked
        if self.item:
            self.part_number = self.part_number or self.item.part_number
            self.item_name = self.item_name or self.item.name
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.purchase_order.po_number} - {self.part_number or self.item_name}"
