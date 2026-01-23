from rest_framework import serializers
from .models import PurchaseOrder, PurchaseOrderLine


class PurchaseOrderLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseOrderLine
        fields = ["id", "item", "part_number", "item_name", "qty", "unit_price", "line_total"]
        read_only_fields = ["line_total"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    # match your frontend names
    orderNumber = serializers.CharField(source="po_number", required=False)
    supplier = serializers.CharField(source="supplier_name", required=False, allow_blank=True)
    orderDate = serializers.DateField(source="order_date", required=False)
    expectedDate = serializers.DateField(source="expected_date", required=False, allow_null=True)
    items = serializers.CharField(source="items_summary", required=False, allow_blank=True)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    status = serializers.CharField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True)

    lines = PurchaseOrderLineSerializer(many=True, required=False)

    class Meta:
        model = PurchaseOrder
        fields = [
            "id",
            "orderNumber",
            "supplier",
            "orderDate",
            "expectedDate",
            "items",
            "amount",
            "status",
            "notes",
            "lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def create(self, validated_data):
        lines_data = validated_data.pop("lines", [])

        # Attempt to link supplier FK by name (optional)
        supplier_name = validated_data.get("supplier_name", "").strip()
        if supplier_name and not validated_data.get("supplier"):
            # not needed; kept for clarity
            pass

        po = PurchaseOrder.objects.create(**validated_data)

        for ln in lines_data:
            PurchaseOrderLine.objects.create(purchase_order=po, **ln)

        return po

    def update(self, instance, validated_data):
        lines_data = validated_data.pop("lines", None)

        for k, v in validated_data.items():
            setattr(instance, k, v)
        instance.save()

        # Optional: replace lines if provided
        if lines_data is not None:
            instance.lines.all().delete()
            for ln in lines_data:
                PurchaseOrderLine.objects.create(purchase_order=instance, **ln)

        return instance