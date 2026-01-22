from rest_framework import serializers
from .models import SalesUsageTransaction


class SalesUsageTransactionSerializer(serializers.ModelSerializer):
    # expose TR-xxx as `id` to match your frontend table usage
    id = serializers.CharField(source="txn_id", read_only=True)

    class Meta:
        model = SalesUsageTransaction
        fields = [
            "id",
            "txn_type",
            "item_name",
            "part_number",
            "qty",
            "unit_price",
            "total",
            "customer",
            "created_at",
        ]
        read_only_fields = ["id", "total", "created_at"]