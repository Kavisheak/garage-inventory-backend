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
    supplier = serializers.SerializerMethodField()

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
            "supplier_id",
            "created_at",
            "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        request = self.context.get("request")
        if request and getattr(request, "user", None) and request.user.is_authenticated:
            garage_name = (getattr(getattr(request.user, "profile", None), "garage_name", "") or "").strip()
            if garage_name:
                self.fields["supplier_id"].queryset = Supplier.objects.filter(garage_name=garage_name)
            else:
                self.fields["supplier_id"].queryset = Supplier.objects.none()

    def get_supplier(self, obj: InventoryItem) -> str:
        if obj.supplier_id:
            return obj.supplier.name
        return obj.supplier_name or ""