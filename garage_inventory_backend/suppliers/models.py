from django.db import models

# Create your models here.

class Supplier(models.Model):
    # InventoryItem.supplier is currently a string, so name is the canonical identifier.
    name = models.CharField(max_length=200, unique=True)

    contact = models.CharField(max_length=150, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=50, blank=True, default="")
    products = models.TextField(blank=True, default="")
    address = models.TextField(blank=True, default="")

    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0)  # optional
    orders = models.PositiveIntegerField(default=0)  # optional

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "-updated_at", "-created_at"]

    def __str__(self) -> str:
        return self.name
