from django.db import models


class Supplier(models.Model):
    name = models.CharField(max_length=200)
    contact = models.CharField(max_length=150, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=50, blank=True, default="")
    products = models.CharField(max_length=255, blank=True, default="")
    address = models.TextField(blank=True, default="")

    # Optional metrics (keep if your UI expects them)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    orders = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["name"], name="uniq_supplier_name"),
        ]

    def __str__(self) -> str:
        return self.name
