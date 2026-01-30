from django.db import transaction
from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.exceptions import PermissionDenied

from accounts.permissions import ReadOnlyForStaffWriteForManagerAdmin, IsManagerOrAdmin
from inventory.models import InventoryItem
from .models import Supplier
from .serializers import SupplierSerializer


class SupplierViewSet(viewsets.ModelViewSet):
    serializer_class = SupplierSerializer
    permission_classes = [ReadOnlyForStaffWriteForManagerAdmin]

    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["name", "contact", "email", "phone", "products", "address"]
    filterset_fields = ["name"]

    def get_queryset(self):
        return Supplier.objects.all()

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

    @transaction.atomic
    def perform_destroy(self, instance: Supplier):
        # Explicit: only manager/admin can delete
        if not IsManagerOrAdmin().has_permission(self.request, self):
            raise PermissionDenied("Not allowed.")

        InventoryItem.objects.filter(
            supplier__isnull=True,
            supplier_name=instance.name,
        ).update(supplier_name="")

        instance.delete()
