from django.db import transaction
from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend

from accounts.tenancy import scope_queryset, get_garage_name
from accounts.permissions import ReadOnlyForStaffWriteForManagerAdmin  # <-- add
from inventory.models import InventoryItem
from .models import Supplier
from .serializers import SupplierSerializer


class SupplierViewSet(viewsets.ModelViewSet):
    serializer_class = SupplierSerializer
    permission_classes = [ReadOnlyForStaffWriteForManagerAdmin]  # <-- add

    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["name", "contact", "email", "phone", "products", "address"]
    filterset_fields = ["name"]

    def get_queryset(self):
        return scope_queryset(Supplier.objects.all(), self.request)

    def perform_create(self, serializer):
        serializer.save(garage_name=get_garage_name(self.request))

    @transaction.atomic
    def perform_update(self, serializer):
        garage_name = get_garage_name(self.request)

        instance: Supplier = self.get_object()  # already scoped by get_queryset()
        old_name = instance.name

        # lock garage_name to current tenant (prevents tampering)
        updated: Supplier = serializer.save(garage_name=garage_name)

        # Update ONLY legacy string supplier_name on items in the SAME garage
        # (FK-based links don't need updates when a Supplier name changes)
        if old_name != updated.name:
            InventoryItem.objects.filter(
                garage_name=garage_name,
                supplier__isnull=True,
                supplier_name=old_name,
            ).update(supplier_name=updated.name)

    @transaction.atomic
    def perform_destroy(self, instance: Supplier):
        garage_name = get_garage_name(self.request)

        # Clear ONLY legacy string supplier_name on items in the SAME garage
        InventoryItem.objects.filter(
            garage_name=garage_name,
            supplier__isnull=True,
            supplier_name=instance.name,
        ).update(supplier_name="")

        # FK links will be set to NULL automatically because InventoryItem.supplier uses SET_NULL
        instance.delete()
