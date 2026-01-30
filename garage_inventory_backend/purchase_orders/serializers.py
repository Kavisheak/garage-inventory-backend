from rest_framework import serializers
from .models import PurchaseOrder, PurchaseOrderLine


class PurchaseOrderLineSerializer(serializers.ModelSerializer):
    unit_price = serializers.DecimalField(source="unit_cost", max_digits=10, decimal_places=2, required=False)

    class Meta:
        model = PurchaseOrderLine
        fields = ["id", "item", "part_number", "item_name", "qty", "unit_price", "line_total"]
        read_only_fields = ["line_total"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    # frontend names -> model fields
    orderNumber = serializers.CharField(source="po_number", required=False)
    supplier = serializers.CharField(source="supplier_name", required=False, allow_blank=True)

    # Your model currently does NOT have order_date/expected_date.
    # Keep these as optional read/write but store them nowhere (or add fields later).
    orderDate = serializers.DateField(required=False, allow_null=True)
    expectedDate = serializers.DateField(required=False, allow_null=True)

    items = serializers.CharField(source="items_summary", required=False, allow_blank=True)
    amount = serializers.DecimalField(source="total", max_digits=12, decimal_places=2, required=False)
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

        # Drop orderDate/expectedDate since model doesn't have them (for now)
        validated_data.pop("orderDate", None)
        validated_data.pop("expectedDate", None)

        po = PurchaseOrder.objects.create(**validated_data)

        for ln in lines_data:
            PurchaseOrderLine.objects.create(po=po, **ln)

        return po

    def update(self, instance, validated_data):
        lines_data = validated_data.pop("lines", None)

        validated_data.pop("orderDate", None)
        validated_data.pop("expectedDate", None)

        for k, v in validated_data.items():
            setattr(instance, k, v)
        instance.save()

        if lines_data is not None:
            instance.lines.all().delete()
            for ln in lines_data:
                PurchaseOrderLine.objects.create(po=instance, **ln)

        return instance