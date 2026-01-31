from django.db import transaction
from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.exceptions import PermissionDenied

from django.db.models import OuterRef, Subquery, Count, IntegerField, Value  # <-- add
from django.db.models.functions import Coalesce  # <-- add

from accounts.permissions import ReadOnlyForStaffWriteForManagerAdmin, IsManagerOrAdmin
from inventory.models import InventoryItem
from purchase_orders.models import PurchaseOrder  # <-- add
from .models import Supplier
from .serializers import SupplierSerializer


class SupplierViewSet(viewsets.ModelViewSet):
    serializer_class = SupplierSerializer
    permission_classes = [ReadOnlyForStaffWriteForManagerAdmin]

    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["name", "contact", "email", "phone", "products", "address"]
    filterset_fields = ["name"]

    def get_queryset(self):
        po_counts = (
            PurchaseOrder.objects.filter(
                supplier_name=OuterRef("name"),
                status=PurchaseOrder.DELIVERED,  # <-- only count Delivered
            )
            .values("supplier_name")
            .annotate(c=Count("id"))
            .values("c")[:1]
        )

        return (
            Supplier.objects.all()
            .annotate(
                orders_calc=Coalesce(
                    Subquery(po_counts, output_field=IntegerField()),
                    Value(0),
                )
            )
        )

    def perform_create(self, serializer):
        serializer.save()

    @transaction.atomic
    def perform_update(self, serializer):
        instance: Supplier = self.get_object()
        old_name = instance.name
        updated: Supplier = serializer.save()

        if old_name != updated.name:
            InventoryItem.objects.filter(
                supplier__isnull=True,
                supplier_name=old_name,
            ).update(supplier_name=updated.name)

            # ✅ add this so supplier PO counts don’t break after rename
            PurchaseOrder.objects.filter(supplier_name=old_name).update(supplier_name=updated.name)

    @transaction.atomic
    def perform_destroy(self, instance: Supplier):
        if not IsManagerOrAdmin().has_permission(self.request, self):
            raise PermissionDenied("Not allowed.")

        InventoryItem.objects.filter(
            supplier__isnull=True,
            supplier_name=instance.name,
        ).update(supplier_name="")

        instance.delete()
