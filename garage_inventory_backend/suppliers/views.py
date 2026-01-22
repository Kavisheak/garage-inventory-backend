from django.db import transaction
from rest_framework import filters, viewsets
from django_filters.rest_framework import DjangoFilterBackend  # <-- add

from inventory.models import InventoryItem
from .models import Supplier
from .serializers import SupplierSerializer


class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer

    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["name", "contact", "email", "phone", "products", "address"]
    filterset_fields = ["name"]

    @transaction.atomic
    def perform_update(self, serializer):
        instance: Supplier = self.get_object()
        old_name = instance.name
        updated: Supplier = serializer.save()

        # If supplier name changed, update InventoryItem.supplier strings
        if old_name != updated.name:
            InventoryItem.objects.filter(supplier=old_name).update(supplier=updated.name)

    @transaction.atomic
    def perform_destroy(self, instance: Supplier):
        # If supplier deleted, clear supplier on related inventory items
        InventoryItem.objects.filter(supplier=instance.name).update(supplier="")
        instance.delete()


# Create your views here.
