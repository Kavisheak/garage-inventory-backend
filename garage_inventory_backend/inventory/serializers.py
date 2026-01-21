from rest_framework import serializers
from .models import InventoryItem

class InventoryItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InventoryItem
        fields = [
            "id",
            "part_number",
            "name",
            "category",
            "qty",
            "min_stock",
            "price",
            "location",
            "supplier",
            "created_at",
            "updated_at",
        ]