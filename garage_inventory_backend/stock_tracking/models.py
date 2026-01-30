from django.db import models
from inventory.models import InventoryItem


class StockTarget(models.Model):
    """
    Optional per-item target/max stock used for the progress bar (qty/target).
    """
    item = models.OneToOneField(
        InventoryItem,
        on_delete=models.CASCADE,
        related_name="stock_target",
    )
    target_stock = models.PositiveIntegerField(default=100)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Target({self.item.part_number})={self.target_stock}"


class StockMovement(models.Model):
    """
    Tracks stock changes (restock/sale/adjustment).
    We store delta and also update InventoryItem.qty.
    """
    RESTOCK = "Restock"
    SALE = "Sale"
    USAGE = "Usage"
    ADJUSTMENT = "Adjustment"

    TYPE_CHOICES = [
        (RESTOCK, "Restock"),
        (SALE, "Sale"),
        (USAGE, "Usage"),
        (ADJUSTMENT, "Adjustment"),
    ]

    item = models.ForeignKey(InventoryItem, related_name="stock_movements", on_delete=models.CASCADE)
    movement_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    delta = models.IntegerField()  # can be negative
    note = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.movement_type} {self.delta} ({self.item.part_number})"
