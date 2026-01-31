from rest_framework import serializers
from .models import GarageSettings, UserPreferences


class GarageSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = GarageSettings
        fields = [
            "name",
            "email",
            "phone",
            "address",
            "low_stock_threshold",
            "currency",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]


class UserPreferencesSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserPreferences
        fields = [
            "notify_low_stock",
            "notify_new_orders",
            "notify_deliveries",
            "notify_sales",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]