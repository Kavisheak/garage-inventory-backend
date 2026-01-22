from django.db import models

# Create your models here.

class Category(models.Model):
    # Keep name as the canonical identifier since InventoryItem.category is a string currently.
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default="")
    color = models.CharField(max_length=50, blank=True, default="bg-blue-500")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "-updated_at", "-created_at"]

    def __str__(self) -> str:
        return self.name
