from rest_framework import serializers
from .models import Supplier
from purchase_orders.models import PurchaseOrder  # <-- add


class SupplierSerializer(serializers.ModelSerializer):
    # Override "orders" to come from annotated value (or fallback)
    orders = serializers.SerializerMethodField()

    class Meta:
        model = Supplier
        fields = [
            "id",
            "name",
            "contact",
            "email",
            "phone",
            "products",
            "address",
            "rating",
            "orders",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["rating", "orders", "created_at", "updated_at"]

    def get_orders(self, obj: Supplier) -> int:
        # Prefer queryset annotation (fast for list pages)
        v = getattr(obj, "orders_calc", None)
        if v is not None:
            return int(v)

        # Fallback (works for detail views if annotation not present)
        return (
            PurchaseOrder.objects.filter(supplier_name=obj.name)
            .exclude(status=PurchaseOrder.CANCELED)
            .count()
        )