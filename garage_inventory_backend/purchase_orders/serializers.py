from decimal import Decimal
from rest_framework import serializers
from .models import PurchaseOrder, PurchaseOrderLine


class PurchaseOrderLineSerializer(serializers.ModelSerializer):
    unit_price = serializers.DecimalField(
        source="unit_cost",
        max_digits=10,
        decimal_places=2,
        required=False,
    )

    class Meta:
        model = PurchaseOrderLine
        fields = ["id", "item", "part_number", "item_name", "qty", "unit_price", "line_total"]
        read_only_fields = ["line_total"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    # frontend names -> model fields
    orderNumber = serializers.CharField(source="po_number", required=False)
    supplier = serializers.CharField(source="supplier_name", required=False, allow_blank=True)

    # ✅ now stored in model
    orderDate = serializers.DateField(source="order_date", required=False, allow_null=True)
    expectedDate = serializers.DateField(source="expected_date", required=False, allow_null=True)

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

    def _create_lines(self, po: PurchaseOrder, lines_data):
        for ln in lines_data:
            qty = int(ln.get("qty") or 0)
            unit_cost = ln.get("unit_cost") or Decimal("0")
            line_total = (Decimal(qty) * Decimal(unit_cost)).quantize(Decimal("0.01"))

            PurchaseOrderLine.objects.create(
                po=po,
                line_total=line_total,
                **ln,
            )

    def create(self, validated_data):
        lines_data = validated_data.pop("lines", [])
        po = PurchaseOrder.objects.create(**validated_data)
        self._create_lines(po, lines_data)
        return po

    def update(self, instance, validated_data):
        lines_data = validated_data.pop("lines", None)

        for k, v in validated_data.items():
            setattr(instance, k, v)
        instance.save()

        if lines_data is not None:
            instance.lines.all().delete()
            self._create_lines(instance, lines_data)

        return instance