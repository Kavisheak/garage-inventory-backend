from django.db import models

# Create your models here.

class Category(models.Model):
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True, default="")
    color = models.CharField(max_length=40, blank=True, default="bg-blue-500")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["name"], name="uniq_category_name"),
        ]

    def __str__(self) -> str:
        return self.name
