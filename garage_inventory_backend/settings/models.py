from django.conf import settings as dj_settings
from django.db import models


class GarageSettings(models.Model):
    """
    Single row (id=1) for garage-wide settings.
    Staff: read-only
    Manager/Admin: can edit
    """
    name = models.CharField(max_length=200, default="Auto Works Garage")
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=50, blank=True, default="")
    address = models.CharField(max_length=255, blank=True, default="")
    low_stock_threshold = models.PositiveIntegerField(default=20)
    currency = models.CharField(max_length=10, default="USD")

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.name


class UserPreferences(models.Model):
    """
    Per-user preferences.
    Staff + Manager/Admin: can edit their own preferences
    """
    user = models.OneToOneField(
        dj_settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="user_preferences",
    )

    notify_low_stock = models.BooleanField(default=True)
    notify_new_orders = models.BooleanField(default=True)
    notify_deliveries = models.BooleanField(default=False)
    notify_sales = models.BooleanField(default=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Prefs({self.user_id})"
