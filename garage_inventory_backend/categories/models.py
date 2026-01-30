from django.db import models

# Create your models here.

class Category(models.Model):
    garage_name = models.CharField(max_length=120, blank=True, default="")  # <-- add

    # per-garage unique (remove global unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    color = models.CharField(max_length=50, blank=True, default="bg-blue-500")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "-updated_at", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["garage_name", "name"], name="uniq_category_per_garage"),
        ]

    def __str__(self) -> str:
        return self.name
