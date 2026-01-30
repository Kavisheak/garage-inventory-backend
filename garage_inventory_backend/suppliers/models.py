from django.db import models

class Supplier(models.Model):
    garage_name = models.CharField(max_length=120, blank=True, default="")  # <-- add

    # per-garage unique (remove global unique=True)
    name = models.CharField(max_length=200)

    contact = models.CharField(max_length=150, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=50, blank=True, default="")
    products = models.TextField(blank=True, default="")
    address = models.TextField(blank=True, default="")

    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0)
    orders = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "-updated_at", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["garage_name", "name"], name="uniq_supplier_per_garage"),
        ]

    def __str__(self) -> str:
        return self.name
