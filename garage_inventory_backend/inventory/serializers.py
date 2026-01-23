from rest_framework import serializers
from suppliers.models import Supplier
from .models import InventoryItem

class InventoryItemSerializer(serializers.ModelSerializer):
    supplier_id = serializers.PrimaryKeyRelatedField(
        source="supplier",
        queryset=Supplier.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
    )
    supplier = serializers.SerializerMethodField()  # string for UI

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
            "supplier",      # string
            "supplier_id",   # write-only
            "created_at",
            "updated_at",
        ]

    def get_supplier(self, obj: InventoryItem) -> str:
        if obj.supplier_id:
            return obj.supplier.name
        return obj.supplier_name or ""